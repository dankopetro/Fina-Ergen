# Historial de Versiones (Changelog) - Fina Ergen

Todas las actualizaciones y cambios notables de este proyecto serán documentados en este archivo.

## 🚀 ¿Qué archivo descargar en cada Release?
A partir de las versiones `v3.5.x`, en la página de **Releases** encontrarás dos formatos de instaladores `.AppImage`:

1.  **fina-ergen_v..._amd64.AppImage (RECOMENDADO)**: Es una versión reempaquetada y optimizada. Tiene compresión **XZ** (pesa un 35% menos y se descarga más rápido) y contiene parches vitales de librerías (`libfuse2`) para garantizar que el ícono de la aplicación y la integración de escritorio funcionen perfectamente en sistemas modernos como Ubuntu 24.04+ y Linux Mint 22+.
2.  **fina-ergen_v..._x86_64.AppImage**: Es el archivo genérico y crudo generado por el compilador de Tauri. Si la primera opción falla en tu distribución, siempre puedes recurrir a este.

---

## [v3.6.43] - 2026-12-17 (La IA vuelve de verdad: Groq en lugar de GitHub Models)

### 🤖 IA (`utils.py`, `main.py`, `fina_api.py`, `lang.json`)
- **Proveedor nuevo:** GitHub Models fue retirado oficialmente el 30/07/2026 (endpoint `models.inference.ai.azure.com` sin DNS; `models.github.ai` devuelve `text/plain OK`). `get_mistral_response` ahora llama a **Groq** (`https://api.groq.com/openai/v1/chat/completions`, API compatible OpenAI) con `GROQ_API_KEY` de `settings.json` (apis) y modelo `GROQ_MODEL` (por defecto `openai/gpt-oss-120b`; también disponible `openai/gpt-oss-20b`).
- **User-Agent propio** (`FinaErgen/3.6.43`): Cloudflare de Groq devuelve 403 `error code: 1010` a clientes sin UA (python-urllib); con UA normal responde 200 JSON.
- **Clave nueva:** `GROQ_API_KEY`/`GROQ_MODEL` agregadas a `keys_to_sync` de `fina_api.py`; `msg_ai_key_missing` ×7 en `lang.json`. El fallback de correo sin IA detecta también este error.
- Verificado en la máquina: Groq respondió JSON en 0.4–0.6 s con `openai/gpt-oss-20b` y `openai/gpt-oss-120b` en español. OpenAI está sin créditos (`insufficient_quota`) y Anthropic sin saldo (no usados).

---

## [v3.6.42] - 2026-12-17 (La IA vuelve: endpoint nuevo de GitHub Models)

### 🤖 Fix (`utils.py`)
- **URL de IA actualizada:** `get_mistral_response` apuntaba a `https://models.inference.ai.azure.com/chat/completions`, cuyo DNS ya no resuelve (`Name or service not known`, caso real 2026-12-17 13:08). Ahora usa `https://models.github.ai/inference/chat/completions` (nuevo endpoint de GitHub Models), mismo `GITHUB_TOKEN` y modelo `Codestral-2501`. Verificado desde la máquina: HTTP 200 con `mistral-ai/codestral-2501`, `openai/gpt-4o-mini` y `openai/gpt-4.1-mini`.
- Sin cambios de credenciales ni proveedor: el fallback de correo sin IA de v3.6.41 queda como respaldo.

---

## [v3.6.41] - 2026-12-17 (El correo se lee aunque la IA no esté disponible)

### 📧 Fix (`main.py` + `lang.json`)
- **Fallback de lectura de correo sin IA:** `read_email` hablaba el string de error de `get_mistral_response` (*"Error conectando con la IA."*) cuando el endpoint `models.inference.ai.azure.com` no resolvía (caso real 2026-12-17 13:08: `Name or service not known`). Ahora, si la respuesta es error de conexión o falta de token GitHub, Fina lee el correo tal cual: remitente, asunto y fecha, con nueva clave `msg_email_ai_fallback` en los 7 idiomas (`es, en, fr, de, ja, zh, pt`).
- Verificado: `py_compile`/`ast.parse` OK; cobertura de `lang.json` ×7.

---

## [v3.6.40] - 2026-12-17 (Fina escucha limpio con el ventilador prendido: RNNoise interno)

### 🔇 Core (`utils.py` + `binaries/librnnoise/`)
- **RNNoise interno en `listen()`:** streamer ctypes sobre `librnnoise.so` (empaquetada en el `.deb` vía `resources`, con candidatos `~/.local/lib`, árbol del paquete y sistema; toggle `RNNOISE_DENOISE` en ajustes, default activo si hay librería). Upsample lineal 16k→48k, frames de `rnnoise_get_frame_size()`, downsample por promedio; sin gate por probabilidad (salida denoised pura, amable con voz baja). Degrada a escucha cruda si la librería no carga.
- **Por qué interno y no PipeWire:** el nodo filter-chain/LADSPA en PipeWire 1.2.4 no arranca (−95) pese a DSP verificado por `applyplugin`, y el echo-cancel persistido por servicio entregaba silencio (degradó la escucha a cero en la máquina de prueba). Interno = solo afecta lo que Fina escucha, en cualquier distro, sin tocar el sistema ni la cadena de guitarra (nodo crudo en qpwgraph).
- Verificado: ventilador real −20,9 → **−28,7 dBFS** a través del streamer (muestras conservadas ±1 bloque), `listen()` smoke sin excepciones.

---

## [v3.6.39] - 2026-12-16 (Un «no» suelto ya no duerme a Fina)

### 🛡️ Core (`intent_classifier.py` + `main.py`)
- **Guardia anti-sueño accidental:** regla determinística de afirmación/negación corta (`sí/ok/dale/bueno/ajá/claro/perfecto/exacto -> yes`; `no/nop/nope/nada -> negative`, 0,95) antes de los embeddings. Causa raíz real 23:35:58: Vosk devolvió el fragmento «no» -> `sleep` (0,75) -> Fina entró en `sleep_now` y «no escuchaba» hasta decirle el nombre.
- **Fragmentos cortos ignorados:** en el bucle de conversación, `yes`/`negative` de ≤2 palabras se descartan en silencio y se sigue escuchando (la respuesta a la pregunta del timbre se consume antes, no se ve afectada).

---

## [v3.6.38] - 2026-12-16 (Wake + comando en un enunciado: directo, estilo Alexa)

### ⚡ Core (`main.py` + `utils.py`)
- **Wake+comando en el mismo enunciado:** nuevo helper `_wake_content()` — si el enunciado contiene «fina» y el resto clasifica como comando real (confianza > 0,6, distinto de `wake_up`), el texto sin el nombre queda **encolado** (`queued_command`) y el bucle de conversación lo ejecuta en su primera iteración, sin pasar por el «Esperando Comando…». El briefing de noticias se posterga cuando hay comando encolado.
- **Saliendo de `sleep_now`:** la función devuelve el texto que despertó (sin saludo welcome cuando trae comando) y el caller lo pasa por el mismo `_wake_content` para encolarlo. «Fina» sola mantiene el flujo clásico de saludo + espera.
- Causa raíz: «fina qué hora es» clasifica `wake_up` (0,83) y el contenido se descartaba; «fina subí el volumen» ni activaba. Verificado por clasificador: hora→`current_datetime` 0,99, chiste→`joke` 0,96, volumen→comando válido; sin «fina» no hay encolado (despierta sigue como siempre).

---

## [v3.6.37] - 2026-12-16 («Gracias» responde al instante: «De nada, capo»)

### ⚡ Core (`intent_classifier.py` + `main.py` + `lang.json` + `modismos.json` + `intents-*.json`)
- **Intent `thanks` nuevo:** regla determinística en el clasificador (frases exactas ×7 idiomas, 0.99) + patrones en los 7 `intents-{idioma}.json`. Antes «gracias» clasificaba `increase_volume` (0.91) — Fina subía el volumen en vez de agradecer.
- **Respuesta directa con modismo:** handler `thanks` que habla `get_idiom("thanks", i18n("msg_thanks_reply", "De nada."))` — categoría nueva en `modismos.json` por locale (es_AR «De nada, capo» y equivalentes fr/de/ja/zh/es_UY/es_ES/es_MX + default es/en) con fallback localizado ×7.
- **Vía rápida (fast-lane):** el bucle de conversación detecta el intent *antes* del modismo de pensamiento y lo saltea para intents locales instantáneos (`thanks`, `current_datetime`, `joke`, `uptime`, `battery_status`, `greeting`), reutilizando esa detección en el dispatch (sin doble clasificación). Lo que busca/procesa mantiene el aviso de pensamiento como siempre.
- Verificado: `gracias/muchas gracias/thank you/merci/danke/ありがとう/谢谢/obrigado -> thanks (0.99)`, `qué hora es -> current_datetime`, modismo es_AR devuelve «De nada, capo.».

---

## [v3.6.36] - 2026-12-16 (Tareas EDS en Mi Día + servidor CalDAV local de prueba)

