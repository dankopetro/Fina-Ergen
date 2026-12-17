#!/usr/bin/env python3
"""Puente Planify -> calendario del escritorio (Cinnamon/GNOME vía EDS).

Lee SOLO LECTURA la base local de Planify (Flatpak o nativa), toma las tareas
sin completar con fecha (incluidas recurrentes) y genera un .ics de EVENTOS
en el almacenamiento de una fuente EDS local ("Planify Pagos"). Así aparecen
en el panel de calendario de Cinnamon y en cualquier cliente EDS, sin tocar
el core de Fina (cuyo proveedor EDS los lee igual que el resto de fuentes).

Pensado para correr cada 15 min vía timer de usuario
(fina-planify-bridge.timer). La recurrencia de Planify (JSON en `due`) se
expande a ocurrencias concretas de los próximos 400 días: tipos mapeados
1=DAILY, 2/3=WEEKLY, 4=MONTHLY, 5=YEARLY, 6=sin repetición (de tus datos:
4 = pagos mensuales). Los VALARM salen de la tabla Reminders (offset en min).

Salida: si existe ~/.config/Fina/planify_eds_uid escribe en el storage de esa
fuente EDS; si no, en ~/.config/Fina/calendar/planify_pagos.ics (--output pisa).
"""
import argparse
import calendar as _calendar
import json
import os
import sqlite3
import sys
from datetime import datetime, timedelta, timezone


def _db_candidates():
    home = os.path.expanduser("~")
    xdg = os.environ.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share")
    return [
        os.path.join(home, ".var", "app", "io.github.alainm23.planify",
                     "data", "io.github.alainm23.planify", "database.db"),
        os.path.join(xdg, "planify", "database.db"),
        os.path.join(home, ".local", "share", "planify", "database.db"),
    ]


def _find_db(explicit=None):
    if explicit:
        return explicit
    for cand in _db_candidates():
        if os.path.isfile(cand):
            return cand
    return None


def _parse_dt(s):
    if not s:
        return None
    s = str(s).strip()
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt
    except Exception:
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except Exception:
            continue
    return None


def _to_local_naive(dt):
    if dt is not None and dt.tzinfo is not None:
        return dt.astimezone().replace(tzinfo=None)
    return dt


