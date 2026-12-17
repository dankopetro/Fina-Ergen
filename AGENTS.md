# AGENTS.md — Fina Ergen (`v3.6.43`)

Guía rápida de contexto, estándares y cambios recientes para agentes trabajando en **Fina Ergen**.

## Reglas y Estándares Obligatorios
- Leer siempre [`.agent/workflows/universal-standards.md`](.agent/workflows/universal-standards.md) antes de modificar código.
- **Cero rutas hardcoded** (`/home/...`), **cero `linuxdeploy`** para AppImage (usar bypass desde `.deb` + `appimagetool --no-appstream --comp xz` con `APPIMAGE_EXTRACT_AND_RUN=1` en `.github/workflows/release.yml`).
- **Sincronización de versión** al publicar: `package.json`, `src-tauri/tauri.conf.json`, `main.py`, `fina_api.py` (`/api/system/info`), `src/App.vue`, `README.md`, `CHANGELOG.md` y `.github/workflows/release.yml`.
- **Timbre (Doorbell):** la detección real es por notificaciones de Tuya vía Waydroid/ADB. **La IP del timbre es opcional**; la identidad estable es `TIMBRE_MAC` y la IP se resuelve sola. No condicionar la vigilancia a `TIMBRE_IP`.
- **Multi-distro permanente:** Fina es para cualquier usuario de Linux, no importa la distro/escritorio. Toda capacidad dependiente del entorno (calendario, notificaciones, audio, escritorio) se **detecta** en tiempo de ejecución vía proveedores, con degradación elegante si falta — nunca se asume un único escritorio ni una ruta/servicio fijo.
- **Idiomas obligatorios (voz y escucha):** todo texto que Fina hable o muestre al usuario, y todo patrón de escucha/intent nuevo o modificado, debe existir en los 7 idiomas soportados (`es, en, fr, de, ja, zh, pt`): claves completas en `lang.json` (sin relleno en inglés) y patrones en `intents-{idioma}.json`. Antes de cerrar cualquier cambio que toque voz o escucha, verificar cobertura con script (toda clave/patrón nuevo presente en los 7, JSON válido) y `detect_intent` de muestra por idioma.

## Arquitectura Clave
- **Frontend (Tauri + Vue 3):** `src/App.vue` (compilar con `npm run build`).
- **Backend API (FastAPI en `:18000`):** `fina_api.py`.
- **Cerebro / Intents / Voz:** `main.py` y `utils.py`.
- **Plugins de usuario:** `~/.config/Fina/plugins/` (orquestadores como `tv.py` / `deco.py` que delegan en scripts como `tv_input.py`, `deco_on.py`, etc.).
- **Configuración persistente (XDG):** `~/.config/Fina/settings.json`.

## Cambios Recientes (`v3.6.43` — 2026-12-17)

### `v3.6.43` — La IA vuelve de verdad: Groq en lugar de GitHub Models (2026-12-17)
- **Causa raíz:** GitHub Models fue **retirado el 30/07/2026** (docs oficiales); `models.inference.ai.azure.com` sin DNS y `models.github.ai` devuelve 200 `text/plain OK` a todo. OpenAI key (`apis.OPENAI_API_KEY`) sin créditos (`insufficient_quota`); Anthropic de OpenCode sin saldo; Pollinations gratis limitado a 1 respuesta/45 s por red.
- **Nuevo proveedor (`utils.py`, `get_mistral_response`):** Groq OpenAI-compatible `https://api.groq.com/openai/v1/chat/completions` con `GROQ_API_KEY` (en `~/.config/Fina/settings.json` `apis`, copiada de la sesión OpenCode del usuario; 56 chars) y `GROQ_MODEL` default `openai/gpt-oss-120b` (probado también `openai/gpt-oss-20b`). **User-Agent obligatorio** `FinaErgen/3.6.43`: Cloudflare de Groq da 403 `error code: 1010` a urllib/aiohttp sin UA.
- **Claves/errores:** `msg_ai_key_missing` ×7 en `lang.json`; `GROQ_API_KEY`/`GROQ_MODEL` en `keys_to_sync` de `fina_api.py`; fallback de correo (`main.py`) detecta también el error de clave.
- Verificado en vivo con aiohttp: JSON en 0.4–0.6 s en español, HTTP 200.

### `v3.6.42` — La IA vuelve: endpoint nuevo de GitHub Models (2026-12-17)
- **`utils.py` (`get_mistral_response`):** la URL `https://models.inference.ai.azure.com/chat/completions` murió en DNS (real 13:08: `Name or service not known`). Cambiada a `https://models.github.ai/inference/chat/completions` (nuevo endpoint de GitHub Models), mismo `GITHUB_TOKEN` (len 93 en `apis.GITHUB_TOKEN`) y modelo `Codestral-2501`. Verificado en la máquina: HTTP 200 con `mistral-ai/codestral-2501`, `openai/gpt-4o-mini`, `openai/gpt-4.1-mini`. La clave `apis.OPENAI_API_KEY` sigue presente sin usar (posible proveedor alterno futuro).