### 📅 Core (`utils.py` + `App.vue`)
- **Proveedor EDS-tasks genérico:** `_eds_cache_events` unifica eventos y tareas (cachés `calendar/` y `tasks/` de EDS, mismo esquema `ECacheObjects`). El parser ICS ahora acepta `VTODO` (manda `DUE`, filtra `COMPLETED`/`CANCELLED`/`PERCENT-COMPLETE=100`, expande RRULE de tareas) y lee `VALARM` (`TRIGGER` relativo con `RELATED=END` soportado) como `announce_at`. Sin código por app: vale para Planify sincronizado por CalDAV, GNOME Tasks, Thunderbird y todo lo que viva en EDS.
- **Scheduler:** los ítems con `announce_at` (VALARM propio) se avisan a esa hora —mensaje «en N minutos» si anticipa al inicio— una sola vez por ocurrencia; el resto mantiene la ventana por `AGENDA_LEAD_MIN`.
- **UI:** ícono de tarea (`fa-list-check`) en Mi Día; toggle `AGENDA_TASKS_ENABLED` (default sí).
- Verificado con fixture (VTODO + VALARM −15 min + completada filtrada) y regresión de eventos reales (Dexter 21/12 sigue saliendo).

### 🖥️ Máquina de prueba (no va en el paquete)
- **Radicale 3.1.8** instalado como servicio en esta PC: HTTP solo en `127.0.0.1:5232`, auth htpasswd (clave generada en `~/.config/radicale/fina_generated_password.txt`, 600), colecciones `/claudio/calendario/` y `/claudio/tareas/` creadas y verificadas por CalDAV (PROPFIND principal 207, REPORT 207). Pendiente del usuario: cargar la cuenta en Planify (Sync → CalDAV: misma URL/usuario/clave) y suscribirla en Cuentas en línea de Cinnamon para que EDS cachee las tareas.

---

## [v3.6.35] - 2026-12-16 (Mi Día con tu calendario real + textos de la UI cableados)

### 📅 Agenda multi-distro (`utils.py` + `fina_api.py` + `main.py`)
- **Proveedores autodetectados (sin asumir escritorio):** EDS — caché sqlite `~/.cache/evolution/calendar/*/cache.db` (`ECacheObjects`, `occur_start/end` en texto `YYYYMMDDHHMMSS`, expansión RRULE propia acotada a la ventana) con nombres desde `~/.config/evolution/sources/*.source`; respaldo `.ics` locales de EDS; ICS conocidos (Orage, KOrganizer); configurables por el usuario `AGENDA_ICS_PATHS`/`AGENDA_ICS_URLS` (export/subscripción de Google, Stremio, Nextcloud) con caché horaria. Akonadi (KDE) queda best-effort experimental para validación en máquina KDE. Eventos externos: **solo lectura, jamás se modifican**.
- **Scheduler real** (reemplaza el stub `run_schedule_loop: pass`): hilo en `main()` cada 20 s — recordatorios de Fina vencidos se **anuncian por voz y se eliminan**; eventos de calendario se anuncian a su hora (o `AGENDA_LEAD_MIN` antes) una sola vez por ocurrencia. Los recordatorios guardan además `datetime` ISO parseado de la hora hablada (14:30 / 3 pm); los legacy se parsean y persisten al primer tick.
- **API:** `GET /api/agenda/day?date=` fusiona calendario + recordatorios Fina ordenados (`source`, `calendar_name`, `deletable`).
- **UI «Mi Día»:** reemplazada la línea de tiempo decorativa hardcodeada por eventos reales del día (hora, título, fuente, lugar, progreso del día, conteo real y estados vacíos cableados). Verificado en esta máquina: Dexter (21/12, feed de series), cumpleaños recurrente (expansión RRULE) y Navidad (Google) leen bien; hoy sin eventos muestra las fuentes presentes sin el aviso engañoso.

### 🧩 Textos de UI cableados (`src/App.vue`)
- ~36 textos fijos del template (títulos zenity, placeholders, etiquetas ESTADO/TOT/MES/PWR, encabezados de dominios, «Ingresa los 6 dígitos», ternarios ENCENDIDO/APAGADO) pasan a `t()` con claves ×7 nuevas; `placeholder="Search"` usa `ui_search` existente. Nombres propios (Dankopetro, Somfy, iRobot…) e idiomas nativos quedan como excepción deliberada.
- **5 claves de Python inexistentes creadas ×7:** `msg_deco_channel_query`, `msg_feature_not_supported`, `msg_iot_not_configured`, `systems_ready_no_conf`, `ui_loading_data` (antes caían siempre al fallback en español).

### 📏 Regla nueva en AGENTS.md
- **Multi-distro permanente:** toda capacidad dependiente del entorno se detecta vía proveedores con degradación elegante; nunca se asume un único escritorio/ruta/servicio fijo.

---

## [v3.6.34] - 2026-12-16 (Barrido i18n completo: ningún flujo queda solo en español)

### 🌍 Core (`main.py` + `utils.py` + `lang.json`)
- **Textos hablados sin i18n eliminados:** 19 literales en `main.py` (confirmación de contacto, saludo por nombre, voz cambiada, mensajes/llamadas, búsqueda web, batería, portapapeles, imagen, IP pública, niveles de volumen TV/deco, app del deco, ayuda de aprendizaje, temperatura, autenticación exitosa reusa `auth_success`) y 54 en `utils.py` (errores AC/TV/deco, volumen/brillo, IoT sin plugin, notas, recordatorios, backup, escaneo de red/WiFi, cámara, Reel, actualizaciones de sistema, autodestrucción, móvil/SMS…).
- **Plantillas devueltas por funciones:** ~75 `return` en `utils.py` (clima, noticias, notas, recordatorios, backup, moneda, puertos, aprender modismos, foto, temporizador, búsqueda de archivos/YouTube, errores de IA/PDF/imagen…) pasan a claves `msg_*` con placeholders. El clima unifica sus ramas en/pt/es en `msg_weather_now/tomorrow*` y `utils.i18n` acepta `lang=` explícito para respetar el parámetro de las funciones de clima.
- **Contenido propio ×7:** afirmaciones `msg_affirmation_1..8` y chistes `msg_joke_1..3` en lang.json; `tell_joke` ya no fuerza `pyjokes` en español.
- **Pantalla:** 9 textos de arranque (`ui_boot_*`, `ui_downloading_voice`) a claves; las **101 claves `proc_*`/`ui_*`/`sys_*` que `App.vue` usaba sin existir en `lang.json`** ahora existen ×7.
- **Huecos históricos cerrados:** 168 claves que solo tenían es/en (+pt) completadas en fr/de/ja/zh (y `ui_export` en pt); el sub-objeto `ui` de `lang.json` quedó armonizado con el nivel superior (70 claves que solo vivían ahí promovidas). **Verificación: 751 claves, los 7 idiomas completos aplanando `ui`, 0 faltantes, placeholders idénticos; `speak()` literales restantes: 0 en main.py, solo el prefijo «⏰» sin palabras en utils. Excepción neutra: formato `CPU: %, RAM: %`.**

---

## [v3.6.33] - 2026-12-16 (El correo ya no mata a Fina ni pregunta por correos que no hay)

### 📧 Core (`main.py` + `utils.py`)
- **Crash al revisar el correo corregido (real 21:18:25→21:18:50):** «revisar mi correo electrónico» → contó «0 no leídos» → preguntó «¿Quieres que los lea?» igual → al decir sí, `read_recent_unread_emails` devolvió `None` (sin no-leídos o en error) y el unpack mató el bucle principal (`main.py` dejó de correr; API/monitor/streamer quedaron huérfanos).
  - `count_recent_unread_emails`: `None` en error (loggeado), jamás 0-disfraz.
  - `read_recent_unread_emails`: tupla vacía `("", "", "", [])` sin no-leídos o en error — nunca `None`.
  - Flujo `read_email`: error → mensaje localizado y sigue; 0 → dice el conteo y **no pregunta**; >0 → pregunta, y al leer guarda el resultado antes de desempacar.
- **Latentes corregidos en la misma pasada:** `reply.lower()` y dos `listen(...).lower()` sin guarda (chequeo de gramática y modo) → `(listen(...) or "").lower()` (un `None` de Vosk ya no puede matar el bucle).
- **i18n ×7:** nuevas claves `msg_unread_emails_count`, `msg_email_check_failed`, `msg_email_sent`, `msg_email_recipient_not_found`; el conteo «Tenés {n} correos…» deja de ser un f-string en español.

---

## [v3.6.32] - 2026-12-16 (El «No» al timbre también se escucha con Fina dormida)

### 💤 Core (`main.py` + `utils.py`)
- **`sleep_now` consume la pregunta del timbre:** nuevo parámetro `answer_consumer`; cada utterance dormida pasa primero por `_consume_doorbell_answer_for_sleep` (wrapper tri-estado: eco -> sigue dormida y pendiente viva; sí/no -> resuelve, habla su confirmación y sale SIN el modismo welcome; sin pendiente/ajeno -> False y el despertar normal no cambia). Causa raíz real 21:02: Fina dormida desde las 21:00:37 ignoró el «No» (capturado solo por el chequeo de wake-word), el timer de 20 s cerró solo a las 21:02:32 y recién despertó a las 21:02:39 cuando se dijo «Fina».
- **Briefing de noticias:** la respuesta de alta también pasa por `_consume_doorbell_close_pending` antes de disparar el briefing.