def _occurrences(due):
    """Expande el JSON `due` de Planify a ocurrencias (horizon 400 días)."""
    if not due:
        return []
    try:
        d = json.loads(due) if isinstance(due, str) else due
    except Exception:
        return []
    if not isinstance(d, dict):
        return []
    base = _to_local_naive(_parse_dt(d.get("date", "")))
    if base is None:
        return []
    if not d.get("is_recurring"):
        return [base]
    rtype = str(d.get("recurrency_type", "") or "")
    try:
        interval = max(1, int(d.get("recurrency_interval") or 1))
    except Exception:
        interval = 1
    try:
        count_limit = int(d.get("recurrency_count") or 0) or None
    except Exception:
        count_limit = None
    end_limit = _to_local_naive(_parse_dt(d.get("recurrency_end", ""))) if d.get("recurrency_end") else None
    horizon = base + timedelta(days=400)
    out = []
    emitted = 0

    def _push(cur):
        nonlocal emitted
        if count_limit is not None and emitted >= count_limit:
            return False
        if end_limit is not None and cur > end_limit:
            return False
        out.append(cur)
        emitted += 1
        return True

    if rtype == "1":  # DAILY
        cur = base
        while cur <= horizon and _push(cur):
            cur += timedelta(days=interval)
    elif rtype in ("2", "3"):  # WEEKLY (weeks: 1=lun..7=dom si viene)
        weeks_raw = str(d.get("recurrency_weeks") or "").strip()
        wanted = set()
        for tok in weeks_raw.replace(";", ",").split(","):
            tok = tok.strip()
            if tok.isdigit() and 1 <= int(tok) <= 7:
                wanted.add(int(tok) - 1)  # a weekday() de Python (lun=0)
        if not wanted:
            wanted = {base.weekday()}
        cur_day = base.date()
        guard = 0
        while datetime.combine(cur_day, base.time()) <= horizon and guard < 3000:
            cur = datetime.combine(cur_day, base.time())
            if cur.weekday() in wanted and ((cur_day - base.date()).days // 7) % interval == 0:
                if not _push(cur):
                    break
            cur_day += timedelta(days=1)
            guard += 1
    elif rtype == "4":  # MONTHLY
        y, m = base.year, base.month
        guard = 0
        while guard < 600:
            cur = base.replace(year=y, month=m, day=min(base.day, _calendar.monthrange(y, m)[1]))
            if cur > horizon or not _push(cur):
                break
            total = (y * 12 + (m - 1)) + interval
            y, m = total // 12, total % 12 + 1
            guard += 1
    elif rtype == "5":  # YEARLY
        cur = base
        guard = 0
        while cur <= horizon and guard < 400:
            if not _push(cur):
                break
            try:
                cur = cur.replace(year=cur.year + interval)
            except ValueError:
                cur = cur.replace(year=cur.year + interval, day=28)
            guard += 1
    else:
        out = [base]
    return out


def _esc(v):
    return str(v or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", " ")


def build_ics(db_path):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        items = con.execute(
            "SELECT i.id, i.content, i.due, p.name FROM Items i "
            "LEFT JOIN Projects p ON p.id = i.project_id "
            "WHERE i.checked = 0 AND i.is_deleted = 0 AND i.due IS NOT NULL AND i.due != ''"
        ).fetchall()
        reminders = {}
        try:
            for item_id, due, off in con.execute(
                    "SELECT item_id, due, mm_offset FROM Reminders WHERE is_deleted = 0"):
                reminders.setdefault(item_id, []).append((due, int(off or 0)))
        except Exception:
            pass
    finally:
        con.close()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Fina Ergen//Planify Bridge//ES"]
    count = 0
    for item_id, content, due, proj in items:
        occs = _occurrences(due)
        if not occs:
            continue
        item_rems = reminders.get(item_id, [])
        for occ in occs:
            lines.append("BEGIN:VEVENT")
            lines.append(f"UID:planify-{item_id}-{occ.strftime('%Y%m%d')}@fina-bridge")
            lines.append(f"DTSTAMP:{stamp}")
            lines.append(f"DTSTART:{occ.strftime('%Y%m%dT%H%M%S')}")
            lines.append(f"DTEND:{(occ + timedelta(hours=1)).strftime('%Y%m%dT%H%M%S')}")
            lines.append(f"SUMMARY:{_esc(content)}")
            if proj:
                lines.append(f"DESCRIPTION:{_esc('Planify: ' + str(proj))}")
            for rem_due, off in item_rems:
                rd = _to_local_naive(_parse_dt(rem_due or ""))
                if rd is None or rd.date() == occ.date():
                    lines.append("BEGIN:VALARM")
                    lines.append("ACTION:DISPLAY")
                    lines.append(f"TRIGGER:-PT{off}M")
                    lines.append("DESCRIPTION:" + _esc(content))
                    lines.append("END:VALARM")
                    break
            lines.append("END:VEVENT")
            count += 1
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n", count


def _default_output():
    uid_file = os.path.expanduser("~/.config/Fina/planify_eds_uid")
    try:
        uid = open(uid_file, encoding="utf-8").read().strip()
    except Exception:
        uid = ""
    if uid:
        return os.path.join(os.path.expanduser("~"), ".local", "share", "evolution",
                            "calendar", uid, "calendar.ics")
    return os.path.expanduser("~/.config/Fina/calendar/planify_pagos.ics")


def main():
    ap = argparse.ArgumentParser(description="Planify -> ICS para el calendario del escritorio (EDS)")
    ap.add_argument("--db", default=None)
    ap.add_argument("--output", default=None)
    args = ap.parse_args()
    db = _find_db(args.db)
    if not db:
        print("No se encontro la base de Planify", file=sys.stderr)
        return 1
    ics, count = build_ics(db)
    out = args.output or _default_output()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        fh.write(ics)
    os.replace(tmp, out)
    print(f"OK {out}: {count} eventos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