### `v3.6.41` — El correo se lee aunque la IA no esté disponible (2026-12-17)
- **`main.py` (`read_email`) + `lang.json` (`msg_email_ai_fallback` ×7):** al decir sí a «¿los leo?», si `get_mistral_response` devolvía `msg_ai_connect_error`/`msg_ai_github_token_missing` (caso real 13:08: `models.inference.ai.azure.com` DNS `Name or service not known`), Fina hablaba el error y quedaba colgada. Ahora detecta esos dos errores y lee el correo tal cual: remitente, asunto y fecha usando `msg_email_ai_fallback` (es: «La IA no está disponible ahora. Te leo el correo tal cual: de {from_}, asunto: {subject}, fecha: {date_}.»). Sin dependencia de la IA para leer el correo.

### `v3.6.40` — Fina escucha limpio con el ventilador prendido: RNNoise interno (2026-12-17)
- **`utils.listen()` con RNNoise interno (ctypes):** streamer 16k→48k (interp. lineal con continuidad)→frames `rnnoise_get_frame_size()`→downsample ×3 promedio→Vosk; sin gate por probabilidad (denoised puro). Toggle `RNNOISE_DENOISE` (default activo si hay librería; candidatos: env `FINA_RNNOISE_LIB`, `~/.local/lib`, `binaries/librnnoise/` del paquete — librnnoise.so 0.4.1 empaquetada vía `resources` en tauri.conf —, sistema). Sin librería → crudo como siempre.
- **Por qué interno:** el nodo filter-chain/LADSPA de PipeWire no arranca (−95) en esta máquina pese a DSP verificado (applyplugin: ventilador −20,9→−28,5 dBFS) y el echo-cancel persistido por servicio quedó mudo (RMS 0 por el camino de Fina); medido crudo vs echo-cancel manual −41,5 dBFS. Interno = solo lo que Fina escucha, sin tocar sistema ni guitarra (nodo crudo en qpwgraph). En vivo por streamer: −20,9 → −28,7 dBFS.

### `v3.6.39` — Un «no» suelto ya no duerme a Fina (2026-12-16)
- **Guardia anti-sueño accidental:** regla determinística en `intent_classifier.py` (sí/ok/dale/bueno/ajá/claro/perfecto/exacto → `yes`; no/nop/nope/nada → `negative`, 0,95) + descarte silencioso de fragmentos ≤2 palabras `yes`/`negative` en el bucle de conversación. Causa raíz real 23:35:58: fragmento «no» de Vosk → intent `sleep` (0,75) → `sleep_now` → «no me escucha» hasta decirle el nombre. (La respuesta sí/no a la pregunta del timbre se consume antes y no se afecta.)

### `v3.6.38` — Wake + comando en un enunciado: directo, estilo Alexa (2026-12-16)
- **`_wake_content()` en main:** si el enunciado trae «fina» + comando clasificable (conf > 0,6, ≠ wake_up), se encola el texto sin el nombre (`queued_command`) y la conversación lo ejecuta en la primera iteración — sin «Esperando Comando…» ni briefing previo (el briefing se posterga a la próxima activación). «Fina» sola mantiene saludo + espera.
- **`sleep_now` devuelve el texto despertador** (sin welcome cuando trae comando); el caller lo encola vía el mismo helper. Causa raíz: «fina qué hora es» → `wake_up` 0,83 y el contenido se perdía; pedido del usuario: dormida se le habla nombre+comando, despierta directo sin nombre.

### `v3.6.37` — «Gracias» responde al instante: «De nada, capo» (2026-12-16)
- **Intent `thanks`:** regla determinística en `intent_classifier.py` (frases exactas ×7) + patrones en los 7 `intents-{idioma}.json` (antes «gracias» → `increase_volume` 0.91 por embeddings). Handler directo con modismo regional: categoría nueva `thanks` en `modismos.json` (es_AR «De nada, capo» + es_UY/es_ES/es_MX/fr/de/ja/zh/default) y fallback `msg_thanks_reply` ×7.
- **Fast-lane:** el bucle de conversación clasifica antes del modismo de pensamiento y lo saltea para intents instantáneos (`thanks`, `current_datetime`, `joke`, `uptime`, `battery_status`, `greeting`), reutilizando la detección en el dispatch. Búsquedas/IA/correo conservan el aviso de pensamiento.

### `v3.6.36` — Tareas EDS en Mi Día + servidor CalDAV local de prueba (2026-12-16)
- **Proveedor EDS-tasks genérico (sin código por app):** `_eds_cache_events` para `calendar/` y `tasks/`; parser ICS con VTODO (DUE manda, STATUS/PERCENT completadas filtradas, RRULE de tareas) y VALARM (`announce_at` con trigger relativo/RELATED=END); scheduler avisa por `announce_at` 1 vez por ocurrencia. Toggle `AGENDA_TASKS_ENABLED`. UI: ícono `fa-list-check` para tareas.
- **Radicale local en esta máquina** (infra, no va en el paquete): servicio `radicale` en `127.0.0.1:5232`, htpasswd (clave en `~/.config/radicale/fina_generated_password.txt` 600 — nunca imprimirla), colecciones `/claudio/calendario` y `/claudio/tareas` verificadas (PROPFIND 207). Pendiente del usuario: cuenta CalDAV en Planify (Sync → CalDAV) con esa URL/usuario/clave eligiendo la colección *tareas*, y suscripción en Cuentas en línea de Cinnamon para que EDS cachee — recién ahí las tareas aparecen en Mi Día. Integración Planify→EDS del Flatpak verificada ROTa en esta PC (no escribe pese a `calendar-enabled=true` y permisos D-Bus coincidentes).

