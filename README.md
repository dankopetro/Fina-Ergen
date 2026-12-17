<h1 align="center">
  <img src="static/assets/avatar.png" width="120" alt="Fina AI">
  <br>Fina Ergen v3.6.43
</h1>

<p align="center">
  <strong>El Asistente de Voz Modular y Domótico para Linux</strong>
</p>

<p align="center">
  <a href="#caracteristicas">Características</a> •
  <a href="#arquitectura">Arquitectura Modular</a> •
  <a href="https://github.com/dankopetro/Fina-Ergen/wiki">📚 CÓDICE MAESTRO (Wiki)</a> •
  <a href="#instalacion">Instalación Rápida</a>
</p>

<p align="center">
  <img src="manual_images/ui_check.png" width="800" alt="Fina Ergen Interface">
</p>

---

**Fina Ergen** no es solo un script; es un cerebro avanzado que corre localmente en tu sistema Linux con una hermosa interfaz nativa de escritorio (Tauri/Vue). Diseñada para procesar lenguaje natural en español con extrema rapidez offline, Fina es capaz de todo: desde hablarte con voces hiperrealistas y autenticarte por biometría dual, hasta controlar toda la domótica de tu casa (Cámaras, Android TV, Aire Acondicionado) mediante su increíble arquitectura de plugins.

## 🆕 Novedades v3.6.43 (La IA vuelve de verdad: Groq en lugar de GitHub Models)

- **GitHub Models fue retirado el 30/07/2026:** su endpoint ya no existe (`models.inference.ai.azure.com` no resuelve en DNS y `models.github.ai` solo devuelve `OK` en texto plano). La IA de Fina ahora usa **Groq** (API compatible OpenAI, plan gratuito) con la clave `GROQ_API_KEY` de Ajustes y modelo `GROQ_MODEL` (por defecto `openai/gpt-oss-120b`). Verificado: respuestas JSON en ~0.5 s en español.
- **User-Agent propio** en la petición (`FinaErgen/3.6.43`) porque Cloudflare de Groq bloquea clientes sin UA (error 1010). Si no hay clave, Fina avisa con `msg_ai_key_missing` ×7 y el correo se sigue leyendo con el fallback de v3.6.41.

## 🆕 Novedades v3.6.42 (La IA vuelve: endpoint nuevo de GitHub Models)

- **Endpoint de IA actualizado:** GitHub retiró `models.inference.ai.azure.com` (ya no resuelve en DNS) y Fina daba «error conectando con la IA». Ahora usa **`https://models.github.ai/inference/chat/completions`** con el mismo `GITHUB_TOKEN` y modelo (`Codestral-2501`), verificado 200 OK. Sin cambiar de proveedor ni de clave.

## 🆕 Novedades v3.6.41 (El correo se lee aunque la IA no esté disponible)

- **Fallback de lectura de correo sin IA:** si la IA no responde (sin internet / endpoint de Azure caído) o falta el token, Fina ya no dice *"error conectando con la IA"*: te lee el correo tal cual — remitente, asunto y fecha (`msg_email_ai_fallback` en los 7 idiomas). Verificado con el error real del 2026-12-17 13:08 (DNS de `models.inference.ai.azure.com` no resolvió).

## 🆕 Novedades v3.6.40 (Fina escucha limpio con el ventilador prendido: RNNoise interno)

- **Supresión de ruido adentro de Fina:** `listen()` ahora procesa lo que escucha con **RNNoise** (16k→48k→RNNoise→16k→Vosk) antes de reconocer — ventilador en −28,7 dBFS medidos en esta PC vs −20,9 crudo, con la voz intacta. No toca el sistema de audio: tu guitarra por el nodo crudo en qpwgraph queda intacta, y si la librería falta o se apaga el toggle `RNNOISE_DENOISE`, Fina escucha crudo como siempre. La librería viaja empaquetada en el `.deb` (`binaries/librnnoise/`).

## 🆕 Novedades v3.6.39 (Un «no» suelto ya no duerme a Fina)