---

## [v3.6.31] - 2026-12-16 (La pregunta de cierre sale al instante y el «No» por voz funciona)

### 🔔 Plugin Doorbell M8 3.5.38
- **Aviso de colgado temprano:** `hang_up_doorbell(notify_early=True)` emite `doorbell-hangup` apenas sale el tap de colgar (nodo rápido/encontrado/notificación/respaldo), antes del chequeo ANR post-tap y del cleanup. Flag `_HANGUP_NOTIFIED` para no duplicar al final del flujo (éxito y conexión fallida). Medido antes: tap 20:47:36,2 → pregunta 20:47:42,7 (6,5 s); objetivo ~2 s.

### 🗣️ Core (`main.py`)
- **`_consume_doorbell_close_pending` ya no cancela en silencio:** el eco de la propia pregunta («…¿Cierro la ventana…?», con «cierro») se traga sin cancelar ni procesar; cualquier otro texto ajeno deja la pregunta pendiente hasta su timeout de 20 s. Cada respuesta recibida queda logueada (`🚪 Respuesta a la pregunta de cierre: ... -> no/yes/otra`). Causa del «le digo NO y no hace nada» del 2026-12-16: un texto ajeno (eco) mataba la pregunta antes del «No» del usuario; solo funcionaba el botón en pantalla.
- Pedir la vista (`show_doorbell_stream`, gracia y conversación) limpia la pregunta pendiente: el timer ya no cierra el panel mientras mirás.

---

## [v3.6.30] - 2026-12-14 (El widget de batería del timbre ya no inventa un 90%)

### 🔋 Frontend (`src/App.vue`)
- `doorbellBattery` arranca en `null`: sin lectura exitosa muestra **—** (ícono neutro) en vez del 90% de ejemplo. Verificado en vivo: el script devuelve el valor real de la nube (89% al momento de la verificación).
- `refreshDoorbellStatus` prioriza la ruta instalada `~/.config/Fina/plugins/Doorbells/Tuya/M8/doorbell_status.py` (mismo criterio que `hangUp`/`testDoorbell`); el `find` bajo `.local_lab` queda solo como respaldo. **Pendiente histórico cerrado** — la sección "Pendientes" de AGENTS.md queda vacía/sin ítems.

---

## [v3.6.29] - 2026-12-14 (Contador regresivo de vistas + setpoint del aire conservado al apagar)

### 🔔 Plugin Doorbell M8 3.5.37 + core
- **Contador diario de vistas previas con límite aprendido:** estado persistente `~/.config/Fina/doorbell_preview_state.json`; presupuesto asumido 10/día (solo display) hasta conocer el real; el -23 fija `limite_aprendido` y bloquea intentos por el resto del día (evento `doorbell-preview-quota` → `msg_doorbell_preview_quota` ×7 hablado por el core) sin tocar la página del dispositivo. `doorbell-preview-state` alimenta el badge `ui_doorbell_previews_today` ×7 del panel (vía `doorbell_preview` en `/api/state` y `/api/doorbell-panel-state`).
- Verificado en la consola de desarrollador de Tuya: el cupo -23 no aparece en IoT Core (packs 0/0,2 USD, Device Pool 0/50, 74 APIs sin servicio de preview) — es cuota de la app de consumo; por eso se aprende empíricamente.

### 🌡️ Frontend (`src/App.vue`)
- **Fix 17° al apagar:** ambas fusiones de `ac_status` (polling y brain-event) solo aceptan `temp` cuando el payload trae `power: true`; apagado se conserva la última temperatura de encendido (el registro de setpoint en standby trae 17 sin significado).

---

## [v3.6.28] - 2026-12-14 (Si Tuya limita la vista previa, Fina avisa y no insiste)

### 🔔 Plugin Doorbell M8 3.5.36
- **Detección del límite de vista previa de Tuya (-23):** el bucle de confirmación de `liveview_doorbell` busca `límite máximo` / `vista previa` / `(-23)` en los dumps y corta el intento de inmediato con la salida honesta (voz localizada + cierre del panel), **sin re-tocar** el centro de video (re-tocar abriría otra sesión de preview contra el mismo límite). Visto en vivo 20:54 tras 7 lanzamientos de vista en vivo en el día; las llamadas por timbre no se ven afectadas (cupo solo de la página del dispositivo).

---

## [v3.6.27] - 2026-12-14 (La vista en vivo espera el canal cifrado y avisa si el timbre se duerme)

### 🔔 Plugin Doorbell M8 3.5.35
- **`liveview_doorbell` consciente de la negociación:** los dumps con `canal cifrado`/`configurando`/`recuperando`/`conectando` ya no confirman éxito en falso (el chequeo «sin en reposo» lo hacía mientras Tuya construía el canal); cuentan como en curso, con re-toque único del centro de video si persisten >20 s.
- **Detección de sueño:** si el dump dice «en reposo» durante la negociación, el intento corta ahí.
- **Salida honesta `_liveview_fail_exit`:** mensaje de falla localizado hablado + `doorbell-close-window` (cierra el panel con aviso) en todo camino de falla — fin del spinner eterno visto en vivo 20:42–20:43.

---

## [v3.6.26] - 2026-12-14 (El timbre tiene 50 s para conectar y el panel dice por qué si no llega)

### 🔔 Plugin Doorbell M8 3.5.34
- **`wait_for_connection` 25→50 s:** re-pautado en vivo 12:22 — la negociación seguía en «Llamando en progreso…» al vencer los 25 s y el monitor colgaba; el panel mostraba esa pantalla sin video y parecía una falla del stream (el MJPEG andaba). Mismo plazo que `--liveview`.
- **Evento `doorbell-connection-failed`** emitido antes de colgar; contador `doorbell_conn_failed_seq` en `fina_api.py` (estado + `/api/doorbell-panel-state`) y derivado por el watcher de `main.py`.

### 🖥️ Panel del timbre honesto (`src/App.vue`)
- Banner rojo con `ui_doorbell_conn_failed` (×7) cuando la conexión vence, vía contador del polling (inmune al pending_command de un slot), pending_command y brain-event.
- Spinner inicial con `ui_doorbell_connecting` (×7): reemplaza el «Iniciando Enlace...» hardcodeado.

### 👆 Taps por nodo más pacientes
- `tap_node`: timeout ADB 6→10 s + 1 reintento (el tap de colgar de las 12:22:38 había travado los 6 s).

---

## [v3.6.25] - 2026-12-14 (La vista del timbre no se corta sola)

### 🎥 Gracia extendida por panel abierto
- **`main.py`:** `_doorbell_bypass_wake()` — además de la ventana de 40 s desde el hangup, los intents de vista del timbre se ejecutan sin wake word **mientras el panel siga abierto** en la UI (consulta de estado solo cuando el intent matchea). Cubre el caso real: mirar dos minutos y decir *"cerrá la cámara del timbre"* sin decir «Fina» antes (antes: «Intente de nuevo» por gracia vencida).

### 🔔 Plugin Doorbell M8 3.5.33
- **`--liveview` sin BACK al fallar:** plazo de confirmación 25→60 s con chequeos por dump cada ~8 s (sin «en reposo» en la página del dispositivo = conectado). El BACK de timeout cortaba la sesión que el usuario estaba mirando cuando Tuya tardaba en conectar (visto en vivo 11:42).
- **`streamer.py`:** se evaluó `--time-limit 600` y **no va**: probado en el dispositivo, Android/Waydroid lo rechaza («outside acceptable range [1,180]») y el flujo quedaba muerto (visto en vivo al verificar). Se mantiene 180 s con reinicio suave.

---

## [v3.6.24] - 2026-12-14 (Cerrar la vista del timbre se escucha como lo digas)

### 🎥 Cierre de vista en vivo robusto a la frase
- **Patrones ampliados** en `close_doorbell_liveview` (×7 idiomas): formas de tú (*cierra/apaga la cámara del timbre*), *"cerrar la vista en vivo del timbre"* y cortas (*"cerrá timbre"*). La frase genérica «salí de la cámara» sigue reservada para las cámaras IP.
- **`_handle_doorbell_grace_intent`:** `close_doorbell_window` ahora también lanza `--liveview-close` (inofensivo si no hay vista abierta, el monitor verifica la actividad): cualquier «cierra…timbre» escuchado termina la vista en vivo + cierra el panel.
- **Gracia post-timbre 60→40 s** (ventana útil real tras colgar; fuera de ella rige el wake-word normal).

---

## [v3.6.23] - 2026-12-14 (Login biométrico que anda + stream en HD nativo)