### `v3.6.35` — Mi Día con tu calendario real + textos de la UI cableados (2026-12-16)
- **Agenda multi-distro:** proveedores autodetectados en `utils.py` — EDS (caché sqlite `ECacheObjects` con `occur_*` en texto, expansión RRULE acotada propia; nombres desde `.source`), respaldo ICS locales EDS, ICS conocidos (Orage/KOrganizer), configurables `AGENDA_ICS_PATHS`/`AGENDA_ICS_URLS` con caché horaria; Akonadi experimental pendiente de máquina KDE. Solo lectura de externos. Scheduler real en `main()` (recordatorios Fina: anunciar + **borrar** al disparar, con `datetime` ISO parseado de la hora hablada y legacy persistido al primer tick; eventos externos: anunciar 1 vez por ocurrencia, `AGENDA_LEAD_MIN` configurable). Endpoint `GET /api/agenda/day`. UI «Mi Día» deja de ser decorativa: eventos reales + conteo real + estados vacíos.
- **Textos UI cableados:** ~36 literales del template de `App.vue` a `t()` (zenity titles, placeholders, ESTADO/TOT/MES/PWR, encabezados de dominio) + 5 claves Python inexistentes creadas ×7 (`msg_deco_channel_query`, `msg_feature_not_supported`, `msg_iot_not_configured`, `systems_ready_no_conf`, `ui_loading_data`). Las 265 claves huérfanas de lang.json se conservan (riesgo con plugins instalados; deuda menor anotada).
- **Regla nueva:** multi-distro permanente (detección por proveedores con degradación elegante, nunca un único escritorio asumido).

### `v3.6.34` — Barrido i18n completo: ningún flujo queda solo en español (2026-12-16)
- **Deuda de la 3.6.33 cerrada:** 19 literales `speak` en `main.py` + 54 en `utils.py` a claves `msg_*` ×7; ~75 plantillas `return` de utils (clima unificado sin ramas en/pt/es — `i18n(..., lang=)` nuevo —, noticias, notas/recordatorios/backup, moneda, puertos, aprender, cámara/Reel/actualizaciones/autodestrucción, estado del timbre, portapapeles, errores IA/PDF/imagen) a claves con placeholders consistentes entre idiomas.
- **Contenido propio ×7:** afirmaciones `msg_affirmation_1..8` y chistes `msg_joke_1..3` en lang.json (fuera `pyjokes` forzado a `es`).
- **UI:** 9 textos de arranque a `ui_boot_*`/`ui_downloading_voice`; **101 claves de App.vue que no existían en lang.json** (`proc_*`, `ui_*`, `sys_*`) creadas ×7 desde sus fallbacks en código; **168 claves históricas** completadas en fr/de/ja/zh (+ `ui_export` en pt) y sub-objeto `ui` de lang.json armonizado con el nivel superior (70 claves solo-subdict promovidas). Cobertura verificada por script (aplanando `ui`): **751 claves × 7, 0 huecos**, placeholders idénticos; `speak()` literales restantes = 0 en main (solo variables/idioms/datos) y en utils solo el prefijo «⏰» + texto del recordatorio. Neutro: `CPU: %, RAM: %`.

### `v3.6.33` — El correo ya no mata a Fina ni pregunta por correos que no hay (2026-12-16)
- **Crash real 21:18:** «revisar mi correo» → count disfrazó error como 0 → preguntó «¿los leo?» igual → sí → `read_recent_unread_emails` devolvió `None` → unpack en main:1521 mató el cerebro (API/monitor huérfanos). Fix: `count_recent_unread_emails` devuelve `None` en error (nunca 0 falso); `read_recent_unread_emails` devuelve tupla vacía siempre; flujo `read_email` con guarda (error/aviso, 0 sin pregunta, >0 pregunta y guarda al desempacar); `(listen(...) or "")` en gramática y modo (latentes). Claves nuevas ×7: `msg_unread_emails_count`, `msg_email_check_failed`, `msg_email_sent`, `msg_email_recipient_not_found`.

### `v3.6.32` — El «No» al timbre también se escucha con Fina dormida (2026-12-16)
- **`utils.sleep_now`:** parámetro `answer_consumer` — cada utterance dormida se consume antes del chequeo de wake-word; `_consume_doorbell_answer_for_sleep` (main) devuelve True solo si resolvió sí/no (eco -> sigue dormida con la pregunta pendiente; sin pendiente -> comportamiento normal). Caller en main pasa el consumer. Causa raíz: dormida desde 21:00:37, el «No» de 21:02 cayó en sleep_now (solo miraba wake/fina), timer cerró solo 21:02:32, despertó 21:02:39 al decir «Fina».
- **Briefing:** la respuesta de alta también consume la pregunta del timbre antes del briefing.

### `v3.6.31` — La pregunta de cierre sale al instante y el «No» por voz funciona (2026-12-16)
- **Plugin Doorbell M8 3.5.38:** `hang_up_doorbell(notify_early=True)` avisa `doorbell-hangup` apenas sale el tap (antes: tras ANR post-tap + sleep + cleanup = 6,5 s medidos 20:47:36→42,7). Flag `_HANGUP_NOTIFIED` anti-doble-aviso en éxito y conexión fallida; `--hangup` manual sin cambios.
- **Core:** `_consume_doorbell_close_pending` — eco de la pregunta («cierro…ventana/llamada») se traga sin cancelar; textos ajenos ya NO cancelan (pendiente hasta timeout 20 s) con log de la respuesta recibida; `show_doorbell_stream` limpia la pendiente (gracia + dispatch conversación). Causa raíz del «No no hace nada» (real 20:47: sin rastro de consumo por voz; solo anduvo el botón a las 20:48:01 y el timbre se durmió a mitad de negociación).