- **Arreglo del «no me escucha»:** un fragmento «no» (Vosk suele cortarlos del final de una frase) clasificaba como intent *dormir* (0,75) y Fina se dormía sola en plena conversación. Ahora «sí/no/dale/ok» de una o dos palabras son afirmación/negación determinísticas y se ignoran en silencio — sigue escuchando.

## 🆕 Novedades v3.6.38 («Fina, ¿qué hora es?» ejecuta directo, estilo Alexa)

- **Wake + comando en el mismo enunciado:** si decís el nombre y el pedido juntos («Fina, ¿qué hora es?», «Fina, contame un chiste»), Fina despierta **y lo ejecuta en el acto**, sin el «Esperando comando…» intermedio. Si está despierta (en conversación) seguís hablando directo sin el nombre, como siempre. Aplica también saliendo del descanso («descansá» → «Fina, …»).

## 🆕 Novedades v3.6.37 («Gracias» responde al instante: «De nada, capo»)

- **Vía rápida para lo simple:** decir «Gracias» ahora responde directo con su modismo regional («De nada, capo» y equivalentes) — sin el preámbulo de «estoy pensando» ni búsquedas. Causa raíz: no existía intent de agradecimiento y «gracias» caía por embeddings a *subir volumen*. Los intents instantáneos (hora/fecha, chiste, saludo, batería, uptime) también saltean el modismo de pensamiento; lo que busca o procesa (web, IA, correo) sigue avisando como siempre.

## 🆕 Novedades v3.6.36 (Tus tareas de Planify también aparecen en Mi Día, vía CalDAV local)

- **Proveedor de tareas genérico:** la agenda ahora lee también las **tareas de Evolution Data Server** (VTODO con `DUE`/`VALARM`, completadas filtradas) — cualquier app que sincronice por CalDAV/EDS (Planify, GNOME Tasks, Thunderbird…) aparece en Mi Día y Fina avisa a la hora programada o según el recordatorio de la propia tarea. En esta PC quedó montado **Radicale local** (`localhost:5232`) como servidor CalDAV de las colecciones *calendario* y *tareas* para cerrar ese circuito sin nube.

## 🆕 Novedades v3.6.35 (Mi Día con tu calendario real + textos de la UI por fin cableados)

- **Agenda conectada con el calendario de tu distro:** la vista «Mi Día» ahora muestra los eventos reales del día (en esta PC: tu Google y el feed de series vía Evolution Data Server; en cualquier otra distro, por proveedores autodetectados — EDS, archivos ICS de Orage/KOrganizer, URLs ICS configurables — con degradación elegante). Fina **avisa por voz** los eventos a su hora (anticipación configurable) y tus recordatorios por voz ahora **disparan de verdad**: suenan y se borran solos de la lista.
- **Textos de la pantalla cableados:** los títulos, placeholders y etiquetas que estaban fijos en español/inglés en la interfaz ahora usan `t()` con claves ×7, y se crearon las 5 claves de Python que faltaban en `lang.json`.

## 🆕 Novedades v3.6.34 (Barrido i18n completo: ningún flujo queda solo en español)

- **Todo lo que Fina dice o muestra existe en los 7 idiomas:** eliminados los últimos textos hardcodeados en español de los flujos de voz (contactos, llamadas, TV/deco/clima, notas, recordatorios, backup, escaneos, actualizaciones, noticias, cámara, autodetrucción…), las 8 afirmaciones diarias y los chistes (antes `pyjokes` forzado a español; ahora catálogo propio en lang.json), el clima (antes solo en/pt/es por ramas), los mensajes de arranque en pantalla y las 101 claves de proceso de la UI que no existían en `lang.json`. De paso se completaron las 168 claves que solo tenían es/en/(pt) con fr/de/ja/zh y se armonizó el sub-objeto `ui` de lang.json. **Cobertura verificada: 751 claves × 7 idiomas, 0 huecos, placeholders consistentes.**

## 🆕 Novedades v3.6.33 (El correo ya no mata a Fina ni pregunta por correos que no hay)

- **Arreglo del crash al revisar el correo (real 21:18):** si no había no-leídos o IMAP fallaba, una función devolvía `None` y al desempacar **el cerebro moría**. Ahora: error de IMAP ≠ «0 correos» (se dice que no se pudo revisar), con 0 correos **no pregunta** «¿los leo?», y la lectura nunca devuelve `None` ambiguo. De paso, guardas contra `listen()` que devuelve `None` en dos chequeos más, y los textos de este flujo pasan a i18n ×7.

