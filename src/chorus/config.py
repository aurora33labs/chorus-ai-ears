"""Rutas y valores por defecto. Todo se puede sobrescribir con variables de entorno."""

import os
from pathlib import Path


def env(name: str, default: str = "") -> str:
    """CHORUS_<name>; si no existe, el nombre anterior VOXLOCAL_<name> (instalaciones previas)."""
    return os.environ.get(f"CHORUS_{name}") or os.environ.get(f"VOXLOCAL_{name}") or default


ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT / "web"
OUTPUT_DIR = Path(env("OUTPUT_DIR") or ROOT / "outputs").expanduser().resolve()

HOST = env("HOST", "127.0.0.1")
PORT = int(env("PORT", "8765"))

SAMPLE_RATE = 16000  # lo que espera Whisper

# Motor STT: "mlx" (Apple Silicon) o "faster" (Windows / Linux / Intel). Vacío = autodetectar.
STT_ENGINE = env("STT_ENGINE", "")

# Perfiles de modelo: rapido (default), preciso, ligero.
MODEL_PROFILES = {
    "rapido": {"mlx": "mlx-community/whisper-large-v3-turbo", "faster": "large-v3-turbo", "size": "~1.6 GB"},
    "preciso": {"mlx": "mlx-community/whisper-large-v3-mlx", "faster": "large-v3", "size": "~3 GB"},
    "ligero": {"mlx": "mlx-community/whisper-small-mlx", "faster": "small", "size": "~480 MB"},
}
MODEL_PROFILE = env("MODEL", "rapido")
# Sobrescribir el repo/modelo exacto (opcional)
STT_MODEL_MLX = env("STT_MODEL_MLX", "")
STT_MODEL_FASTER = env("STT_MODEL_FASTER", "")

LANGUAGES = {"es": "Español", "en": "English"}

AUDIO_EXTS = {".opus", ".ogg", ".oga", ".m4a", ".mp3", ".wav", ".aac", ".flac", ".aiff", ".aif", ".webm", ".amr"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".m4v", ".webm"}


def model_for(engine: str, profile: str | None = None) -> str:
    override = STT_MODEL_MLX if engine == "mlx" else STT_MODEL_FASTER
    if override:
        return override
    prof = MODEL_PROFILES.get(profile or MODEL_PROFILE, MODEL_PROFILES["rapido"])
    return prof[engine]
