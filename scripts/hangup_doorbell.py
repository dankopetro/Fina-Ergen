#!/usr/bin/env python3
"""Colgar el timbre (copia del repositorio).

Delega en `monitor_ergen.py --hangup` (colgado por nombre de nodo con UI
Automator) usando la copia instalada del plugin o la del Market. Si no la
encuentra, usa una coordenada de respaldo.
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

# Respaldo si no hay UI Automator disponible.
BTN_HANGUP_X: int = 360
BTN_HANGUP_Y: int = 760


def get_waydroid_ip() -> str:
    status: str = subprocess.getoutput("waydroid status")
    ip_match = re.search(r"IP(?: address)?:\s+((?:\d+\.){3}\d+)", status)
    return f"{ip_match.group(1)}:5555" if ip_match else "192.168.240.112:5555"


def find_monitor() -> Optional[Path]:
    candidates = [
        Path.home() / ".config" / "Fina" / "plugins" / "Doorbells" / "Tuya" / "M8" / "monitor_ergen.py",
        PROJECT_ROOT / ".local_lab" / "Fina-Plugins-Market-Working" / "Doorbells" / "Tuya" / "M8" / "monitor_ergen.py",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def legacy_hangup(adb_target: str) -> None:
    print("👉 [fallback] Presionando botón de colgar por coordenada...")
    subprocess.run(
        ["adb", "-s", adb_target, "shell", "input", "tap", str(BTN_HANGUP_X), str(BTN_HANGUP_Y)],
        check=False,
    )
    time.sleep(1)
    subprocess.run(["adb", "-s", adb_target, "shell", "am", "force-stop", "com.tuya.smart"], check=False)
    subprocess.run(["adb", "-s", adb_target, "shell", "input", "keyevent", "KEYCODE_HOME"], check=False)


def hangup_doorbell() -> None:
    adb_target: str = get_waydroid_ip()
    print(f"📞 Ejecutando comando: CORTAR TIMBRE (Destino: {adb_target})")

    try:
        subprocess.run(
            ["adb", "connect", adb_target],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )

        monitor: Optional[Path] = find_monitor()
        if monitor:
            print("🧭 Colgando por nodo 'Colgar' (UI Automator)...")
            subprocess.run([sys.executable, str(monitor), "--hangup"], check=False, timeout=60)
        else:
            legacy_hangup(adb_target)

        # Limpieza de la antigua ventana de video (si existiera).
        print("🚫 Cerrando ventana de video (scrcpy)...")
        subprocess.run(["pkill", "scrcpy"], check=False)

        print("✅ Llamada finalizada y limpieza completada.")

    except Exception as e:
        print(f"❌ Error al cortar timbre: {e}")


if __name__ == "__main__":
    hangup_doorbell()