### 🔐 Autenticación al despertar (voz en la cadena + gracia de sesión)
- **`auth/fingerprint_auth.py`:** paso de **voz manos libres** entre cara y huella (prompt localizado, grabación de 3 s, `identify_user` contra el perfil enrolado con umbral adaptativo para audios cortos); la cara ahora avisa por voz (`msg_face_looking` ×7) y tiene 8 s (antes 3,5 s sin aviso); **gracia de sesión de 1 h** (`LAST_AUTH_TS` en settings) para el wake-gate — apagar/reiniciar/suspender fuerzan biometría completa (`force=True`).
- **`main.py`:** ventana de gracia post-timbre 60→30 s (la ventana útil real tras colgar).
- **Plugin Doorbell M8 3.5.31:** streamer a resolución nativa 450×820 @ 1,5 Mbps y MJPEG 15 fps q14 (antes 320×576@500 kbps q20 re-escalado en el panel).

---

## [v3.6.22] - 2026-12-14 (Ver el timbre sin decir «Fina» primero)

### 🎥 Gracia post-llamada para la vista del timbre
- **`main.py`:** ventana de gracia de 60 s desde el `doorbell-hangup` (`_doorbell_grace_until`). Durante la gracia, los intents de vista del timbre (`show_doorbell_stream`, `close_doorbell_liveview`, `close_doorbell_window`) se ejecutan **sin wake word ni biometría** en el wake-loop, vía `_handle_doorbell_grace_intent` (mismo handler que reutiliza el dispatch normal).
- **Bonus:** responder "no" a la pregunta de cierre —por voz (`_consume_doorbell_close_pending`) o tocando **No, dejar** en pantalla (detectado por el watcher vía `doorbell_close_declined`)— lanza automáticamente `monitor --liveview` para seguir viendo la puerta en la ventana despierta.

---

## [v3.6.21] - 2026-12-14 (Cerrar la vista en vivo del timbre por voz)

### 🎥 Salida limpia de la vista en vivo
- **Intent `close_doorbell_liveview`** (patrones en los 7 idiomas, sin la frase genérica «salí de la cámara», reservada para las cámaras IP): lanza `monitor --liveview-close`, cierra el panel y confirma por voz (`msg_doorbell_live_closed` ×7).
- **Plugin Doorbell M8 3.5.30:** `close_liveview()` sale por BACK desde `TRCTSmartCameraPanelActivity` y verifica el foco en home; `hang_up_doorbell()` lo reutiliza cuando se cuelga desde la vista en vivo en vez de buscar el nodo de llamada.

---

## [v3.6.20] - 2026-12-14 («Mostrame el timbre» + i18n completa)

### 🎥 Vista en vivo del timbre por voz (requiere plugin Doorbell M8 3.5.28)
- **Intent `show_doorbell_stream` ampliado** en los 7 idiomas (*"mostrame el timbre"* y variantes). El handler ahora lanza el modo `--liveview` del monitor (navegación por nodos: `tv_enter_panel` → zona de video → confirmación por captura + dump), abre el panel y habla el texto localizado. Solo despierta dentro de la ventana posterior a un toque; dormido, Fina avisa que está dormida en tu idioma.
- **`main.py`:** la pregunta de cierre y sus respuestas pasan por `i18n()` (`msg_doorbell_close_*` ×7); `_consume_doorbell_close_pending` acepta sí/no en los 7 idiomas (sets por idioma + intent `yes` como apoyo) y la normalización preserva CJK.
- **`fina_plugin_integration.py`:** el anuncio de toque usa `msg_doorbell_someone` localizado.

### 🌍 Backfill de idiomas (regla nueva en AGENTS.md)
- `lang.json`: claves nuevas del timbre en los 7 idiomas y `msg_doorbell_hangup` corregida en fr/de/ja/zh/pt (antes relleno EN/ES).
- `intents-{fr,de,ja,zh,pt}.json`: patrones reales para `show_doorbell_stream` (reemplazan stubs), `hangup_doorbell` (estaban vacías), `close_doorbell_window` (ausente) y `yes` reforzado.
- **`AGENTS.md`:** regla obligatoria — todo texto hablado/visible y todo patrón de escucha nuevo o modificado existe en los 7 idiomas, con chequeo de cobertura antes de cerrar el cambio.

---

## [v3.6.19] - 2026-12-13 (El panel frontal muestra si el aire está encendido)

### ❄️ Aire acondicionado: estado y watts visibles
- **`src/App.vue`:** el widget frontal del clima suma la fila **ESTADO** (ENCENDIDO verde / APAGADO) atada a `acState.power`. Antes ese indicador solo existía en la sección de detalle; en el frente no había forma de saber si estaba prendido salvo que PWR no fuera 0.
- **Plugin Aire Acondicionado 1.2.0 (`clima.py`):** el hack de energía Surrey junta los frames de respuesta de los tres subcomandos y parsea por tipo de frame (la unidad rota tipos 0x50/0x12/0x44/0x43 sin importar lo pedido). Los watts se buscan en el frame 0x43 (bytes 15/16) y en el 0x50 (u16be), con rango de plausibilidad; sin lectura válida se envía `null` (la UI muestra `—`) en vez del `0.0` fijo anterior. El deep-dive mostró además que `AC_IP=192.168.0.213` es el aire (IP fija en el router, `net_ac_12FF`) y que la MAC guardada como del timbre era la del aire: settings corregidos (`AC_ID` cargado, timbre con IP candidata `.11` y MAC vacía para reaprender la real).

### 🔔 Timbre (plugin Doorbell M8 3.5.26)
- Síntesis serial tras conectar y poll de `enabled` a 1,2 s: las trabas de Tuya tras atender (13:50 y 13:56) correlacionan con la síntesis en hilo durante la negociación y el poll a 0,8 s, no con la cadencia de dumps de conexión (probado: también se trabó a 5 s). Detalle en el README del plugin.

---

## [v3.6.18] - 2026-12-13 (La pregunta, una sola vez y a los ~14 s)

### 🐛 Pregunta de cierre repetida dos veces seguidas
- **`main.py`:** la reserva de la pregunta (`_doorbell_close_pending_until`) se toma *antes* de llamar a `speak()` y se suma una ventana de 10 s desde la última pregunta (`_doorbell_last_ask_ts`). Causa: `speak()` bloquea ~3 s (cola de voz), así que la segunda llegada del evento (watcher API, ~1 s después) no veía reserva alguna y repetía la pregunta.
- **Plugin Doorbell M8 3.5.24:** escucha post-saludo 6→3 s, asentamiento del micrófono 0,9→0,7 s, chequeo ANR post-colgar con timeout de 2 s y `wait_for_call_end` acotado a 2,5 s.

---

## [v3.6.17] - 2026-12-13 (La pregunta de cierre se escucha siempre)

### 🐛 Evento de cierre perdido si el monitor no era hijo de plugin_manager
- **`fina_api.py`:** contadores `doorbell_ring_seq`/`doorbell_hangup_seq` incrementados en `queue_command`, expuestos por `/api/doorbell-panel-state`.
- **`main.py`:** watcher por polling (1 s) que deriva cambios de secuencia a `plugin_integration._handle_plugin_event`, reutilizando el anuncio de timbre y la pregunta de cierre. Dedupe en `_on_doorbell_hangup_event` si el evento llega además por stdout. Causa raíz: con el monitor lanzado a mano a las 13:26, el `doorbell-hangup` nunca llegó a la integración y Fina no preguntó (logs sin línea 🚪 ni GET de estado).

### 🔔 Saludo completo y sin auto-escucha (plugin Doorbell M8 3.5.23)
- Asentamiento de 0,9 s del micrófono de Tuya tras el DOWN y restitución de la fuente real antes de reproducir: el visitante ya no pierde el comienzo de la frase y Fina ya no se transcribe a sí misma durante el saludo.

---

## [v3.6.16] - 2026-12-13 (La pregunta de cierre del panel sí se escucha)

### 🐛 Causa raíz: 422 al publicar el estado del panel
- **`fina_api.py`:** `StateUpdate.status` pasa a opcional. La UI posteaba `{doorbell_panel_open}` sin `status` → FastAPI respondía 422 y el estado nunca se guardaba: el cerebro creía el panel siempre cerrado, no preguntaba por voz al colgar y el comando de cierre respondía "no está abierta" con el panel visible. Evidencia: dos `POST /api/state 422` en `api_services.log` en los instantes de apertura/cierre.
- **Circuito "No, dejar":** nuevo campo `doorbell_close_declined` (UI → API → cerebro). El botón No en pantalla lo marca y el timeout de 20 s ya no cierra lo rechazado; si el panel ya se cerró por click, el timeout tampoco hace nada.
- **`main.py`:** logs de diagnóstico del flujo (estado consultado al colgar y al ejecutar el comando de cierre).

---

## [v3.6.15] - 2026-12-13 (Voz al timbre y cierre del panel con pregunta)

### 🔔 Voz al visitante (requiere plugin Doorbell M8 3.5.21)
- La síntesis del saludo se hace con Piper directo antes del PTT y la reproducción es bloqueante vía `paplay --device=FinaVoice` con el PTT presionado. Antes: `utils.speak` era asíncrono (Popen sin espera, ~4,5 s de import) y reproducía con `aplay`, que ignora el sink virtual — el visitante no escuchaba nada. Detalle en el README del plugin.