## 🆕 Novedades v3.6.32 (El «No» al timbre también se escucha con Fina dormida)

- **Arreglo del «No» ignorado en descanso:** si Fina estaba descansando («descansá»), la pregunta de cierre del timbre no se podía responder por voz — el bucle de descanso solo escuchaba la palabra de activación. Ahora consume la respuesta sí/no dormida (sin despertar con saludo ni por el eco de la propia pregunta): decís «No» y abre la vista en vivo.

## 🆕 Novedades v3.6.31 (La pregunta de cierre sale al instante y el «No» por voz funciona)

- **Colgar → pregunta en ~2 s (plugin Doorbell M8 3.5.38):** el aviso de colgado sale apenas se toca el botón, antes de los chequeos posteriores — antes la pregunta tardaba 6,5 s medidos.
- **Arreglo del «No» que «no hacía nada»:** la pregunta ya no muere con textos ajenos (ni con su propio eco en el micrófono): si decís «No», Fina deja el panel abierto y lanza la vista en vivo al momento, con el timbre todavía despierto.

## 🆕 Novedades v3.6.30 (El widget de batería del timbre ya no inventa un 90%)

- **Pendiente cerrado:** hasta la primera lectura real, el widget muestra **—** en vez de un 90% cosmético de ejemplo; y `refreshDoorbellStatus` resuelve el script por la **ruta instalada** (`~/.config/Fina/plugins/...`, como `hangUp`/`testDoorbell`) con el `.local_lab` del bundle solo como respaldo — ya no depende del puente temporal en `_up_`.

## 🆕 Novedades v3.6.29 (Contador de vistas en vivo con límite aprendido + el aire ya no muestra 17° apagado)

- **Regresiva de vistas en vivo del timbre (plugin Doorbell M8 3.5.37):** el panel muestra cuántas vistas llevás hoy y cuántas quedan estimadas; el sistema **aprende el límite real de Tuya** cuando aparece el -23 y deja de intentar por hoy (con aviso hablado), en vez de quemar cupo a ciegas.
- **Arreglo del 17° fantasma:** apagado, el aire reporta 17 en el registro de setpoint y pisaba tu última temperatura (24). Ahora la UI conserva la última temperatura de encendido frente a frames de equipo apagado.

## 🆕 Novedades v3.6.28 (Si Tuya limita la vista previa, Fina avisa y no insiste)

- **Corte por límite de Tuya (-23) (plugin Doorbell M8 3.5.36):** tras varias vistas en vivo en el día, Tuya puede responder *«límite máximo de vista previa»*. Ahora Fina lo detecta, lo dice por voz, cierra el panel y **no reintenta** contra el mismo límite. Las llamadas del timbre siguen andando normal — el límite es solo de la vista previa posterior.

## 🆕 Novedades v3.6.27 (La vista en vivo espera el canal cifrado y avisa si el timbre se duerme)

- **Arreglo del spinner eterno post-llamada (plugin Doorbell M8 3.5.35):** tras colgar, Tuya renegocia el canal de video de la vista en vivo (*«Está construyendo un canal cifrado…»*). Ahora esa negociación se espera como tal (con un re-toque único si persiste), y si el timbre se duerme a mitad de camino Fina lo dice por voz y cierra el panel — nada de pantallas mudas en «en reposo» para siempre.

## 🆕 Novedades v3.6.26 (El timbre tiene 50 s para conectar y el panel dice por qué si no llega)

- **Conexión del timbre con plazo real:** si Tuya tarda en negociar («Llamando en progreso…»), Fina espera hasta 50 s antes de colgar — antes cortaba a los 25 s y el panel quedaba sin video sin explicación.
- **Panel honesto:** si la llamada no llega a conectarse, el panel muestra el motivo al instante (*«La llamada no llegó a conectarse con el timbre. Sin video en vivo.»*, 7 idiomas) en vez de una pantalla muda; y el spinner inicial ahora dice *«Conectando con el timbre…»*.
- **Taps más pacientes:** timeout de 10 s + reintento en los toques por nodo (ADB se trabó una vez con 6 s).