### `v3.6.30` — El widget de batería del timbre ya no inventa un 90% (2026-12-14)
- **`src/App.vue`:** `doorbellBattery` arranca en `null` (muestra **—** hasta la primera lectura real; ícono neutro sin datos); `refreshDoorbellStatus` prioriza la ruta instalada `~/.config/Fina/plugins/Doorbells/Tuya/M8/doorbell_status.py` (como `hangUp`/`testDoorbell`) con `.local_lab` solo de respaldo. **Pendiente de batería cerrado** (la lectura real ya andaba — 89% verificado en vivo por ambos caminos; quedaba el default cosmético y la dependencia del puente `_up_/.local_lab`).

### `v3.6.29` — Contador regresivo de vistas en vivo (límite aprendido) + setpoint del aire conservado (2026-12-14)
- **Plugin Doorbell M8 3.5.37:** contador diario persistente `~/.config/Fina/doorbell_preview_state.json` — presupuesto asumido 10 (solo display, sin bloqueo); el -23 fija `limite_aprendido` y gatea intentos por el resto del día (evento `doorbell-preview-quota`); publica `doorbell-preview-state`. Verificado en platform.tuya.com: el cupo -23 **no** está en IoT Core (sin servicio de preview entre las 74 APIs) — es de la app de consumo, se aprende en uso.
- **Core:** `doorbell_preview_quota_seq` + `doorbell_preview` en `fina_api.py`; listener `_on_preview_quota_event` en `main.py` (`msg_doorbell_preview_quota` ×7); badge `ui_doorbell_previews_today` ×7 en el panel.
- **`App.vue`:** badge regresivo en el panel del timbre; fusiones de `ac_status` solo aceptan `temp` con `power:true` (apagado el setpoint de standby es 17 y pisaba la última temperatura real, ej. 24).

### `v3.6.28` — Si Tuya limita la vista previa, Fina avisa y no insiste (2026-12-14)
- **Plugin Doorbell M8 3.5.36:** `liveview_doorbell` detecta `límite máximo`/`vista previa`/`(-23)` en dumps y corta con salida honesta sin re-tocar (el re-toque abriría otra sesión contra el mismo cupo). Real 20:54: «límite máximo de vista previa actual (-23)» tras 7 lanzamientos en el día; **las llamadas no se ven afectadas** (la de las 20:53 conectó/PTT/colgò OK), el cupo es solo de la vista previa de la página del dispositivo.

### `v3.6.27` — La vista en vivo espera el canal cifrado y avisa si el timbre se duerme (2026-12-14)
- **Plugin Doorbell M8 3.5.35:** `liveview_doorbell` trata `canal cifrado/configurando/recuperando/conectando` como negociación en curso (antes el chequeo «sin en reposo» confirmaba en falso y el proceso terminaba en silencio); re-toque único del centro de video si persiste >20 s; dump «en reposo» = equipo dormido; salida honesta `_liveview_fail_exit` (voz localizada + `doorbell-close-window`). Real 20:42: canal cifrado → reposo a mitad de negociación (presupuesto de vigilia ~101 s desde el toque).

### `v3.6.26` — El timbre tiene 50 s para conectar y el panel dice por qué si no llega (2026-12-14)
- **Plugin Doorbell M8 3.5.34:** `wait_for_connection` 25→50 s (real 12:22: «Llamando en progreso…» al vencer 25 s → colgado con panel sin video; el streamer andaba, faltaba el canal de Tuya); evento `doorbell-connection-failed` antes de colgar; `tap_node` timeout 10 s + reintento.
- **Core:** contador `doorbell_conn_failed_seq` en `fina_api.py` (estado/panel-state) + watcher en `main.py`; `App.vue` muestra banner `ui_doorbell_conn_failed` ×7 y el spinner inicial pasa a `ui_doorbell_connecting` ×7 (fin del «Iniciando Enlace...» hardcodeado).

### `v3.6.25` — La vista del timbre no se corta sola (2026-12-14)
- **`main.py`:** `_doorbell_bypass_wake()` — la gracia sin wake-word dura 40 s desde el hangup **o mientras `doorbell_panel_open`** (consulta solo si el intent es de vista del timbre). Cubre mirar minutos y cerrar sin decir «Fina» (antes: «Intente de nuevo» con la gracia vencida y el panel abierto).
- **Plugin Doorbell M8 3.5.33:** `--liveview` con plazo de 60 s, chequeos por dump sin «en reposo» cada ~8 s y **sin BACK al fallar** (el BACK de timeout cortaba la sesión en vivo — visto 11:42); `screenrecord` queda en 180 s (600 probado y rechazado por Android/Waydroid: máx. [1,180]).

### `v3.6.24` — Cerrar la vista del timbre se escucha como lo digas (2026-12-14)
- **Patrones `close_doorbell_liveview` ×7 ampliados:** formas de tú, «cerrar la vista en vivo del timbre» y cortas («cerrá timbre»); «salí de la cámara» genérico sigue reservado para cámaras IP.
- **`_handle_doorbell_grace_intent`:** `close_doorbell_window` también lanza `--liveview-close` (inofensivo si no hay vista abierta): cualquier «cierra…timbre» por voz termina la vista en vivo + cierra el panel.
- **Gracia post-timbre 60→40 s.**