### 🪟 Pantalla del timbre: cierre con pregunta
- **`main.py`:** listener `doorbell-hangup` registrado (antes no existía). Si el panel está abierto, Fina pregunta por voz "La llamada terminó. ¿Cierro la ventana del timbre?" y deja confirmación pendiente 20 s: **sí** cierra, **no** deja abierto, **sin respuesta cierra sola** anunciándolo. Las respuestas se resuelven por texto en ambos bucles de escucha (sin wake word).
- **Intent nuevo `close_doorbell_window`** (`intents-es.json`/`intents-en.json`): *"cierra/cerrá la ventana del timbre"* cierra **solo la ventana** (no cuelga la llamada; para eso sigue `hangup_doorbell`).
- **`fina_api.py`:** campo `doorbell_panel_open` en el estado + endpoint `GET /api/doorbell-panel-state` (sin consumir `pending_command`, a diferencia de `/api/state`).
- **`src/App.vue`:** rama `doorbell-hangup` en el Command Bridge por polling (ausente: el panel nunca se cerraba por eventos), manejo en `brain-event`, comando `doorbell-close-window`, barra de pregunta Sí/No sobre el video y publicación de `doorbell_panel_open` al abrir/cerrar.

---

## [v3.6.14] - 2026-12-13 (Panel del timbre confiable y arranque no destructivo)

### 📺 Panel del timbre (UI)
- **`App.vue`:** nuevas `openDoorbellPanel()` / `closeDoorbellPanel()` centralizadas y usadas por ambos manejadores de `doorbell-ring` (sondeo y `brain-event`). El panel arranca el streamer, fija la URL a los 900 ms (reintento con `--trigger` a los 2500 ms si falla, máximo 8×1,5 s) y libera el stream al colgar. Antes el overlay quedaba en "Iniciando Enlace..." porque los handlers de ring nunca fijaban `streamUrl`.

### 🖥️ Arranque de Android
- **`scripts/start_hidden_system.sh`:** si Waydroid está `RUNNING` no reinicia nada (el `session stop` + `pkill` indiscriminado mataba la sesión en pleno uso, incluso en medio de una llamada). Parsea `IP address:` aceptando tabulador y el fallback X11 ya no mata un Weston sano.
- **`src-tauri/src/lib.rs`:** patrones `pkill -f` entre corchetes en `kill_children` para no auto-matarse.

### 🔔 Plugin Doorbell M8 3.5.20 (repo `Fina-Plugins-Market`)
- Atender esperando `enabled=true`, detección por actividad de llamada, PTT por `fl_single_talk` con motionevent, cuelgue por nodo con respaldo seguro, recuperación verificada ante ANR de Tuya, instancia única con `flock`, ping diagnóstico tolerante y emisión de `doorbell-hangup` en todos los caminos para que el panel siempre cierre.

---

## [v3.6.13] - 2026-12-12 (Arranque Android confiable y stream del timbre)

### 🔌 Arranque de Android / ADB
- **Timeout realista:** `wait_for_adb` pasa de 60 s a **180 s** (y `ensure_infrastructure` espera hasta **240 s**), con log de progreso cada 15 s. El arranque en frío de Waydroid ya no se interpreta como fallo.
- **Reconexión limpia:** nuevo `reconnect_adb()` hace `adb disconnect` + `connect` y verifica `sys.boot_completed=1`. Se usa antes de declarar "Weston fantasma".
- **Auto-reparación en marcha:** el bucle del monitor comprueba ADB cada ~10 ciclos; si está caído u `offline`, reconecta y, si no vuelve, reconstruye la infraestructura.
- **`main.py`:** el chequeo de arranque usa la IP real de `waydroid status` (antes `127.0.0.1`, que nunca conectaba).
- **`start_hidden_system.sh`:** sondea `sys.boot_completed` hasta **120 s** en vez de un único chequeo a los 15 s; el fallback a X11 queda solo si realmente no arranca.

### 📺 Stream del timbre
- **`start_streamer` (Rust):** busca el streamer en `~/.config/Fina/plugins/Doorbells/Tuya/M8/streamer.py` y mantiene las rutas antiguas como fallback. Antes apuntaba a `plugins/doorbell/` (inexistente) y el botón "Ver" no mostraba nada.
- **`streamer.py`:** ADB por defecto `192.168.240.112:5555` y reconexión antes de cada captura.
- **`App.vue`:** solo muestra el video si el streamer arrancó; reintentos limitados (8) con espera de 1,5 s en vez de recarga infinita.

### 🔔 Configuración
- El Timbre se registra como **dispositivo** (`type: Timbre`) además de `apis.TIMBRE_IP`.
- Plugin Doorbell M8 actualizado a **3.5.12**.

---

## [v3.6.12] - 2026-12-12 (Timbre: atender/PTT/colgar por nodo y stream headless)

### 🔔 Timbre / Plugin Doorbell (M8) — 3.5.11
- **Atención por nombre de nodo (UI Automator):** Fina ya no toca coordenadas fijas. Al detectar el toque busca `com.tuya.smart:id/btn_notification_accept` / `speaker_accept` o el texto **“Atender”**, y si no está visible abre el panel de notificaciones y reintenta. Las coordenadas quedan solo como último respaldo.
- **Push-to-talk determinista:** espera el nodo del PTT (`ll_single_talk_button`, `camera_full_talk_btn`, `camera_full_talking_btn`, etc.), hace `input motionevent DOWN`, reproduce el mensaje por `FinaVoice` y hace `UP`. El swipe de 10 s se conserva solo como fallback.
- **Colgar por nodo:** busca `tv_doorbell_close`, `speaker_reject` o `btn_notification_reject` (“Colgar”) y, si los controles están ocultos, toca el centro del panel para mostrarlos.
- **Plan 1 (`postTime=0`):** cuando Tuya no publica `postTime`, se usan `when`, `mCreationTime`, `creationTime`, `mUpdateTimeMs`, etc. Si no hay ninguna hora, el aviso se dispara por ser una notificación **nueva** respecto de la línea base.
- **Re-timbre garantizado:** los IDs que dejan de estar activos se podan, así un segundo toque con la misma clave vuelve a avisar.
- **Sin doble voz:** el monitor ya no dice “Alguien toca el timbre”; solo la integración anuncia “Alguien está en la puerta”.
- **Diagnóstico:** `monitor_ergen.py --ui-probe` lista los nodos visibles; `--hangup` cuelga por nodo. Los dumps se guardan en `~/.config/Fina/Logs/<fecha>/doorbell_ui_*`.

### 🖥️ Infraestructura y stream
- **Weston headless:** `scripts/start_hidden_system.sh` usa `weston --backend=headless --socket=wayland-1` (Weston 13), elimina `kdocker`/`xdotool`, comprueba que Waydroid arrancó (`sys.boot_completed=1`), aplica `svc power stayon true` y reintenta automáticamente con X11 si el headless falla. El display virtual sigue produciendo frames, por lo que el stream MJPEG (`:8555`) no se congela.
- **`scripts/hangup_doorbell.py`:** delega en `monitor_ergen.py --hangup` y corrige la detección de la IP de Waydroid (`IP address:`).
- **`src/App.vue`:** el botón de colgar usa la ruta instalada del plugin M8 (`~/.config/Fina/plugins/Doorbells/Tuya/M8/`).

### 🧪 Pruebas
- `test_doorbell_parser.py` ampliado con `postTime=0`, respaldo por `when`, re-timbre y selectores de nodo (id, texto es/en, centro y ausencia) usando XML de UI Automator, sin Waydroid.

### 📦 Market de plugins
- Plugin `Doorbell` actualizado a **3.5.11** y publicado en `dev` + `main`.

---

## [v3.6.11] - 2026-12-11 (Timbre: fin de falsos avisos, IP opcional y descubrimiento por MAC)

### 🔔 Timbre / Plugin Doorbell (M8)
- **Falsos avisos al abrir Fina:** el monitor trataba cualquier notificación preexistente de Tuya en Waydroid como un toque nuevo (`last_notif_id = ""`). Ahora establece una **línea base** en la primera lectura, ignora notificaciones persistentes/de servicio (`ONGOING`/`FOREGROUND_SERVICE`), exige `postTime` fresco (<30 s), descarta la sección de archivo de `dumpsys`, filtra por texto visible (título/mensaje) con palabras negativas (desconectado/online/batería/movimiento) y aplica 30 s de gracia tras el arranque.
- **Persistencia:** los IDs vistos se guardan en `~/.config/Fina/doorbell_notif_state.json`, de modo que reiniciar Fina no vuelve a disparar avisos viejos.
- **Ping solo diagnóstico:** la transición offline→online ya no anuncia una visita; el aviso depende de una notificación nueva de Tuya.
- **IP opcional:** el monitor ya no entra en “vigilancia pasiva” si falta `TIMBRE_IP`; sin IP sigue detectando por notificaciones.
- **Descubrimiento por MAC (Fase 2):** nueva clave `TIMBRE_MAC`. El monitor resuelve la IP actual desde la MAC (tabla ARP + ping sweep bajo demanda) y actualiza `TIMBRE_IP` en `settings.json` cuando cambia. Si el timbre responde al ping, aprende su MAC automáticamente.
- **UI (`src/App.vue`):** el tipo **Timbre** se puede asignar desde *Escanear Red* (guarda MAC e IP); la pestaña Timbre muestra “MAC del Timbre” e “IP (opcional)”.
- **`iot/network_scan.py`:** agregados OUIs Tuya (`34:5B:BB`, `18:69:D8`, `10:D5:61`) y Realtek (`00:E0:4C`) para identificar el equipo en el escaneo.

