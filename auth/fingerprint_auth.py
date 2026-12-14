"""
Módulo de autenticación por huella dactilar para Fina
Utiliza PAM (Pluggable Authentication Modules) para autenticación biométrica
"""

import subprocess
import logging
import getpass
import time
import json
import os
from pathlib import Path

logger = logging.getLogger("FinaAuth")

def check_fingerprint_auth(max_attempts=3, voice_model=None, speak_func=None):
    """
    Intenta autenticar al usuario mediante huella dactilar.
    
    Args:
        max_attempts (int): Número máximo de intentos permitidos
        voice_model: Modelo de voz para TTS
        speak_func: Función de síntesis de voz
        
    Returns:
        bool: True si la autenticación fue exitosa, False en caso contrario
    """
    logger.info("Iniciando autenticación por huella dactilar...")
    
    retry_prefix = ""
    for attempt in range(1, max_attempts + 1):
        try:
            logger.info(f"Intento {attempt} de {max_attempts}")
            message = f"{retry_prefix}Intento {attempt} de {max_attempts}. Coloca tu dedo en el lector de huellas."
            retry_prefix = "" # Reset prefix
            print(f"\n🔐 {message}")
            if speak_func:
                speak_func(message, voice_model)
            
            # 1. Obtener la lista de dedos registrados para el usuario
            import getpass
            import re
            username = getpass.getuser()
            list_res = subprocess.run(["fprintd-list", username], capture_output=True, text=True)
            fingers = []
            for line in list_res.stdout.splitlines():
                match = re.search(r" - #\d+: ([\w-]+)", line)
                if match:
                    fingers.append(match.group(1))
            
            if not fingers:
                logger.error("No hay huellas registradas en el sistema.")
                if speak_func:
                    speak_func("No hay huellas registradas en el sistema.", voice_model)
                return False

            # 2. Intentar verificar contra CADA dedo registrado (más rápido que modo automático)
            logger.info(f"Dedos registrados: {fingers}")
            auth_success = False
            matched_finger = None
            
            for finger in fingers:
                logger.info(f"Probando verificación contra: {finger}")
                try:
                    # Timeout corto por dedo (8s) para mantener velocidad
                    result = subprocess.run(
                        ['fprintd-verify', username, '-f', finger],
                        capture_output=True,
                        text=True,
                        timeout=8
                    )
                    
                    if result.returncode == 0:
                        auth_success = True
                        matched_finger = finger
                        break
                except subprocess.TimeoutExpired:
                    logger.warning(f"Timeout verificando {finger}, probando siguiente...")
                    continue
            
            if auth_success:
                logger.info(f"✓ Autenticación biométrica exitosa (Dedo: {matched_finger})")
                print(f"✓ Autenticación exitosa! ({matched_finger})")
                return True
            else:
                logger.warning(f"✗ Intento {attempt} fallido (ningún dedo coincidió)")
                remaining = max_attempts - attempt
                fail_msg = f"Huella no reconocida. Intentos restantes: {remaining}"
                print(f"✗ {fail_msg}")
                if speak_func and remaining > 0:
                    speak_func(f"Huella no reconocida. Te quedan {remaining} intentos.", voice_model)
                
        except subprocess.TimeoutExpired:
            logger.warning(f"Timeout en intento {attempt}")
            remaining = max_attempts - attempt
            if attempt < max_attempts:
                retry_prefix = "Tiempo agotado. Intenta nuevamente. "
            else:
                msg = "Tiempo agotado. Intenta nuevamente."
                print(f"⏱ {msg}")
                if speak_func:
                    speak_func(msg, voice_model)
        except FileNotFoundError:
            logger.error("fprintd no está instalado en el sistema")
            print("⚠ Sistema de huellas dactilares no disponible.")
            if speak_func:
                speak_func("Sistema de huellas dactilares no disponible.", voice_model)
            return False
        except Exception as e:
            logger.error(f"Error durante autenticación: {e}")
            print(f"⚠ Error: {e}")
    
    logger.warning("Todos los intentos de huella dactilar fallaron")
    print(f"\n✗ Autenticación por huella dactilar fallida después de {max_attempts} intentos.")
    if speak_func:
        speak_func("Autenticación por huella dactilar fallida.", voice_model)
    return False