### `v3.6.23` — Login biométrico que anda + stream en HD nativo (2026-12-14)
- **`auth/fingerprint_auth.py`:** paso de voz manos libres (`msg_voice_auth_prompt` ×7) entre cara y huella; cara con aviso hablado (`msg_face_looking` ×7) y 8 s; gracia de sesión de 1 h (`LAST_AUTH_TS`) solo para el wake-gate — exit/shutdown/restart fuerzan (`force=True` en `main.py`).
- **`main.py`:** gracia post-timbre 60→30 s (ventana útil real tras colgar).
- **Plugin Doorbell M8 3.5.31:** streamer a 450×820@1,5 Mbps + MJPEG 15 fps q14 (antes 320×576@500k q20 con upscale en el panel).

### `v3.6.22` — Ver el timbre sin decir «Fina» primero (2026-12-14)
- **Gracia post-llamada (60 s, `main.py`):** desde el `doorbell-hangup` se abre `_doorbell_grace_until`; en el wake-loop, `show_doorbell_stream`/`close_doorbell_liveview`/`close_doorbell_window` se ejecutan sin wake word ni biometría vía `_handle_doorbell_grace_intent` (el dispatch normal reutiliza el mismo handler). Motivo: pedir «mostrame el timbre» dentro de la ventana despierta del timbre no puede esperar la activación + autenticación.
- **Bonus:** responder "no" por voz o tocar **No, dejar** (flanco de `doorbell_close_declined` en el watcher, solo durante la gracia) lanza `monitor --liveview` automáticamente.
- Sin cambios de plugin en esta vuelta (el monitor 3.5.30 ya trae `--liveview`/`--liveview-close`).

### `v3.6.21` — Cerrar la vista en vivo del timbre por voz (2026-12-14)
- **Intent `close_doorbell_liveview`** (patrones ×7, sin «salí de la cámara» genérico — reservado para cámaras IP): dispatch en `main.py` lanza `monitor --liveview-close`, emite `doorbell-close-window` y habla `msg_doorbell_live_closed` (nueva clave ×7).
- **Plugin Doorbell M8 3.5.30:** `close_liveview()` (BACK + verificación de foco a home) reutilizado por `hang_up_doorbell()` cuando la actividad enfocada es la página del dispositivo.

### `v3.6.20` — «Mostrame el timbre» + i18n completa (2026-12-14)
- **Vista en vivo por voz (plugin Doorbell M8 3.5.28):** modo `--liveview` del monitor navega por nodos (`tv_enter_panel` → zona de video) y confirma por captura+dump; solo dentro de la ventana post-toque (dormido no despierta: probado). `utils.show_doorbell_stream` lo lanza con el mensaje de fallo ya localizado y abre el panel.
- **i18n terminada:** pregunta/respuestas de cierre y anuncio de toque por `i18n()` (`msg_doorbell_*` ×7), `_consume_doorbell_close_pending` multilingüe (sets por idioma + intent `yes`, normalización CJK-safe), barra del panel con `t()`, backfill de intents en fr/de/ja/zh/pt (`hangup_doorbell` estaba vacío, `close_doorbell_window` ausente, `yes` reforzado).
- **Regla nueva en AGENTS.md:** todo cambio de voz/escucha existe en los 7 idiomas con chequeo de cobertura obligatorio.

### `v3.6.19` — El panel frontal muestra si el aire está encendido (2026-12-13)
- **`src/App.vue`:** fila ESTADO (ENCENDIDO/APAGADO) en el widget frontal del clima; el detalle muestra `—` si watts es null. El badge existía solo en la sección de detalle (~línea 5198): en el frente no había forma de saber si el aire estaba prendido salvo PWR≠0.
- **Plugin Aire Acondicionado 1.2.0:** parser de energía por tipo de frame (la unidad rota frames 0x50/0x12/0x44/0x43; watts desde 0x43 byte 15/16 o 0x50 u16be, con plausibilidad; sin lectura → `null`, no 0.0).
- **Settings corregidos:** `AC_IP=192.168.0.213` es el aire (`net_ac_12FF`, fijo en router) — la MAC guardada como del timbre era la del aire. `AC_ID=30786325625801`; timbre con IP candidata `192.168.0.11` y MAC vacía (el monitor la reaprende por ARP al responder ping; la detección real es por notificación/actividad).
- **Plugin Doorbell M8 3.5.26:** síntesis serial post-conexión + poll de `enabled` a 1,2 s (las trabas de las 13:50/13:56 correlacionan con hilo de síntesis + 0,8 s, no con la cadencia de dumps, que a 5 s también trabó).

### `v3.6.18` — La pregunta, una sola vez y a los ~14 s (2026-12-13)
- **`main.py`:** `_on_doorbell_hangup_event` reserva la pregunta *antes* de hablar (token + timer) y agrega ventana de 10 s desde la última (`_doorbell_last_ask_ts`). Sin esto, `speak()` bloqueante dejaba pasar la segunda llegada (stdout + watcher) y Fina repetía "¿Cierro la ventana del timbre?" dos veces seguidas.
- **Plugin Doorbell M8 3.5.24:** escucha 3 s, asentamiento 0,7 s, post-chequeo ANR timeout 2 s, `wait_for_call_end` 2,5 s. Objetivo medible: pregunta a los ~14 s del tap de atender.