### 🛡️ Defensa en el core
- **`fina_plugin_integration.py`:** los eventos `doorbell-ring` se silencian durante los primeros 60 s del arranque y se deduplican en una ventana de 10 s, como red de seguridad ante plugins desactualizados.
- **`utils.py`:** los comandos de voz del timbre leen `TIMBRE_IP` (antes `DOORBELL_IP`, que nunca coincidía) y `show_doorbell_image/stream` abren el panel/streamer local en vez de endpoints HTTP inexistentes del M8.
- **`lanzar_fina_simple.sh`:** evita lanzar un segundo `monitor_ergen.py` si el plugin ya está instalado (lo arranca `plugin_manager`).

### 📦 Market de plugins
- Plugin `Doorbell` actualizado a **3.5.10** con la nueva detección, persistencia e identidad por MAC.

---

## [v3.6.10] - 2026-12-10 (Fix OpenCV 4.x `CascadeClassifier` y Umbral Corto de Voz)

### 🔐 Biometría y Dependencias
- **`requirements.txt` y `lanzar_fina_simple.sh`:** Fijado `opencv-python-headless<5.0` y verificado `hasattr(cv2, 'CascadeClassifier')` en el lanzador, ya que OpenCV 5.x eliminó `CascadeClassifier` y rompía `auth/face_auth.py` y `plugins/biometria/train_face.py`.
- **`auth/voice_auth.py`:** Ajustado el umbral adaptativo para comandos cortos (`< 1.0s`) a `0.52` para mejorar la detección de palabras sueltas.

---

## [v3.6.9] - 2026-12-10 (Ajuste de Precisión Facial y Voz para Comandos Cortos)

### 🔐 Biometría de Cámara y Voz
- **Cámara (`auth/face_auth.py`):** Descarte de los primeros 5 frames de calentamiento al abrir la webcam para estabilizar autoexposición (evitando fallos en cámaras USB tras dispositivos virtuales como `v4l2loopback`), ampliación de timeout a `5.0s` y ajuste de umbral (`0.50` / `0.65`) para mayor tolerancia a cambios de iluminación.
- **Voz (`auth/voice_auth.py`):** Mínimo de voz útil reducido de `0.4s` a `0.25s` y umbral adaptativo (`0.56` para comandos cortos `< 1.0s`, `0.65` para frases largas) para identificar correctamente palabras sueltas como `"adiós"`.

---

## [v3.6.8] - 2026-12-10 (Biometría Completa, Fallback de Contraseña y Estabilidad de Core)

### 🔐 Autenticación y Biometría
- **Reconocimiento Facial (`auth/face_auth.py`):** Nueva verificación rápida por cámara web contra `~/.config/Fina/faces/<usuario>/` usando `opencv-python-headless` (CLAHE + `matchTemplate` + histogramas, timeout 3.5s) integrada antes de pedir huella en `authenticate_user()`.
- **Fallback de Contraseña (`auth/fingerprint_auth.py`, `src/App.vue`):** Agregado `import time`, corregido `false` → `False` y conectado `show_password_field` / `auth_error` en polling y eventos de la UI para mostrar el cajón de contraseña y respetar los 45s por intento.
- **Biometría de Voz (`auth/voice_auth.py`):** Shim automático de `pkg_resources` para Python 3.12+ (`webrtcvad`/`resemblyzer`), caché en memoria de perfiles `.npy`, eliminación de DC offset, normalización suave de voces bajas y filtro de duración mínima de voz útil.

### 🧹 Limpieza y Cobertura de Intents
- **`utils.py`:** Eliminadas 7 definiciones duplicadas que quedaban pisadas (`update_ui_state`, `_get_deco_plugin_path`, `_get_deco_plugin`, `deco_set_channel_cmd`, `deco_volume_up_cmd`, `deco_volume_down_cmd`, `deco_mute_cmd`).
- **`main.py`:** Agregados manejadores para los 4 intents faltantes de `intents-es.json` (`check_solar_battery`, `check_lock_status`, `fridge_status`, `start_washing_machine`).

---

## [v3.6.7] - 2026-12-09 (Detección Automática de Idioma en UI)

### 🌐 Internacionalización (i18n)
- **`fina_api.py` (`/api/system/info`):** Expone `sys_lang` detectado del sistema operativo (`utils.get_sys_lang()`).
- **`src/App.vue`:** Si `FINA_LANGUAGE` no está configurado en `settings.json`, `t()` y el clima usan automáticamente el idioma del sistema/navegador (`detectedSysLang`) en lugar de forzar inglés (`en`); además se agregó `Portugués (pt)` al selector de idioma.

---

## [v3.6.6] - 2026-12-09 (Optimización y Limpieza de `requirements.txt`)

### 📦 Dependencias
- **`requirements.txt`:** Agregado `opencv-python-headless` (para `train_face.py`), corregido `wikipedia-api` → `wikipedia` (para `utils.py`), reemplazado `weasyprint` por `fpdf2` (puro Python) y eliminadas 20 librerías sin uso, duplicadas o pesadas (`face-recognition`, `scikit-learn`, `pymupdf`, `gTTS`, `pyttsx3`, `soundfile`, `pydub`, `markdown`, etc.).
- **`plugin_manager.py`:** Eliminado el fallback inválido `import PyYAML as yaml`.

---

## [v3.6.5] - 2026-12-09 (Hotfix Crítico: Arranque de `fina_api.py` con `python-multipart`)

### 🔌 Backend API (`:18000`)
- **`requirements.txt` & `lanzar_fina_simple.sh`:** Agregado `python-multipart` (y verificación de `import python_multipart` en el lanzador). Sin este paquete, FastAPI abortaba al registrar `@app.post("/api/system/plugins/install_zip")` dejando caído el puerto `:18000` (lo que impedía cargar Settings, Clima, Estado del Sistema y rutas para Correos).

---

## [v3.6.4] - 2026-12-09 (Hotfix: Estado del Sistema vía API y Correos en Agenda)

### 🛡️ Seguridad → Estado del Sistema y 📧 Agenda
- **Endpoint `/api/system/stats` (`fina_api.py`, `src/App.vue`):** `getSystemStats()` ahora consulta primero `GET /api/system/stats` (sin depender de subprocesos shell ni de `projectRoot`) y los eventos `fina-state` hacen merge en `systemStats` para no sobrescribir `cpu.freq` ni `net`.
- **Correos recientes (`scripts/mail_reader.py`):** Si no hay correos sin leer (`UNSEEN`), hace fallback a `ALL` para mostrar igualmente los últimos 5 correos en Agenda.

---

## [v3.6.3] - 2026-12-09 (Hotfix: Clima vía API Polling)

### 🌦️ Clima en Pantalla Principal
- **Polling HTTP (`/api/state`) en [`src/App.vue`](src/App.vue):** Extraído `applyWeatherData()` y conectado también al bucle de polling `/api/state` (además de `brain-event`), ya que el backend envía `weather_data` por HTTP POST a `:18000/api/state`.
- **Timeout HTTP en [`utils.py`](utils.py):** Aumentado de `0.05s` a `0.2s` en `update_ui_state()` para evitar que `weather_data` se descarte al actualizar `/api/state`.

---

## [v3.6.2] - 2026-12-09 (Hotfix Integral de UI, Telemetría y Market)

### 🖥️ Correcciones en Interfaz y Sincronización (`src/App.vue`)
- **📺 TV y Deco simultáneos**: Eliminado el `return` temprano en `detectTvIp()` para escanear en paralelo todos los dispositivos configurados en `settings.json`, selección automática de habitación inicial con dispositivo activo y limpieza/actualización de IP al cambiar de habitación.
- **🌦️ Clima en pantalla principal**: Procesamiento de `payload.weather_data` desde los eventos `fina-state` del backend para reflejar temperatura, descripción, ciudad, humedad, viento y sensación térmica reales al instante.
- **🛡️ Seguridad → Estado del Sistema**: Reactivado `getSystemStats()` tras asegurar `projectRoot` para mostrar frecuencia de CPU, tráfico de red, RAM, disco y uptime.
- **📧 Agenda (Correos)**: Sincronización garantizada de `projectRoot` y `pythonExecutable` mediante reintentos en `syncSystemInfo()` antes de ejecutar `mail_reader.py`.
- **🧩 Market de Plugins**: Reescrita la carga usando una única consulta a la API `git/trees` de GitHub con soporte opcional de `GITHUB_TOKEN` y manejo de errores, evitando bloqueos por rate-limit que dejaban el Market vacío.
- **🔄 Actualizar Sistema**: Feedback directo en la interfaz (además de `zenity` con escape seguro) y comparación numérica de versiones con soporte de `GITHUB_TOKEN` en [`utils.py`](utils.py).