def password_fallback(voice_model=None, speak_func=None):
    """
    Sistema de respaldo de autenticación por contraseña.
    Se activa cuando la autenticación por huella dactilar falla.
    
    Args:
        voice_model: Modelo de voz para TTS
        speak_func: Función de síntesis de voz
    
    Returns:
        bool: True si la contraseña es correcta, False en caso contrario
    """
    logger.info("Activando sistema de respaldo por contraseña...")
    print("\n🔑 Activando sistema de respaldo por contraseña...")
    if speak_func:
        speak_func("Activando sistema de respaldo por contraseña.", voice_model)
    
    max_password_attempts = 3
    api_url_get = "http://127.0.0.1:18000/api/auth/password"
    
    # Asegurarnos de que importamos requests
    import requests
    from utils import update_ui_state
    
    for attempt in range(1, max_password_attempts + 1):
        try:
            logger.info(f"Intento de contraseña {attempt} de {max_password_attempts}")
            print(f"\nIntento {attempt}/{max_password_attempts}")
            
            msg = f"Intento {attempt} de {max_password_attempts}. Ingresa tu contraseña."
            if speak_func:
                speak_func(msg, voice_model)
            
            # Notificar a la UI que muestre el campo de contraseña
            update_ui_state("authenticating", msg, extra_payload={"show_password_field": True})
            
            # Polling del API esperando que la UI mande la contraseña
            password = None
            timeout_seconds = 45 # Un poco más de los 30 para dar margen
            start_time = time.time()
            
            print("⏳ Esperando contraseña desde la interfaz...", flush=True)
            
            while time.time() - start_time < timeout_seconds:
                try:
                    resp = requests.get(api_url_get, timeout=1)
                    if resp.status_code == 200:
                        data = resp.json()
                        password = data.get("password")
                        if password:
                            break
                except Exception as e:
                    logger.debug(f"Error polling API: {e}")
                
                time.sleep(1) # Esperar 1 segundo entre polls
            
            if not password:
                logger.warning(f"Tiempo agotado esperando contraseña (intento {attempt})")
                print("⏱ Tiempo agotado esperando entrada del usuario.")
                if speak_func:
                    speak_func("Tiempo agotado.", voice_model)
                continue # Probar siguiente intento si no se agotaron

            # Verificar contraseña usando sudo (PAM)
            # -S lee de stdin, -k invalida el cache de sudo
            result = subprocess.run(
                ['sudo', '-S', '-k', 'true'],
                input=password,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                logger.info("✓ Autenticación por contraseña exitosa")
                print("✓ Contraseña correcta!")
                # Limpiar UI
                update_ui_state("speaking", "Contraseña correcta", extra_payload={"show_password_field": False, "auth_error": False})
                return True
            else:
                logger.warning(f"✗ Contraseña incorrecta (intento {attempt})")
                remaining = max_password_attempts - attempt
                print(f"✗ Contraseña incorrecta. Intentos restantes: {remaining}")
                if speak_func and remaining > 0:
                    speak_func(f"Contraseña incorrecta. Te quedan {remaining} intentos.", voice_model)
                # Notificar error a la UI
                update_ui_state("authenticating", "Contraseña incorrecta", extra_payload={"auth_error": True, "show_password_field": True})
                time.sleep(2) # Pausa para que el usuario vea el error
                
        except Exception as e:
            logger.error(f"Error durante verificación de contraseña: {e}")
            print(f"⚠ Error: {e}")
    
    logger.error("Autenticación por contraseña fallida")
    print("\n✗ Autenticación fallida. Acceso denegado.")
    if speak_func:
        speak_func("Autenticación fallida. Acceso denegado.", voice_model)
    update_ui_state("idle", "Acceso denegado", extra_payload={"show_password_field": False, "auth_error": False})
    return False


def _t(key: str, fallback: str) -> str:
    """Texto localizado vía utils.i18n (import diferido para evitar ciclos)."""
    try:
        from utils import i18n as _i18n
        return _i18n(key, fallback)
    except Exception:
        return fallback


def _settings_path() -> str:
    _xdg = os.environ.get("XDG_CONFIG_HOME")
    _base = str(Path(_xdg) / "Fina") if _xdg else str(Path.home() / ".config" / "Fina")
    return os.path.join(_base, "settings.json")


def _recent_auth_ok(max_age_seconds: float = 3600.0) -> bool:
    """True si hubo login exitoso hace menos de 1 h (gracia de sesión)."""
    try:
        with open(_settings_path(), "r", encoding="utf-8") as f:
            _ts = float(json.load(f).get("apis", {}).get("LAST_AUTH_TS", 0) or 0)
        return _ts > 0 and (time.time() - _ts) < max_age_seconds
    except Exception:
        return False


def _mark_auth_ts() -> None:
    try:
        _path = _settings_path()
        with open(_path, "r", encoding="utf-8") as f:
            _data = json.load(f)
        _data.setdefault("apis", {})["LAST_AUTH_TS"] = time.time()
        with open(_path, "w", encoding="utf-8") as f:
            json.dump(_data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def authenticate_user(voice_model=None, speak_func=None, force: bool = False):
    """
    Función principal de autenticación.
    Intenta primero con huella dactilar, luego con contraseña como respaldo.
    
    Args:
        voice_model: Modelo de voz para TTS
        speak_func: Función de síntesis de voz
    
    Returns:
        bool: True si cualquier método de autenticación fue exitoso
    """
    if not force and _recent_auth_ok():
        logger.info("✓ Sesión reciente válida (gracia de 1 h): se omite la biometría.")
        return True
    logger.info("=== Iniciando proceso de autenticación ===")
    print("\n" + "="*50)
    print("🔐 SISTEMA DE AUTENTICACIÓN FINA")
    print("="*50)
    if speak_func:
        speak_func("Esperando autenticación.", voice_model)
    
    # 1. Reconocimiento facial: avisar por voz y dar tiempo a mirar la cámara
    #    (3,5 s no alcanzaba si el usuario todavía no estaba frente a ella).
    if speak_func:
        try:
            speak_func(_t("msg_face_looking", "Mirando a la cámara…"), voice_model)
        except Exception:
            pass
    try:
        from .face_auth import check_face_auth
        face_ok, face_user = check_face_auth(timeout_seconds=8.0, voice_model=voice_model, speak_func=speak_func)
        if face_ok:
            logger.info(f"✓ Autenticación facial exitosa ({face_user})")
            _mark_auth_ts()
            return True
    except Exception as e:
        logger.debug(f"Reconocimiento facial omitido: {e}")

    # 1b. Voz manos libres: decir el nombre y verificar contra el perfil enrolado
    try:
        from .voice_auth import VoiceAuthenticator
        _va = VoiceAuthenticator()
        _va._refresh_profiles_cache()
        if _va._profiles_cache:
            if speak_func:
                speak_func(_t("msg_voice_auth_prompt", "Decí tu nombre para verificar tu voz."), voice_model)
            _audio, _fs = _va.record_audio(duration=3)
            if _audio is not None and len(_audio) > 0:
                _user_v, _score_v = _va.identify_user(_audio, fs=_fs)
                if _user_v:
                    logger.info(f"✓ Autenticación por voz exitosa ({_user_v}, score={_score_v:.2f})")
                    _mark_auth_ts()
                    return True
                logger.info(f"Voz no reconocida (mejor score={_score_v:.2f}); siguiendo a huella.")
    except Exception as e:
        logger.debug(f"Verificación por voz omitida: {e}")

    # 2. Intentar autenticación por huella dactilar
    if check_fingerprint_auth(max_attempts=3, voice_model=voice_model, speak_func=speak_func):
        _mark_auth_ts()
        return True
    
    # Si falla, intentar con contraseña
    print("\n⚠ Cambiando a autenticación por contraseña...")
    if speak_func:
        speak_func("Cambiando a autenticación por contraseña.", voice_model)
    _pw_ok: bool = password_fallback(voice_model=voice_model, speak_func=speak_func)
    if _pw_ok:
        _mark_auth_ts()
    return _pw_ok