### `v3.6.17` — La pregunta de cierre se escucha siempre (2026-12-13)
- **Watcher por API (`main.py`+`fina_api.py`):** contadores `doorbell_ring_seq`/`doorbell_hangup_seq` en `queue_command` (expuestos en `/api/doorbell-panel-state`); un hilo en `main()` los sondea cada 1 s y deriva a `plugin_integration._handle_plugin_event`. Sin esto, con el monitor lanzado a mano (stdout a archivo) el `doorbell-hangup` nunca llegaba y Fina no preguntaba por voz (real 13:26). Dedupe en `_on_doorbell_hangup_event`.
- **Plugin Doorbell M8 3.5.23:** tras el DOWN, 0,9 s de asentamiento del mic de Tuya y restitución de la fuente real *antes* de reproducir el saludo: frase completa en el timbre y Fina ya no se auto-escucha ("Intente de nuevo" a las 13:26:32 vía `FinaVoice.monitor` como fuente por defecto durante la reproducción).

### `v3.6.16` — La pregunta de cierre del panel sí se escucha (2026-12-13)
- **Causa raíz (422):** `App.vue` posteaba `{doorbell_panel_open}` sin `status`, obligatorio en `StateUpdate` → 422 → el estado quedaba siempre `false`: `main.py` no preguntaba por voz al colgar y `close_doorbell_window` decía "no está abierta" con el panel en pantalla. Fix: `status: Optional[str] = None` en `fina_api.py`.
- **Nuevo `doorbell_close_declined`:** el botón "No, dejar" lo publica; el timer de 20 s en `main.py` lo respeta (tampoco actúa si el panel ya se cerró por click). Logs del flujo en la sesión.
- Verificado en vivo 12:46: la voz al visitante (3.5.21) y la barra Sí/No ya funcionaban; solo faltaba la sincronización de estado.

### `v3.6.15` — Voz al timbre y cierre del panel con pregunta (2026-12-13)
- **Plugin Doorbell M8 3.5.21** (Market): saludo sintetizado con Piper directo antes del PTT y reproducido bloqueante con `paplay --device=FinaVoice` (con `LD_LIBRARY_PATH`/`espeak-data` bundleados como en `utils.py`); `route_virtual_mic` con reintentos + fallback a fuente por defecto restaurable. Sin esto el visitante no escuchaba a Fina (PTT soltado antes de que `utils.speak` importara; `aplay` ignora el sink virtual).
- **`main.py`:** listener `doorbell-hangup` que pregunta "¿Cierro la ventana del timbre?" (pendiente 20 s: sí cierra, no deja abierta, silencio cierra sola); consumo de respuesta por texto normalizado en wake-word loop y conversation loop; intent `close_doorbell_window` que cierra **solo la ventana**.
- **`fina_api.py`:** `doorbell_panel_open` en el estado + `GET /api/doorbell-panel-state` (no consume `pending_command`).
- **`src/App.vue`:** rama `doorbell-hangup` en polling (causa raíz del panel que quedaba abierto), `doorbell-close-window` en ambos canales, barra Sí/No tras colgar y reporte de `doorbell_panel_open` al abrir/cerrar. Intents en `intents-es.json`/`intents-en.json`.

### `v3.6.14` — Panel del timbre confiable y arranque no destructivo (2026-12-13)
- **`src/App.vue`:** `openDoorbellPanel()`/`closeDoorbellPanel()` centralizados para ambos caminos de `doorbell-ring`; el panel fija `streamUrl` a los 900 ms (reintento `--trigger` a los 2500 ms) y libera el stream al colgar. Fin del overlay trabado en "Iniciando Enlace...".
- **`scripts/start_hidden_system.sh`:** con Waydroid `RUNNING` sale sin tocar nada; `IP address:` con tabulador; el fallback X11 no mata un Weston sano.
- **`src-tauri/src/lib.rs`:** `kill_children` con patrones entre corchetes.
- **Plugin Doorbell M8 3.5.20** (Market): ver el README del plugin (ANR verificado, flanco de subida anti re-disparo, menos dumps, `doorbell-hangup` siempre).

### `v3.6.13` — Arranque Android confiable y stream del timbre
- **Plugin Doorbell M8 `3.5.12` (`monitor_ergen.py`):** `wait_for_adb` 60→**180 s** (infra espera **240 s**) con log de progreso; nuevo `reconnect_adb()` (`adb disconnect` + `connect` + verificación `boot_completed`) usado antes de declarar "Weston fantasma"; **auto-reparación de ADB** cada ~10 ciclos del bucle; el streamer se relanza solo si de verdad no está corriendo.
- **`main.py`:** el chequeo de arranque de Android resuelve la IP con `waydroid status` (antes `127.0.0.1`) y usa `adb -s`.
- **`scripts/start_hidden_system.sh`:** sondea `sys.boot_completed` hasta **120 s**; el fallback X11 solo ocurre si no arranca de verdad.
- **`src-tauri/src/lib.rs`:** `start_streamer` prioriza `~/.config/Fina/plugins/Doorbells/Tuya/M8/streamer.py` (antes solo `plugins/doorbell/`, inexistente → botón "Ver" vacío).
- **`streamer.py`:** fallback ADB `192.168.240.112:5555` y reconexión antes de cada captura.
- **`src/App.vue`:** el video solo se muestra si el streamer arrancó; reintentos limitados (8 × 1,5 s).
- **Config:** el Timbre queda como dispositivo (`type: Timbre`) además de `apis.TIMBRE_IP`.

