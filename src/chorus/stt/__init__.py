"""Selección del motor STT, estado del modelo y transcripción de alto nivel (en streaming)."""

import os
import platform
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterator

import numpy as np

from .. import config, formats, media
from .base import Engine

_engine: Engine | None = None
_engine_lock = threading.Lock()  # creación del motor
model_lock = threading.Lock()  # un solo modelo en GPU/RAM: una inferencia a la vez

status = {"state": "idle", "error": None}  # idle | downloading | loading | ready | error


def engine_name() -> str:
    if config.STT_ENGINE:
        return config.STT_ENGINE
    if sys.platform == "darwin" and platform.machine() == "arm64":
        return "mlx"
    return "faster"


def _hf_repo() -> str | None:
    name = engine_name()
    model = config.model_for(name)
    if name == "mlx":
        return model
    try:
        from faster_whisper.utils import _MODELS

        return _MODELS.get(model, model if "/" in model else None)
    except Exception:
        return None


def model_cached() -> bool:
    repo = _hf_repo()
    if not repo:
        return Path(config.model_for(engine_name())).exists()
    hub = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub"
    root = hub / f"models--{repo.replace('/', '--')}"
    snap = root / "snapshots"
    if not snap.is_dir():
        return False
    # Una descarga interrumpida deja la carpeta del snapshot sin pesos: eso no cuenta como
    # descargado, o se activaría el modo sin conexión y nunca se completaría. Hugging Face solo
    # enlaza el archivo en el snapshot al terminarlo; los blobs .incomplete viejos se ignoran.
    for rev in snap.iterdir():
        for pattern in _WEIGHTS:
            for f in rev.glob(pattern):
                if f.is_file() and f.stat().st_size > 0:  # is_file sigue el symlink al blob
                    return True
    return False


# Archivos de pesos: faster-whisper (CTranslate2) y mlx-whisper
_WEIGHTS = ("model.bin", "*.safetensors", "weights.npz")


def get_engine() -> Engine:
    """Carga el modelo una sola vez y lo mantiene en memoria."""
    global _engine
    with _engine_lock:
        if _engine is None:
            cached = model_cached()
            if cached:
                # Modelo ya descargado: no consultar Hugging Face (100% sin conexión)
                os.environ.setdefault("HF_HUB_OFFLINE", "1")
            status.update(state="loading" if cached else "downloading", error=None)
            try:
                if engine_name() == "mlx":
                    from .mlx_engine import MLXEngine

                    eng = MLXEngine()
                else:
                    from .faster_engine import FasterEngine

                    eng = FasterEngine()
                with model_lock:
                    eng.warmup()  # mlx descarga y carga pesos en la primera inferencia
                _engine = eng
                status.update(state="ready")
            except Exception as e:
                status.update(state="error", error=str(e))
                raise
        return _engine


def warmup_async():
    threading.Thread(target=lambda: _safe(get_engine), daemon=True, name="chorus-warmup").start()


def _safe(fn):
    try:
        fn()
    except Exception:  # noqa: BLE001 — el estado queda en `status`
        pass


def info() -> dict:
    name = engine_name()
    return {
        **status,
        "engine": name,
        "model": config.model_for(name),
        "profile": config.MODEL_PROFILE,
        "device": getattr(_engine, "device", None),
        "gpu_error": getattr(_engine, "gpu_error", None),  # GPU NVIDIA presente pero sin librerías CUDA
        "cached": model_cached(),
    }


def _locked(gen: Iterator[dict]) -> Iterator[dict]:
    """Avanza el generador con el modelo bloqueado solo durante cada paso, para que el dictado
    en vivo pueda intercalarse con una transcripción larga."""
    while True:
        with model_lock:
            try:
                ev = next(gen)
            except StopIteration:
                return
        yield ev


def iter_transcribe(
    path: str | Path,
    language: str | None = None,
    word_timestamps: bool = False,
    display_name: str | None = None,
    out_dir: Path | None = None,
) -> Iterator[dict]:
    """Transcribe audio o video emitiendo eventos:
    info → language → segment/progress… → done (con rutas a txt/srt/vtt/json)."""
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"No existe el archivo: {path}")

    meta = media.probe(path)
    if not meta.has_audio:
        raise media.MediaError("El archivo no tiene pista de audio.")
    yield {"type": "info", "duration": meta.duration, "has_video": meta.has_video, "stage": "decoding"}

    audio = media.load_audio(path)
    duration = len(audio) / config.SAMPLE_RATE or meta.duration
    if status["state"] != "ready":
        stage = "loading" if model_cached() else "downloading"
        yield {"type": "info", "duration": duration, "has_video": meta.has_video, "stage": stage}
    engine = get_engine()
    yield {"type": "info", "duration": duration, "has_video": meta.has_video, "stage": "transcribing"}

    t0 = time.time()
    segments: list[dict] = []
    current = language
    spoken: dict[str, float] = {}  # segundos de voz por idioma → idioma principal
    for ev in _locked(engine.transcribe_stream(audio, language or None, word_timestamps)):
        if ev["type"] == "language":
            current = ev["language"]
        elif ev["type"] == "segment":
            seg = {k: v for k, v in ev.items() if k != "type"}
            if current:
                spoken[current] = spoken.get(current, 0.0) + seg["end"] - seg["start"]
            segments.append(seg)
        elif ev["type"] == "progress":
            elapsed = time.time() - t0
            pos = min(ev["position"], duration)
            ev = {**ev, "duration": duration, "elapsed": round(elapsed, 2), "speed": round(pos / elapsed, 1) if elapsed else None}
        yield ev
    elapsed = time.time() - t0

    stem = Path(display_name or path.name).stem
    out_dir = out_dir or config.OUTPUT_DIR / f"{stem}-{datetime.now():%Y%m%d-%H%M%S}"
    result = {
        "source": display_name or str(path),
        "engine": engine.name,
        "model": engine.model,
        "language": max(spoken, key=spoken.get) if spoken else current,
        "languages": sorted(spoken, key=spoken.get, reverse=True),
        "duration": round(duration, 2),
        "has_video": meta.has_video,
        "processing_seconds": round(elapsed, 2),
        "created": datetime.now().isoformat(timespec="seconds"),
        "text": formats.to_txt(segments).strip(),
        "segments": segments,
    }
    files = formats.write_all(result, out_dir, stem)
    result["files"] = {k: str(v) for k, v in files.items()}
    yield {"type": "done", "result": result}


def transcribe_file(
    path: str | Path,
    language: str | None = None,
    word_timestamps: bool = False,
    out_dir: Path | None = None,
    display_name: str | None = None,
    on_event: Callable[[dict], None] | None = None,
) -> dict:
    """Versión bloqueante (CLI / MCP). `on_event` recibe los eventos según llegan."""
    for ev in iter_transcribe(path, language, word_timestamps, display_name, out_dir):
        if on_event:
            on_event(ev)
        if ev["type"] == "done":
            return ev["result"]
    raise RuntimeError("La transcripción terminó sin resultado.")


def transcribe_array(audio: np.ndarray, language: str | None = None, initial_prompt: str | None = None) -> dict:
    """Fragmento corto en memoria (dictado en vivo)."""
    engine = get_engine()
    with model_lock:
        return engine.transcribe_chunk(audio, language or None, False, initial_prompt)