---

## [v3.6.1] - 2026-12-09 (Hotfix: Dependencias de TV y Auto-instalación)

### 📦 Dependencias e Instalación
- **📺 Soporte TV Completo (`requirements.txt`)**: Agregado `pychromecast` junto a `androidtvremote2` para evitar errores de importación al controlar televisores en instalaciones limpias.
- **🔄 Lanzador Inteligente (`lanzar_fina_simple.sh`)**: Validación por hash de `requirements.txt` y verificación de módulos críticos (`androidtvremote2`, `pychromecast`) para instalar automáticamente dependencias nuevas al actualizar.
- **🔌 Instalador de Plugins (`scripts/install_plugin.py`)**: Instalación automática del `requirements.txt` propio de cada plugin al descargarlo desde el Market.

---

## [v3.5.9-1] - 2026-03-12 (Edición de Fluidez y Regionalismo)

### 🌍 Regionalismo Global (I18N)
- **🚀 Expansión Masiva**: Implementación de más de 200 frases regionales para más de 20 locales, incluyendo España, México, Argentina, Uruguay, Paraguay, Chile, Perú, Colombia, Venezuela, Centroamérica, Caribe, Brasil, Portugal, Francia, Quebec, Bélgica, Alemania, Suiza, Austria, Japón y China (Mandarín y Cantonés).
- **🗣️ Detección Automática**: El sistema ahora detecta el locale y el idioma del sistema operativo para saludar y despedirse de forma natural.

### 💤 Sleep Mode Inteligente
- **🛡️ Acceso Simplificado**: El comando "dormir" ya no requiere autenticación biométrica (voz o huella), permitiendo un descanso inmediato.
- **👁️ Despertar por Intenciones**: Separada la lógica de sueño de la de salida del sistema. Fina ahora despierta reconociendo intenciones de activación en lugar de simples palabras clave.

### 🌡️ Aire Acondicionado (IoT)
- **🚀 Refresco Asíncrono (No-blocking)**: Implementado sistema de ejecución en segundo plano (`spawn`) que elimina completamente el congelamiento de las animaciones y el habla de Fina durante la consulta al equipo.
- **📊 Datos de Energía Reales**: Corregido el puente de datos para visualizar kWh totales y mensuales correctamente en el Dashboard y Panel de Control.
- **📡 Parseo Robusto**: Nueva lógica basada en Regex para extraer datos JSON, haciendo la interfaz inmune a advertencias de red o ruidos en la terminal.
- **⚙️ Optimización de Arranque**: Reordenada la secuencia de inicio para garantizar que los ajustes (IP) se carguen antes del primer refresco de hardware.

### 🕒 Sincronización y Tiempos
- **🔄 Intervalos Inteligentes**: 
    - Aire Acondicionado: Refresco cada **5 minutos** (balance óptimo de datos y red).
    - Clima/Weather: Sincronización cada **15 minutos** alineada con el reloj del sistema (minutos :00, :15, :30, :45).

### 🧼 Estabilidad de Core
- **📦 Limpieza de Importaciones**: Reorganización de `main.py` para mejorar la velocidad de carga y eliminar errores visuales de análisis en el editor.
- **🛡️ Protección de Datos**: Implementada capa de seguridad en la UI para evitar que el polling del backend borre valores de energía obtenidos por los plugins.



## [v3.5.8-23] - 2026-03-11 (Hotfix: UI Rendering & AC Sync)

### 🖥️ UI / UX
- **🚀 Optimización de Arranque**: Eliminada la pantalla en blanco inicial mediante carga asíncrona de recursos pesados. La interfaz ahora es instantánea.
- **🎨 Visualización Fluida**: El reloj y el fondo se dibujan antes que cualquier conexión al backend.

### 🩹 Arreglado
- **🌡️ Sincronización de Aire AC**: Corregido bug que impedía mostrar Watts y Consumo Mensual en tiempo real.
- **🧹 Limpieza de Sintaxis**: Removidos fragmentos de código corruptos en `App.vue` que causaban fallas críticas de ejecución.



## [v3.5.8-22] - 2026-03-09 (Edición "M8 Visionary" & Air-Pulse)

### Añadido
- **🔔 Despertar Automático de M8**: Implementación de gesto 'swipe' sutil vía ADB (100px) para forzar el despertado del video del timbre Tuya.
- **🛡️ Auto-Heal de Infraestructura**: El monitor ahora verifica no solo el proceso Weston, sino la conexión ADB real. Si el Android de fondo se cuelga (fantasma), lo reinicia automáticamente.
- **⚡ Proactividad Total**: Weston y Waydroid ahora inician al detectar el plugin, reduciendo el tiempo de espera al sonar el timbre.
- **📟 Feedback Visual**: Al iniciar el sistema o detectar el timbre, la ventana salta al frente 3 segundos para confirmar el estado del stream.

### Arreglado
- **🩹 Conflicto de Rutas**: Limpieza de plugins duplicados entre la raíz y la carpeta de usuario.
- **🔧 Foco de Ventana**: Corregido el pgrep de Weston para detectar variantes `--config=` y `--config`.
- **🌡️ Sincronía de Clima**: Mejora en la persistencia de datos energéticos del aire acondicionado.

## [v3.5.8-21] - 2026-03-09 (Bugfixes de Aire y Streamer)
- Correcciones menores en la detección de IP dinámica de Waydroid.
- Estabilización del proceso de colgado del timbre.

## [v3.5.8-15] - 2026-03-09 (Energía Persistente: Surrey Edit)

### Añadido
- **📊 Monitoreo de Energía Histórico**: Implementación de persistencia para el consumo eléctrico del aire acondicionado. Ahora Fina guarda el total acumulado en `energy_ac.json`.
- **🌙 Consumo Mensual Automático**: Nuevo cálculo de KWh por mes con reseteo automático el día 1 de cada mes.
- **🎙️ Intento de Voz `aire_energia`**: Ya puedes preguntarle a Fina: *"¿Fina, cuánto lleva gastado de electricidad el aire?"* y te responderá el total del mes actual.
- **🖥️ UI Detallada**: Agregado el campo "MES" en el módulo de Clima para visualizar el gasto eléctrico mensual en tiempo real.
- **📦 Dependencias de Sistema**: Registradas oficialmente `msmart-ng` y `androidtvremote2` en el `requirements.txt` base para garantizar que todas las funciones de IoT nazcan funcionales.

### Arreglado
- **🩹 Precisión Decimal**: Corregido error de redondeo en `clima.py` (ahora usa 2 decimales reales para KWh).
- **🔧 Diagnóstico de TV**: Refactorizado `test_metadata.py` con auto-detección de certificados y entorno virtual de Fina.
- **🛠️ Estabilidad de Scripts**: El sidecar de Brain ahora reconoce correctamente la versión v3.5.8-15.

## [v3.5.8-14] - 2026-03-06 (Limpieza de Core: Arquitectura de Plugins)

### Arreglado
- **Desacoplamiento de IoT**: Se ha eliminado `iot/clima.py` del núcleo del sistema. Ahora el control del aire acondicionado es gestionado al 100% por el sistema de plugins, siguiendo la arquitectura modular.
- **Limpieza de `main.py`**: Eliminadas las rutas hardcodeadas hacia controladores de hardware específicos, delegando la responsabilidad plenamente a los plugins del Market.

## [v3.5.8-13] - 2026-03-06 (Verificación Funcional y Saludo)

### Añadido
- **Verificación Funcional en Arranque**: El sistema ahora verifica que el clima y el aire acondicionado respondan antes de saludar, eliminando la espera por tiempo fijo.
- **Nuevo Saludo**: El saludo inicial ahora solicita amablemente el nombre del usuario para comenzar la interacción.

## [v3.5.8-12] - 2026-03-06 (Hotfix: TV Scripts y Monitor M8)
Correcciones críticas para la ejecución de scripts en plugins y la infraestructura Android del timbre.

### Arreglado
* **Monitor M8**: Se corrigió la ruta de búsqueda del script `start_hidden_system.sh` para que funcione correctamente desde la carpeta de plugins del usuario.
* **Plugins de TV/Deco**: Se arregló la verificación de scripts para el modelo Deco (sei800tc1), permitiendo que detecte los scripts con prefijo `deco_`.
* **Estabilidad**: Se unificaron las salidas de error (stderr) con la salida estándar (stdout) en el `PluginManager` para evitar bloqueos por tuberías llenas.

## [v3.5.8-8] - 2026-03-06 (Limpieza de Plugins y Sintaxis)
Esta versión corrige la detección de plugins de red, mejora la estabilidad de la mensajería y limpia errores de sintaxis en la interfaz principal.