### `v3.6.12` — Timbre: atender / PTT / colgar por nombre de nodo y stream headless
- **Plugin Doorbell M8 `3.5.11` (`monitor_ergen.py`):** atender, push-to-talk y colgar se resuelven con **UI Automator** buscando `resource-id`, texto o `content-desc` (`btn_notification_accept`/“Atender”, `camera_full_talk_btn`, `tv_doorbell_close`/“Colgar”) y tocando el centro del nodo. Las coordenadas fijas quedan solo como último respaldo.
- **PTT determinista:** `input motionevent DOWN` → TTS por `FinaVoice` → `input motionevent UP`; el `swipe` largo queda como fallback.
- **Plan 1 (`postTime=0`):** si Tuya no publica `postTime`, se usan `when`/`mCreationTime`/`creationTime`/`mUpdateTimeMs`; si no hay hora, dispara por ser una notificación nueva respecto de la línea base. Los IDs inactivos se podan para permitir **re-timbrar** con la misma clave.
- **Sin doble voz:** el monitor ya no hace `speak_local("Alguien toca el timbre")`; solo la integración anuncia “Alguien está en la puerta” al recibir `doorbell-ring`.
- **Diagnóstico:** `monitor_ergen.py --ui-probe` lista nodos visibles; `--hangup` cuelga por nodo; los dumps se guardan en `~/.config/Fina/Logs/<fecha>/doorbell_ui_*`.
- **Weston headless (`scripts/start_hidden_system.sh`):** `weston --backend=headless --socket=wayland-1 --width=450 --height=820`, sin `kdocker`/`xdotool`, con verificación de arranque (`sys.boot_completed=1`), `svc power stayon true` y fallback automático a X11. El display virtual sigue produciendo frames y el stream `:8555` no se congela.
- **`hangup_doorbell.py` (plugin y `scripts/`):** delega en `monitor_ergen.py --hangup`; corregida la detección de IP (`IP address:`).
- **`src/App.vue`:** el botón de colgar usa la ruta instalada `~/.config/Fina/plugins/Doorbells/Tuya/M8/hangup_doorbell.py`.
- **Pruebas:** `test_doorbell_parser.py` cubre `postTime=0`, respaldo por `when`, re-timbre y selectores de nodo (id/texto es-en/centro/ausencia) con XML de UI Automator.

### `v3.6.11` — Timbre: fin de falsos avisos, IP opcional y descubrimiento por MAC
- **Plugin Doorbell M8 (`monitor_ergen.py`, Market 3.5.10):** la detección por notificaciones Tuya ahora usa **línea base** en la primera lectura, ignora notificaciones `ONGOING`/`FOREGROUND_SERVICE`, exige `postTime` fresco (<30 s), descarta la sección de archivo de `dumpsys`, filtra por texto visible con palabras negativas (desconectado/online/batería/movimiento) y aplica 30 s de gracia tras el arranque. Estado persistido en `~/.config/Fina/doorbell_notif_state.json`.
- **Ping solo diagnóstico:** la transición offline→online ya no anuncia una visita; el aviso requiere una notificación nueva de Tuya.
- **IP opcional:** `load_doorbell_config()` ya no deja el monitor en “vigilancia pasiva” si falta `TIMBRE_IP`.
- **Fase 2 — MAC:** nueva clave `TIMBRE_MAC`; el monitor resuelve la IP desde la MAC (ARP + ping sweep bajo demanda) y actualiza `TIMBRE_IP` en `settings.json` cuando cambia; si el timbre responde al ping, aprende su MAC.
- **UI (`src/App.vue`):** tipo **Timbre** asignable desde *Escanear Red* (guarda MAC+IP) y campos “MAC del Timbre” / “IP (opcional)” en Ajustes → Timbre.
- **`iot/network_scan.py`:** OUIs Tuya (`34:5B:BB`, `18:69:D8`, `10:D5:61`) y Realtek (`00:E0:4C`).
- **Core:** `fina_plugin_integration.py` silencia `doorbell-ring` 60 s tras el arranque y deduplica 10 s; `utils.py` usa `TIMBRE_IP` (antes `DOORBELL_IP`) y los comandos de imagen/stream abren el panel local; `lanzar_fina_simple.sh` evita el doble monitor.

## Cambios Anteriores (`v3.6.1` y `v3.6.2` — 2026-12-09)

### `v3.6.1` — Dependencias IoT y Auto-instalación
- **`requirements.txt`:** Agregado `pychromecast` junto a `androidtvremote2` (ambos requeridos por `_check_tv_deps()` en `utils.py`).
- **`lanzar_fina_simple.sh`:** Validación por hash SHA-256 de `requirements.txt` (`.fina_reqs.sha256` en el `venv`) y chequeo de imports críticos (`androidtvremote2`, `pychromecast`) para instalar dependencias nuevas al actualizar.
- **`scripts/install_plugin.py`:** Instalación automática del `requirements.txt` interno del plugin tras extraerlo en `~/.config/Fina/plugins/`.

