"""Lectura de audio/video con ffmpeg (del sistema o el estático de imageio-ffmpeg)."""

import functools
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import config


class MediaError(RuntimeError):
    pass


@dataclass
class MediaInfo:
    duration: float
    has_video: bool
    has_audio: bool


@functools.cache
def ffmpeg_bin() -> str:
    """ffmpeg del sistema si existe; si no, el binario estático que trae imageio-ffmpeg."""
    path = shutil.which("ffmpeg")
    if path:
        return path
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:  # noqa: BLE001
        raise MediaError("No se encontró ffmpeg. Ejecuta `uv sync` de nuevo o instala ffmpeg.") from e


_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # evita ventanas de consola en Windows


def probe(path: Path) -> MediaInfo:
    """Duración y pistas leyendo la cabecera que imprime `ffmpeg -i` (no requiere ffprobe)."""
    out = subprocess.run(
        [ffmpeg_bin(), "-hide_banner", "-i", str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=_NO_WINDOW,
    )
    info = out.stderr
    if "Invalid data found" in info or "No such file" in info:
        raise MediaError("ffmpeg no pudo leer el archivo (¿formato no soportado o archivo dañado?).")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", info)
    duration = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0.0
    streams = re.findall(r"Stream #\S+.*?: (Video|Audio): (.*)", info)
    # Las portadas embebidas (mp3/m4a) aparecen como video con "(attached pic)"
    has_video = any(kind == "Video" and "attached pic" not in rest for kind, rest in streams)
    has_audio = any(kind == "Audio" for kind, _ in streams)
    return MediaInfo(duration=duration, has_video=has_video, has_audio=has_audio)


def load_audio(path: Path | str, sr: int = config.SAMPLE_RATE) -> np.ndarray:
    """Decodifica cualquier audio o video a float32 mono `sr` Hz directo a memoria (sin archivo temporal)."""
    out = subprocess.run(
        [ffmpeg_bin(), "-nostdin", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
        capture_output=True,
        creationflags=_NO_WINDOW,
    )
    if out.returncode != 0:
        raise MediaError(f"ffmpeg falló: {out.stderr.decode('utf-8', 'replace').strip()[-500:]}")
    return np.frombuffer(out.stdout, dtype=np.float32).copy()