## 🆕 Novedades v3.6.25 (La vista del timbre no se corta sola y se puede cerrar sin decir «Fina»)

- **Gracia extendida por panel abierto:** además de los 40 s post-llamada, mientras el panel del timbre siga abierto en la UI los comandos de ver/cerrar el timbre no necesitan la palabra de activación. Mirás el video dos minutos y decís *"cerrá la cámara del timbre"* nomás.
- **Arreglo del corte intempestivo (plugin Doorbell M8 3.5.33):** el proceso que abre la vista en vivo ya no sale con BACK si Tuya tarda en conectar — era él quien cortaba la sesión que estabas mirando. Y el streamer se mantiene en flujos de 180 s (el máximo que acepta Android/Waydroid, verificado en vivo).

## 🆕 Novedades v3.6.24 (Cerrar la vista del timbre se escucha como lo digas)

- **Más variantes para cerrar:** además de *"cerrá la cámara del timbre"*, ahora también andan las formas de tú (*"cierra la cámara del timbre"*), *"cierra ventana del timbre"* y las cortas (*"cerrá timbre"*), en los 7 idiomas. Y cualquier cierre de ventana por voz ahora también sale de la vista en vivo si estaba abierta — terminás de mirar y Fina vuelve sola al home.
- **Gracia post-timbre ajustada a 40 s** (la ventana útil real tras colgar).

## 🆕 Novedades v3.6.23 (Login biométrico que anda + stream en HD nativo)

- **La cara y la voz entran a la cadena de login:** al despertar, Fina avisa *"Mirando a la cámara…"* y te da 8 s reales (antes 3,5 s de corrido, sin aviso); si la cara no confirma, pide *"Decí tu nombre"* y verifica tu perfil de voz enrolado — manos libres antes de llegar a la huella. Con un login exitoso, la sesión queda válida 1 h (las operaciones de administrador —apagar/reiniciar— siempre re-piden biometría).
- **Gracia del timbre recortada a 30 s**: es la ventana útil real tras colgar; fuera de ella rige el «Fina» de siempre.
- **Stream del timbre en HD nativo** (plugin 3.5.31): captura a 450×820 @ 1,5 Mbps y MJPEG 15 fps q14, sin el upscale borroso de antes.

## 🆕 Novedades v3.6.22 (Ver el timbre sin decir «Fina» primero)

- **Período de gracia de 60 s tras colgar:** apenas Fina pregunta si cierra la ventana del timbre, podés decirle nomás *"mostrame el timbre"* (sin la palabra de activación ni biometría) y abre la cámara en grande mientras el timbre siga despierto. Fuera de esa ventana, rige el flujo normal con «Fina» delante.
- **Bonus al responder «No»:** si rechazás el cierre —por voz o tocando **No, dejar** en el panel— el panel queda abierto y Fina abre sola la vista en vivo del timbre mientras dure la ventana despierta.

## 🆕 Novedades v3.6.21 (Cerrar la vista en vivo del timbre por voz)

- **Intent nuevo `close_doorbell_liveview`** en los 7 idiomas (*"cerrá la cámara del timbre"* y equivalentes): sale de la vista en vivo de Waydroid, cierra el panel y lo confirma por voz. La frase genérica *"salí de la cámara"* queda reservada para las futuras cámaras IP de la grilla CCTV.
- El botón **COLGAR/CERRAR** del panel, si estás en vista en vivo, también sale propiamente al home (antes solo cerraba el panel y la sesión seguía abierta en Waydroid). Requiere **plugin Doorbell M8 3.5.30**.

## 🆕 Novedades v3.6.20 («Mostrame el timbre» + auditoría de idiomas completada)