### `v3.6.10` — Fix OpenCV 4.x `CascadeClassifier` y Voz Corta (`2026-12-10`)
- **`requirements.txt` y `lanzar_fina_simple.sh`:** Fijado `opencv-python-headless<5.0` (OpenCV 5.x no incluye `CascadeClassifier`) y validado `hasattr(cv2, 'CascadeClassifier')`.
- **`auth/voice_auth.py`:** Umbral adaptativo en comandos cortos (`< 1.0s`) ajustado a `0.52`.

### `v3.6.9` — Ajuste de Biometría Facial y Comandos Cortos (`2026-12-10`)
- **`auth/face_auth.py`:** Warmup de 5 frames al abrir cámara (autoexposición), timeout `5.0s` y umbral `0.50` (`0.65` directo).
- **`auth/voice_auth.py`:** Mínimo útil `0.25s` y umbral adaptativo (`0.56` en comandos cortos `< 1.0s`).

### `v3.6.8` — Biometría Completa, Contraseña y Limpieza de Core (`2026-12-10`)
- **`auth/face_auth.py` y `auth/fingerprint_auth.py`:** Reconocimiento facial liviano con `opencv-python-headless` sobre `~/.config/Fina/faces/` antes de huella, y corrección de `import time`, `False` y `show_password_field` en `src/App.vue`.
- **`auth/voice_auth.py`:** Shim `pkg_resources` para Python 3.12+, caché de perfiles `.npy` en memoria y preprocesado mejorado para `resemblyzer`.
- **`utils.py` y `main.py`:** Eliminadas 7 funciones duplicadas en `utils.py` y agregados los 4 intents faltantes en `main.py` (`check_solar_battery`, `check_lock_status`, `fridge_status`, `start_washing_machine`).

### `v3.6.7` — Detección Automática de Idioma en UI (`2026-12-09`)
- **`fina_api.py` y `src/App.vue`:** `/api/system/info` expone `sys_lang`, y `t()` / clima usan `detectedSysLang` cuando `FINA_LANGUAGE` no está definido en `settings.json` (en lugar de forzar `"en"`). Agregado `pt` al selector de idioma.

### `v3.6.6` — Limpieza de `requirements.txt` (`2026-12-09`)
- **`requirements.txt`:** Agregado `opencv-python-headless` y `wikipedia`, reemplazado `weasyprint` por `fpdf2`, y eliminadas dependencias sin uso, duplicadas o pesadas (`face-recognition`, `scikit-learn`, `pymupdf`, `gTTS`, `pyttsx3`, etc.).
- **`plugin_manager.py`:** Eliminado el fallback inválido `import PyYAML as yaml`.

### `v3.6.5` — Arranque de `fina_api.py` (`2026-12-09`)
- **`requirements.txt` y `lanzar_fina_simple.sh`:** Agregado `python-multipart`, necesario para el endpoint `POST /api/system/plugins/install_zip` de FastAPI; su ausencia impedía que `fina_api.py` levantara el puerto `:18000`.

### `v3.6.4` — Estado del Sistema y Correos (`2026-12-09`)
- **`fina_api.py` y `src/App.vue`:** Agregado `GET /api/system/stats` y merge de `system_stats` en polling/eventos para preservar `cpu.freq` y `net`.
- **`scripts/mail_reader.py`:** Fallback a `ALL` si no hay mensajes `UNSEEN` en `INBOX`.

### `v3.6.3` — Clima vía API Polling (`2026-12-09`)
- **`src/App.vue`:** Agregado `applyWeatherData()` y conectado al polling de `GET /api/state` (`data.weather_data`), además de `brain-event`.
- **`utils.py`:** Timeout de `requests.post(..., "/api/state")` aumentado de `0.05s` a `0.2s` en `update_ui_state()`.

### `v3.6.2` — Correcciones de UI, Telemetría, Market y Actualizador
- **TV y Deco en UI (`src/App.vue`):**
  - Eliminado el `return` temprano en `detectTvIp()` para escanear en paralelo todos los dispositivos habilitados de `settings.json`.
  - Selección automática de habitación inicial con dispositivo activo si `Living` no tiene ninguno asignado.
  - Limpieza de `activeTvIp` y `ping` de estado al cambiar de habitación en `watch(activeTvRoom)`.
- **Clima en Pantalla Principal (`src/App.vue`):**
  - Procesamiento de `payload.weather_data` dentro de `tauriListen('brain-event')` para reflejar los datos reales emitidos por el backend.
- **Seguridad → Estado del Sistema (`src/App.vue`):**
  - Reactivado `getSystemStats()` cada 5s (condicionado a `projectRoot` válido) para poblar `cpu.freq`, red, RAM, disco y uptime.
- **Agenda / Correos (`src/App.vue`):**
  - `syncSystemInfo()` ahora reintenta hasta obtener `projectRoot` y `pythonExecutable`, y `fetchRecentEmails()` espera `projectRoot` antes de ejecutar `scripts/mail_reader.py`.
- **Market de Plugins (`src/App.vue`):**
  - `openPluginStore()` usa una sola petición a `git/trees/main?recursive=1` con soporte opcional de `GITHUB_TOKEN` y manejo de errores HTTP.
- **Actualizar Sistema (`src/App.vue`, `utils.py`):**
  - Feedback directo en la UI además de `zenity` (con escape seguro), soporte de `GITHUB_TOKEN` y comparación numérica de versiones en `update_assistant_code()`.
