import os
import sys
import types
import importlib.metadata
import numpy as np
import logging
from pathlib import Path
import sounddevice as sd
import time

logger = logging.getLogger("VoiceAuth")

# Shim mínimo para webrtcvad en Python 3.12+ cuando falta pkg_resources (setuptools >= 81)
if "pkg_resources" not in sys.modules:
    try:
        import pkg_resources  # type: ignore # noqa: F401
    except ImportError:
        _pkg_shim = types.ModuleType("pkg_resources")

        class _Dist:
            def __init__(self, name):
                try:
                    self.version = importlib.metadata.version(name)
                except Exception:
                    self.version = "0.0.0"

        setattr(_pkg_shim, "get_distribution", lambda name: _Dist(name))
        sys.modules["pkg_resources"] = _pkg_shim

try:
    from resemblyzer import VoiceEncoder, preprocess_wav
    HAS_RESEMBLYZER = True
except Exception as e:
    HAS_RESEMBLYZER = False
    logger.warning(f"Resemblyzer no disponible ({e}). La autenticación por voz estará deshabilitada.")


class VoiceAuthenticator:
    def __init__(self, storage_path=None):
        if storage_path:
            self.storage_path = Path(storage_path)
        else:
            xdg_config = os.environ.get("XDG_CONFIG_HOME")
            base_dir = Path(xdg_config) / "Fina" if xdg_config else Path.home() / ".config" / "Fina"
            self.storage_path = base_dir / "voice_profiles"

        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.profiles_file = self.storage_path / "profiles.json"
        self._profiles_cache = {}
        self._cache_mtime = None

        if HAS_RESEMBLYZER:
            print("🧠 Loading Voice Encoder Model...")
            self.encoder = VoiceEncoder()
            self._refresh_profiles_cache()
            print(f"✅ Voice Encoder Loaded ({len(self._profiles_cache)} perfiles en caché).")
        else:
            self.encoder = None
            logger.error("No se pudo inicializar VoiceEncoder porque resemblyzer no está disponible.")

    @staticmethod
    def _l2_normalize(vec):
        norm = np.linalg.norm(vec)
        return (vec / norm) if norm > 0 else vec

    def _refresh_profiles_cache(self):
        """Carga y normaliza los perfiles .npy en memoria solo si cambió el directorio."""
        try:
            dir_mtime = self.storage_path.stat().st_mtime
        except Exception:
            dir_mtime = None

        if self._cache_mtime is not None and dir_mtime == self._cache_mtime:
            return

        cache = {}
        for p_file in self.storage_path.glob("*.npy"):
            try:
                embed = np.load(p_file).astype(np.float32)
                cache[p_file.stem] = self._l2_normalize(embed)
            except Exception as e:
                logger.error(f"Error cargando perfil {p_file.name}: {e}")

        self._profiles_cache = cache
        self._cache_mtime = dir_mtime

    @staticmethod
    def _prepare_audio(audio_data, fs=16000):
        """Normaliza amplitud, elimina DC offset y valida señal antes de preprocesar."""
        wav = np.asarray(audio_data).flatten().astype(np.float32)
        if wav.size == 0:
            return None

        # Convertir int16 a [-1, 1] si hace falta
        peak = float(np.abs(wav).max())
        if peak > 1.0:
            wav = wav / 32768.0
            peak = float(np.abs(wav).max())

        if peak < 1e-4:
            return None

        # Eliminar DC offset y normalizar suavemente voces muy bajas para mejorar VAD
        wav = wav - float(np.mean(wav))
        if peak < 0.15:
            wav = np.clip(wav * (0.25 / peak), -1.0, 1.0)

        processed = preprocess_wav(wav, source_sr=fs)
        # Requerir al menos ~0.25s de voz útil para soportar palabras cortas ("adiós", "sí")
        if processed is None or len(processed) < int(0.25 * 16000):
            return None
        return processed

    def record_audio(self, duration=3, fs=16000):
        print(f"🎤 Recording for {duration} seconds...")
        recording = sd.rec(int(duration * fs), samplerate=fs, channels=1)
        sd.wait()
        print("✅ Recording finished")
        return recording.flatten(), fs

    def enroll_new_user(self, user_name, num_samples=3):
        """Enrola un nuevo usuario grabando múltiples muestras."""
        if not HAS_RESEMBLYZER or not self.encoder:
            logger.error("No se puede enrolar: VoiceEncoder no disponible.")
            return False

        embeddings = []
        print(f"\n--- Enrolling Voice for {user_name} ---")
        print("Please speak a full sentence naturally when prompted.")

        prompts = [
            "La temperatura en Buenos Aires es agradable hoy.",
            "Fina, por favor abre el navegador y busca noticias.",
            "Me gusta escuchar música mientras trabajo en la computadora."
        ]

        for i in range(num_samples):
            prompt = prompts[i % len(prompts)]
            print(f"\n📝 Sample {i+1}/{num_samples}")
            print(f"Say: '{prompt}'")
            input("Press Enter to start recording...")

            wav_data, fs = self.record_audio(duration=4, fs=16000)
            processed_wav = self._prepare_audio(wav_data, fs=fs)
            if processed_wav is None:
                print("⚠️ Audio muy bajo o corto, intenta hablar más claro.")
                continue
            embed = self.encoder.embed_utterance(processed_wav)
            embeddings.append(self._l2_normalize(embed))
            print(f"✅ Sample {i+1} captured.")
            time.sleep(1)

        if not embeddings:
            return False

        avg_embed = self._l2_normalize(np.mean(embeddings, axis=0))
        file_path = self.storage_path / f"{user_name}.npy"
        np.save(file_path, avg_embed)
        self._cache_mtime = None
        self._refresh_profiles_cache()
        print(f"\n✅ Voice profile for {user_name} saved at {file_path}")
        return True

    def verify_user(self, user_name, audio_data, fs=16000, threshold=0.65):
        """Verifica si el audio coincide con el perfil del usuario."""
        if not HAS_RESEMBLYZER or not self.encoder:
            return False, 0.0

        self._refresh_profiles_cache()
        target_embed = self._profiles_cache.get(user_name)
        if target_embed is None:
            logger.warning(f"Voice profile for {user_name} not found.")
            return False, 0.0

        processed_wav = self._prepare_audio(audio_data, fs=fs)
        if processed_wav is None:
            return False, 0.0

        candidate_embed = self._l2_normalize(self.encoder.embed_utterance(processed_wav))
        similarity = float(np.dot(candidate_embed, target_embed))
        return bool(similarity > threshold), similarity

    def identify_user(self, audio_data, fs=16000, threshold=0.65):
        """
        Identifica al hablante comparando contra los perfiles cacheados en memoria.
        Retorna (user_name, score) o (None, score).
        """
        if not HAS_RESEMBLYZER or not self.encoder:
            return None, 0.0

        self._refresh_profiles_cache()
        if not self._profiles_cache:
            return None, 0.0

        try:
            processed_wav = self._prepare_audio(audio_data, fs=fs)
            if processed_wav is None:
                return None, 0.0
            candidate_embed = self._l2_normalize(self.encoder.embed_utterance(processed_wav))
        except Exception as e:
            logger.error(f"Error procesando audio para identificación: {e}")
            return None, 0.0

        best_user = None
        best_score = 0.0

        for user_name, target_embed in self._profiles_cache.items():
            similarity = float(np.dot(candidate_embed, target_embed))
            if similarity > best_score:
                best_score = similarity
                best_user = user_name

        # Umbral adaptativo: comandos cortos (< 1.0s de voz) tienen menor varianza acústica
        effective_threshold = min(threshold, 0.52) if len(processed_wav) < 16000 else threshold
        if best_score > effective_threshold:
            return best_user, best_score

        return None, best_score
