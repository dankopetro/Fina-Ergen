"""
Módulo de autenticación facial liviana para Fina usando OpenCV (headless).
Compara rostros capturados por webcam contra ~/.config/Fina/faces/<usuario>/.
"""

import logging
import os
import time
from pathlib import Path

logger = logging.getLogger("FinaFaceAuth")

try:
    import cv2
    import numpy as np
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False
    logger.warning("OpenCV no instalado. Autenticación facial deshabilitada.")


def _get_faces_dir() -> Path:
    xdg_config = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg_config) / "Fina" if xdg_config else Path.home() / ".config" / "Fina"
    return base / "faces"


def _prepare_face(gray_crop):
    """Normaliza tamaño (100x100), contraste (CLAHE) e histograma."""
    resized = cv2.resize(gray_crop, (100, 100), interpolation=cv2.INTER_AREA)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    norm = clahe.apply(resized)
    hist = cv2.calcHist([norm], [0], None, [64], [0, 256])
    cv2.normalize(hist, hist)
    return norm, hist


def _load_face_profiles(faces_dir: Path, max_per_user: int = 15):
    """Carga plantillas faciales desde ~/.config/Fina/faces/<usuario>/*.jpg."""
    profiles = {}
    if not faces_dir.exists():
        return profiles

    for user_dir in faces_dir.iterdir():
        if not user_dir.is_dir():
            continue
        samples = []
        img_files = sorted(
            [p for p in user_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
        )
        # Muestrear uniformemente si hay muchas fotos para mantener velocidad
        if len(img_files) > max_per_user:
            step = max(1, len(img_files) // max_per_user)
            img_files = img_files[::step][:max_per_user]

        for img_path in img_files:
            img = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
            if img is None or img.size == 0:
                continue
            samples.append(_prepare_face(img))

        if samples:
            profiles[user_dir.name] = samples

    return profiles


def _open_camera():
    """Abre la primera cámara disponible que entregue frames reales."""
    for idx in (0, 1, 2, 3):
        for backend in (cv2.CAP_V4L2, cv2.CAP_ANY):
            cap = cv2.VideoCapture(idx, backend)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                # Descartar primeros frames para estabilizar autoexposición
                ok = False
                for _ in range(5):
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        ok = True
                if ok:
                    return cap
            cap.release()
    return None


def check_face_auth(timeout_seconds=5.0, threshold=0.50, voice_model=None, speak_func=None):
    """
    Intenta autenticar al usuario mediante cámara web contra ~/.config/Fina/faces.
    Retorna (True, user_name) si coincide, o (False, None) en caso contrario.
    """
    if not HAS_CV2:
        return False, None

    faces_dir = _get_faces_dir()
    profiles = _load_face_profiles(faces_dir)
    if not profiles:
        logger.debug("No hay rostros registrados en ~/.config/Fina/faces.")
        return False, None

    cap = _open_camera()
    if cap is None:
        logger.info("No se detectó cámara disponible para reconocimiento facial.")
        return False, None

    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    face_cascade = cv2.CascadeClassifier(cascade_path)
    if face_cascade.empty():
        cap.release()
        return False, None

    logger.info("📷 Verificando rostro en cámara...")
    start = time.time()
    hits = {}

    try:
        while time.time() - start < timeout_seconds:
            ret, frame = cap.read()
            if not ret or frame is None:
                time.sleep(0.05)
                continue

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            detected = face_cascade.detectMultiScale(
                gray, scaleFactor=1.2, minNeighbors=5, minSize=(70, 70)
            )
            if len(detected) == 0:
                continue

            # Tomar el rostro más grande (más cercano)
            x, y, w, h = max(detected, key=lambda r: r[2] * r[3])
            norm_crop, hist_crop = _prepare_face(gray[y:y + h, x:x + w])

            best_user = None
            best_score = 0.0

            for user_name, samples in profiles.items():
                user_best = 0.0
                for ref_norm, ref_hist in samples:
                    tmpl_score = float(cv2.matchTemplate(norm_crop, ref_norm, cv2.TM_CCOEFF_NORMED)[0][0])
                    hist_score = float(cv2.compareHist(hist_crop, ref_hist, cv2.HISTCMP_CORREL))
                    combined = 0.65 * tmpl_score + 0.35 * hist_score
                    if combined > user_best:
                        user_best = combined

                if user_best > best_score:
                    best_score = user_best
                    best_user = user_name

            if best_user and best_score >= threshold:
                hits[best_user] = hits.get(best_user, 0) + 1
                logger.info(f"📷 Coincidencia facial: {best_user} (score={best_score:.2f}, hits={hits[best_user]})")
                if hits[best_user] >= 2 or best_score >= 0.65:
                    if speak_func:
                        speak_func(f"Rostro verificado, {best_user}.", voice_model)
                    return True, best_user
    except Exception as e:
        logger.warning(f"Error durante reconocimiento facial: {e}")
    finally:
        cap.release()

    logger.info("📷 No se pudo confirmar identidad por cámara; pasando a huella.")
    return False, None