- **Vista en vivo del timbre por voz:** decís *"mostrame el timbre"* (y variantes en los 7 idiomas) dentro de los ~30 s posteriores a un toque, y Fina abre la cámara en grande en el panel navegando la app de Tuya por nodos. Si el timbre ya se durmió, Fina lo dice en tu idioma en vez de dejar un spinner mudo.
- **Auditoría i18n de lo construido esta semana:** la pregunta de cierre, sus respuestas y el anuncio de toque quedaron en los 7 idiomas (antes en español duro), las respuestas sí/no se aceptan en cualquier idioma (la normalización ya no destruye chino/japonés), y se rellenaron los huecos de `hangup_doorbell`/`close_doorbell_window`/`yes` en fr/de/ja/zh/pt. Regla nueva en AGENTS.md: todo cambio de voz/escucha existe en los 7 idiomas o no se cierra.

## 🆕 Novedades v3.6.19 (El panel frontal muestra si el aire está encendido)

- **Badge de estado en el panel frontal del aire:** fila **ESTADO: ENCENDIDO/APAGADO** verde/rojo en el widget principal (antes solo existía en la sección de detalle; en el frente la única pista era PWR, que suele leer 0).
- **Watts reales (plugin Aire Acondicionado 1.2.0):** el parser de energía ahora junta todos los frames de respuesta y busca los watts donde esta unidad Surrey los manda (frames 0x43/0x50, con rango de plausibilidad); si no hay lectura válida muestra `—` en vez de un `0 W` falso.
- **Configuración corregida:** `AC_ID` cargado (deja de descubrirse en cada consulta) y la MAC/IP guardadas como del timbre eran en realidad del aire — se limpian y el timbre queda con su IP candidata real para que el monitor aprenda su MAC verdadera. Requiere **plugin Doorbell M8 3.5.26** (síntesis serial post-conexión y poll de `enabled` a 1,2 s: las trabas de Tuya tras atender venían de ahí).

## 🆕 Novedades v3.6.18 (La pregunta se hace una sola vez, a los ~14 s)

- **Dedupe de la pregunta de cierre:** el evento `doorbell-hangup` llega por dos caminos (stdout del monitor y watcher por API) casi a la vez, y como `speak()` bloquea unos segundos, la reserva anti-duplicado se hacía tarde y Fina repetía la pregunta. Ahora la reserva se toma *antes* de hablar (con ventana de 10 s desde la última pregunta).
- **Ritmo recortado (plugin Doorbell M8 3.5.24):** escucha tras el saludo 3 s y overhead post-colgar mínimo; la pregunta por voz llega a los ~14 s del tap de atender.

## 🆕 Novedades v3.6.17 (La pregunta de cierre se escucha siempre, y la frase llega completa)

- **Watcher de eventos del timbre por API:** si el monitor no es hijo de `plugin_manager` (lanzado a mano, por ejemplo), sus eventos por stdout se pierden y Fina nunca preguntaba si cerrar la ventana. Ahora la API cuenta `doorbell-ring`/`doorbell-hangup` encolados y un watcher en el cerebro los deriva a la integración (con dedupe si llegan por ambos caminos): el anuncio y la pregunta por voz funcionan con cualquier padre del monitor. Requiere **plugin Doorbell M8 3.5.23**.
- **Sin auto-escucha durante el saludo:** el monitor asienta el micrófono de Tuya (0,9 s) y restituye la fuente de captura real *antes* de reproducir, así el bucle de escucha de Fina ya no se transcribe a sí misma ("Intente de nuevo") y el visitante escucha la frase completa desde el inicio.

## 🆕 Novedades v3.6.16 (Fina sí pregunta por voz si cierra el panel del timbre)

- **Causa raíz corregida (422):** la UI publicaba el estado del panel con un POST que FastAPI rechazaba (`status` era obligatorio y no se enviaba), así que `doorbell_panel_open` quedaba siempre en `false`: Fina nunca preguntaba por voz al terminar la llamada y el comando *"cerrá la ventana del timbre"* respondía que no estaba abierta, aunque se veía en pantalla. Ahora `status` es opcional en `StateUpdate`.
- **"No, dejar" en pantalla también vale para el timeout:** el panel ahora comunica `doorbell_close_declined` y el cierre automático a los 20 s lo respeta (igual que si ya se cerró tocando Sí/COLGAR).

## 🆕 Novedades v3.6.15 (Voz al timbre y cierre del panel con pregunta)