### Arreglado
* **Detección de Plugins**: Los plugins ahora se detectan de forma recursiva (hasta 3 niveles de profundidad), lo que permite organizar carpetas por categorías.
* **Sintaxis de Interfaz**: Se consolidaron las llamadas de traducción multilínea en `App.vue` para evitar errores de compilación.
* **Control de TV**: Se mejoró la resolución de rutas de scripts en el plugin de TV para mayor compatibilidad con diferentes marcas (TCL, Deco Telecentro).
* **Timbre M8**: El monitor de timbre ahora inicia correctamente los servicios de Weston y Waydroid al detectar actividad.

### Añadido
* **Botón de Mensajería**: Acceso directo al Centro de Mensajería Unificado incluso sin celular vinculado.
* **Estilos**: Temperatura del Aire Acondicionado ahora se muestra en negrita (`font-black`) para mejor legibilidad.
* **Herramientas**: Script local de mantenimiento de sintaxis para desarrolladores.

## [v3.5.5] - 2026-03-03 (Edición de Internacionalización Completa)
Esta versión concluye la reestructuración completa de los archivos de localización, permitiendo que la interfaz cambie dinámicamente de idioma (Inglés/Español) sin valores estáticos en código.

### Añadido
* **Soporte Completo i18n**: Internacionalización nativa de todas las vistas, ajustes de TV, biometría, y el panel de Market de Plugins y nodos de red.
* **Actualización del paquete**: Bump de la versión base y dependencias pre-empaquetadas para compilación sólida en Debian/Ubuntu.

### Arreglado
* **Parches Quirúrgicos de Sintaxis HTML**: Resolución exhaustiva de etiquetas sin cierre, literales no terminados y atributos de clases duplicadas en Vue.
* **Componentes de UI de Seguridad**: Se reescribieron los widgets de escaneo de red que provocaban errores de parseo por cadenas incompletas.

## [v3.5.4-18] - 2026-02-22 (Edición "Tanque" Inteligente)
Esta versión perfecciona la portabilidad y la experiencia de primer usuario ("Out-of-the-box"), asegurando que Fina configure su propio cerebro sin intervención manual y facilitando la gestión de voces locales.

### Añadido
* **Unificación de Configuración (UI Priority)**: Fina ahora prioriza los ajustes realizados desde la Interfaz Visual (`Ajustes > Servicios & APIs`) sobre el archivo `config.py`. Los novatos pueden configurar Emails, APIs y Modelos sin tocar una línea de código.
* **Sección "Modelos & Heurísticas"**: Nuevo bloque en la UI para configurar rutas de modelos de voz (Piper) y reconocimiento (Vosk) de forma visual.
* **Multivocidad Dinámica**: El sistema ahora escanea automáticamente todos los archivos `.onnx` en la ruta configurada. Permite tener múltiples voces en una misma carpeta y rotar entre ellas con el comando de voz: *"Fina, cambiá la voz"*.
* **Estructura de Carpetas Automática**: Fina ahora autogenera todas sus carpetas esenciales (`voice_models`, `voice_profiles`, `temp_audio`, `plugins`, `Logs`) en `~/.config/Fina/` al primer arranque.
* **Auto-Bootstrap de IA (Full)**: Inclusión de `resemblyzer` en el instalador silencioso. Ahora la biometría de voz funciona en PCs nuevas sin necesidad de ejecutar comandos de terminal.

### Arreglado
* **📂 Estandarización Universal de Rutas**: Se realizó una revisión exhaustiva [EXHAUSTIVA] de todos los scripts (`tv_on`, `clima`, `scanners`, `plugins`) para asegurar que TODOS busquen y guarden ajustes en `~/.config/Fina/`.
* **🔧 Corección Crítica de Rutas (API)**: Se reparó un error que impedía a la API de Fina detectar correctamente la configuración del usuario dentro de AppImages.
* **Diagnóstico de Rutas Robusto**: Mejora en la detección y logueo de archivos de configuración (`channels.json`, `contacts.json`) para facilitar migraciones entre máquinas.
* **Sincronización de Entornos Virtuales**: Se unificó la ubicación del `venv` entre el Cerebro (Sidecar) y la UI en una ruta persistente única (`~/.config/Fina/venv`).
* **Optimización de Interfaz (UX)**: El botón del **Market de Plugins** ha sido movido a la sección de **Ajustes -> Nódulos**, su lugar lógico definitivo para la gestión de dispositivos.
* **Detección de Piper**: Mejora en la búsqueda de binarios de voz para mayor robustez en AppImages "Slim".
* **Persistencia de Canales**: Los scripts de escaneo (`scan_ultra_fast.py`) ahora guardan los resultados prioritariamente en la carpeta de configuración del usuario.

## [v3.5.4-14] - 2026-02-21 (Edición Visual y Estabilidad Crítica)
Esta actualización resuelve fricciones de portabilidad, automatiza servicios e introduce documentación de alta calidad.

### Añadido
* **Manual Visual de Usuario (10 Páginas)**: Guía práctica basada en 27 capturas reales de la interfaz. Ubicación: `docs/Manual_Usuario_Visual_Fina_v3.5.4.pdf` (Incluido en instaladores).
* **Manual Enciclopédico (20 Páginas)**: Tratado técnico avanzado del ecosistema Fina. Ubicación: `docs/Manual_Usuario_Fina_Ergen_v3.5.4.pdf`.
* **Auditoría de Servicios (Persistence Logs)**: Registro automático en `~/.config/Fina/fina_services.log` para servicios de fondo.

### Arreglado
* **Conflicto PYTHONHOME en AppImage**: Purga de variables de entorno en Rust para evitar el error "encodings" en entornos portables.
* **Auto-Arranque de Backend**: Los servicios de Python inician automáticamente junto con la aplicación.
* **Escaneo de Red Nativo**: Migración a comando Tauri de Rust para mayor velocidad y fiabilidad en el arranque.

## [v3.5.4-12] - 2026-02-21 (Edición Universal)
Esta versión marca un hito en el ciclo de vida de Fina Ergen, convirtiéndola en una aplicación 100% autodependiente e independiente de la ubicación donde se empaquete e instale.

### Añadido
* **Universalidad Total**: Fina ya no depende de rutas de código estáticas (como `/home/usuario/Descargas/Fina`). Ahora todas las rutas internas de ejecución (Python path, Root, Carpetas Temporales) se detectan de forma dinámica y se le comunican a la Interfaz Visual (UI) en el tiempo de arranque.
* **Persistencia Segura (User Data Separation)**: Los datos personales del usuario, el archivo maestro de configuración (`config.py`), los recordatorios, la biometría (firmas de voz) y los tokens OAuth de Tuya **han sido mudados a la carpeta `~/.config/Fina/`**. Esto permite que el usuario borre el programa o lo actualice usando un AppImage, y sus datos sigan estando perfectamente seguros e identificables.
* **Gestor de Plugins Avanzado (Dual Engine)**: Ahora Fina busca plugins en dos flujos en simuletáneo: su carpeta interna `/plugins` para dependencias del sistema, y la carpeta del usuario `~/.config/Fina/plugins`. Esto permite a los usuarios "tunear" o instalar nuevas extensiones (como las descargadas del Market), las cuales sobreviven a una actualización del binario principal.
* **Inteligencia en VENV (Entornos Virtuales)**: Un nuevo sistema de detección de entorno en el script de arranque (`lanzar_fina_simple.sh`). Busca tu motor de Python en modo descendiente, y si no tienes uno provisto, compila un entorno virtual salvaguardado de manera hermética.
* **Optimización Extrema de Recursos (IoT)**: Para los Plugins agresivos (como el Waydroid de Android usado para el Timbre Tuya), se instrumentó una regla de hierro. Si el usuario no tiene ninguna IP de timbre cargada en sus Configs, Fina no lanzará la máquina virtual Android de fondo. Esto salvaguardó el 25% de la carga base de RAM en computadoras ligeras!
* **Fast-Clima**: Reparaciones de sincronía de API. Ahora apenas Fina carga, se ejecuta su primer ciclo metereológico de OpenWeather y actualiza el Widget frontal, en lugar de que te salte "N/A" (A falta de un timeout del componente).

## [v3.5.4-11] a [v3.5.4-8] - 2026-02-21 (Refactor UI-Backend)
### Cambios
* Se comenzó el proceso paulatino de desconexión entre Tauri IPC Hard-shells (Comandos en Bash puros en la UI) y Arquitecturas de Larga Duración de API Rest.
* Integración del Backend Fina_API (`fina_api.py`) sirviendo JSON y estado unificado a todo el motor Tauri Frontend en simultáneo.

## [v3.5.4-7] a [v3.5.4-5] - 2026-02-21 (Mejoras Domóticas Base)
### Cambios
* Las arquitecturas de Plugins del Timbre y el Clima pasaron sus pruebas iniciales y se incorporaron al sistema dinámicamente como hilos estables desacoplados, previniendo cuelgues de las hebras maestras ante fallos en la conexión WiFi de tu red.

---
_Creado con amor. ¡Gracias por usar e instalar Fina!_