- **Fina le habla al visitante y se escucha:** el saludo se sintetiza con Piper directo *antes* de presionar el PTT y se reproduce bloqueante al sink virtual `FinaVoice` con el botón presionado (antes el PTT se soltaba antes de que `utils.speak` terminara de importar y sonaba por `aplay`, fuera del micrófono virtual). Requiere **plugin Doorbell M8 3.5.21**.
- **Al terminar la llamada, Fina pregunta:** *"La llamada terminó. ¿Cierro la ventana del timbre?"* — por voz y con botones **Sí/No** en el propio panel. Decir **sí** (o **"cierra ventana del timbre"**) cierra solo la ventana; **no** la deja abierta; **sin respuesta en 20 s se cierra sola**. El botón COLGAR/CERRAR sigue cerrando al instante.
- **Causa raíz del panel que no se cerraba:** faltaba la rama `doorbell-hangup` en el polling de la UI y el listener del evento en `main.py`; ahora ambos canales (polling + `brain-event`) manejan fin de llamada y cierre de ventana, y la UI publica `doorbell_panel_open` en `/api/state`.

## 🆕 Novedades v3.6.14 (Panel del timbre confiable y arranque no destructivo)

- **Panel de video al tocar el timbre:** la UI centraliza la apertura/cierre del panel del timbre (`openDoorbellPanel`/`closeDoorbellPanel`) en ambos caminos de `doorbell-ring`; arranca el streamer, fija la URL en 900 ms (reintento con `--trigger` si falla) y libera el stream al colgar. Ya no queda en "Iniciando Enlace...".
- **`start_hidden_system.sh` no destructivo:** si Waydroid ya está `RUNNING` sale sin tocar nada (el `session stop` + `pkill` mataba sesiones en pleno uso); parsea `IP address:` con tabulador y el fallback X11 ya no mata un Weston sano.
- **`kill_children` (Rust) con patrones entre corchetes:** los `pkill -f` ya no se coinciden a sí mismos.
- **Requiere plugin Doorbell M8 ≥ 3.5.20** (repo Market): atender esperando `enabled=true`, detección por pantalla de llamada, PTT por nodo `fl_single_talk`, recuperación ante ANR de Tuya y cierre del panel en todos los caminos.

## 🆕 Novedades v3.6.13 (Arranque Android confiable y stream del timbre)

- **Android arranca sin rendirse:** el monitor espera hasta **240 s** el `sys.boot_completed`, muestra progreso y hace **reconexión limpia de ADB** (`disconnect` + `connect`) antes de declarar "fantasma". Si ADB se cae estando Fina en marcha, el bucle lo **auto-repara** en vez de quedar en vigilancia pasiva.
- **IP de Waydroid correcta en el core:** el chequeo de arranque de `main.py` ya no usa `127.0.0.1`; detecta la IP real con `waydroid status`.
- **Stream del timbre arreglado:** el botón "Ver" buscaba el streamer en `plugins/doorbell/` (ruta inexistente). Ahora usa `plugins/Doorbells/Tuya/M8/streamer.py`; si falla, la UI avisa y los reintentos son limitados.
- **Script de arranque tolerante:** `start_hidden_system.sh` sondea el arranque real hasta 120 s y solo cae a X11 si de verdad no hay display.
- **Timbre registrado como dispositivo** en Ajustes (tipo Timbre) y plugin M8 **3.5.12**.

## 🆕 Novedades v3.6.12 (Timbre por nombre de nodo + stream headless)

- **Timbre atendido de punta a punta:** al tocar el timbre, Fina avisa, toca el nodo **“Atender”** de la notificación de Tuya (UI Automator), espera la conexión, hace **push-to-talk** sobre el nodo del micrófono para avisar que en instantes será atendido y cuelga tocando **“Colgar”**. Ya no depende de coordenadas fijas: quedan solo como último respaldo.
- **Detección real aunque Tuya no publique la hora:** corregido el caso `postTime=0` (usa `when`/`creationTime` y, si no hay hora, dispara por ser una notificación nueva). Los IDs inactivos se podan para que un segundo toque vuelva a avisar.
- **Stream que no se congela:** Weston corre en modo **headless** (`--backend=headless`), sin `kdocker` ni `xdotool`. El display virtual sigue produciendo frames para `screenrecord` y el panel de Fina (`:8555`) muestra el video en vivo. Se suma `svc power stayon true` y un fallback automático a X11.
- **Diagnóstico:** `monitor_ergen.py --ui-probe` lista los nodos visibles y guarda el dump en `~/.config/Fina/Logs/`.

<a id="caracteristicas"></a>
## ✨ Características Principales

- ⚡ **Súper Procesamiento de Voz:** Usa Vosk para velocidad offline relámpago y Whisper como alternativa.
- 🗣️ **Voces Naturales Infinitas (TTS):** Integración local mediante Piper (sin red) o conexión premium a ElevenLabs.
- 🔐 **Biometría Dual:** Primer sistema en Linux en cruzar huellas digitales de hardware con el reconocimiento irrefutable de la firma de tu voz (_Voice ID_ vía Resemblyzer).
- 🧠 **Cerebro Dinámico (LLM):** Soporte nativo para GPT/Mistral u otros modelos. Si la consulta supera sus acciones locales, su IA piensa la respuesta.
- 📺 **Domótica Extrema (IoT):** Fina controla tu Smart TV, decodificadores, aires acondicionados y sistemas de videovigilancia Tuya/SmartLife sin pestañear.
- 🔌 **Arquitectura 100% Modular:** Instala solo el motor base. Luego elige qué dependencias de IoT quieres integrar: tu computadora no colapsará instalando librerías que no usa.

<a id="arquitectura"></a>
## ⚙️ Arquitectura Modular (Fina Plugins)

Fina está dividida en un núcleo de IA liviano y una potente de capa externa comunitaria.

| Categoría   | Plugins Incorporados                      | Funciones Destacadas                                   |
| :---------- | :---------------------------------------- | :----------------------------------------------------- |
| **TV**      | `Android TV Remote`, `Chromecast`, `TCL`  | Mute, cambiar canales de decodificadores, HDMI y YouTube. |
| **Clima**   | `Midea`, `Surrey`                         | Ajuste por voz de los grados, modo ventilación y calor.|
| **Timbre**  | `Tuya Doorbell Sniper`                    | Atiende, habla y cuelga por nombre de nodo (UI Automator) con stream headless. |
| **Sistema** | `App Management`, `Brightnes`, `Xdotool`  | Minimizar, cerrar y suspender herramientas de escritorio linux. |
| **Terceros**| `plugins/custom/`                         | Descarga automatizaciones de la comunidad sin editar el repo. |

<a id="instalacion"></a>
## 🚀 Instalación (Universal)

A partir de la versión v3.5.4, Fina Ergen es 100% modular y autodependiente. Ya no necesitas clonar el código fuente. Dirígete a la pestaña de **Releases** en GitHub y descarga el instalador que mejor se adapte a tu distribución Linux:

### 1. Instaladores Nativos (Ubuntu / Debian / Fedora)
Son la vía más integrada. Descarga el paquete e instálalo con tu gestor habitual:
- **Para Ubuntu/Debian/Mint:** Descarga el archivo `.deb` e instálalo con `sudo dpkg -i fina-ergen_..._amd64.deb`
- **Para Fedora/RHEL:** Descarga el archivo `.rpm` e instálalo con `sudo rpm -i fina-ergen_..._x86_64.rpm`

### 2. Formato Portable (AppImage)
Si prefieres no instalar nada a nivel sistema, descarga una de nuestras versiones AppImage. Solo dale permisos de ejecución (`chmod +x archivo.AppImage`) y lánzalo.
* **fina-ergen_..._amd64.AppImage (Recomendado):** Comprimida en formato XZ (pesa solo unos ~25MB). Contiene parches para mostrar correctamente los íconos del sistema en Ubuntu 24.04 y superior.
* **fina-ergen_..._x86_64.AppImage:** Versión AppImage genérica cruda producida por el compilador para compatibilidad heredada.

---

## 🧩 Plugins y Extensiones (Market)

Fina viene "pelada" de fábrica para ser rapidísima. Todo el control de aparatos IoT, TV y automatizaciones de terceros se descarga por separado mediante un Market. Tienes dos maneras de hacerlo:

### Vía Interfaz (Recomendada)
1. Abre Fina Ergen y dirígete al botón **Market de Plugins** (actualmente visible en la sección *Agenda*).
2. Explora el repertorio, haz clic en **Instalar** al plugin que desees y Fina se encargará de descargarlo, inyectarlo en tu perfil de usuario y encenderlo automáticamente.

### Vía Manual
1. Visita nuestro Repositorio Oficial de Extensiones en la web: **[Fina Plugins Market](https://github.com/dankopetro/Fina-Plugins-Market)**
2. Descarga la carpeta de la extensión que te interese (ej: `AirConditioning/Midea-Surrey`).
3. Cópiala en la carpeta de configuraciones de tu usuario de Linux:
   `~/.config/Fina/plugins/` *(Ej: `~/.config/Fina/plugins/AirConditioning/Midea-Surrey/`)*
4. Reinicia Fina Ergen para cargarla.
## 📚 Códice Maestro (Wiki Oficial)

Toda la documentación técnica exhaustiva, guías de usuario y manuales del sistema han sido iterados y migrados al gigantesco **Códice Maestro** alojado directamente en nuestra Wiki. Es la fuente de verdad absoluta para domar al asistente:

- 📖 [**Explorar la Wiki Oficial de Fina Ergen**](https://github.com/dankopetro/Fina-Ergen/wiki)
- 🧩 [**Guía de Creación de Plugins (SDK)**](https://github.com/dankopetro/Fina-Plugins-Market): Aprende a desarrollar tus propios módulos y arquitecturas IoT leyendo los estándares oficiales directamente en el Market.

## 🔮 Roadmap v4.0 (El Futuro)

Fina no conoce techo. Hacia adelante, el vector principal de evolución se ancla en:
- **Inteligencia Predictiva Proactiva (Ambient Computing):** Integración de radares mmWave para seguimiento espacial automático. Fina sabrá en qué habitación estás sin necesidad de cámaras, moviendo la música y las confirmaciones al altavoz más cercano a ti.
- **Llama.cpp en VRAM:** LLLM corriendo nativamente (Mistral/Llama3) local para pulverizar en definitiva la dependencia a IA de emporios comerciales (OpenAI). 
- **Hardware Libre (Proyecto Fina-Acoustics):** Diseños satelitales basados en arrays far-field y Raspberry Pi con *Edge-AI* para aniquilar tus Google Nest o Echo Dots dotando privacidad física del 100%.
- **Voz VITS Emocional:** Un Motor TTS generativo y neural avanzado que cambiará su propia euforia o tono, pasando a un susurro si detecta que es de madrugada, y gritando frente a intrusos hostiles.

## 💖 Apoya el Proyecto

Si Fina Ergen te ha sido útil y quieres apoyar su continuo desarrollo, puedes invitarme un café o realizar una donación. ¡Toda ayuda es bienvenida para seguir mejorando el asistente!

| Plataforma | Link |
| :--- | :--- |
| **☕ Buy Me a Coffee** | [![Buy Me A Coffee](https://img.shields.io/badge/Buy_Me_A_Coffee-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://www.buymeacoffee.com/dankopetro) |
| **🅿️ PayPal** | [![PayPal](https://img.shields.io/badge/PayPal-00457C?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/dankopetro) |
| **₿ Bitcoin** | `bc1qa75vqz7q7kac0mdf8tzsd4gxpnljh5cukvt2ll` |

---

## 🏆 Agradecimientos
El desarrollo de Fina comenzó como un _fork_ espiritual fuertemente inspirado en el código fuente del proyecto open-source [**Jarvis Voice Assistant**](https://github.com/KhagendraN/Jarvis-Voice-Assistant) creado por [@KhagendraN](https://github.com/KhagendraN) bajo licencia MIT. A partir de esos divertidos scripts iniciales de automatización, Fina evolucionó con los años hacia esta inmensa arquitectura modular. Fina no existiría hoy con esta arquitectura de no ser por esos primeros cimientos.

---
<p align="center">
  <b>Hecho con ❤️ en Argentina. Licencia MIT.</b> <br>
  <i>"El alambre inteligente."</i>
</p>
