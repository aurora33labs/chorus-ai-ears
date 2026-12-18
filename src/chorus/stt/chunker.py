"""Divide audio largo en ventanas para Whisper, cortando en los silencios.

Whisper procesa ventanas de 30 s. Cortar nosotros (en el punto de menor energía) permite
emitir texto en cuanto termina cada ventana, en lugar de esperar al archivo completo.
"""

import numpy as np

from .. import config

FRAME_S = 0.05  # resolución del análisis de energía


def frame_rms(audio: np.ndarray, sr: int = config.SAMPLE_RATE) -> np.ndarray:
    hop = int(sr * FRAME_S)
    n = len(audio) // hop
    if n == 0:
        return np.zeros(0, dtype=np.float32)
    frames = audio[: n * hop].reshape(n, hop)
    return np.sqrt((frames.astype(np.float64) ** 2).mean(axis=1)).astype(np.float32)


def next_end(
    audio: np.ndarray,
    rms: np.ndarray,
    start: int,
    sr: int = config.SAMPLE_RATE,
    max_s: float = 28.0,
    min_s: float = 12.0,
) -> int:
    """Fin de la ventana que empieza en `start`: el silencio más profundo entre min_s y max_s."""
    total = len(audio)
    if total - start <= max_s * sr:
        return total
    hop = int(sr * FRAME_S)
    lo = (start + int(min(min_s, max_s * 0.5) * sr)) // hop
    hi = (start + int(max_s * sr)) // hop
    window = rms[lo:hi]
    if len(window) == 0:
        return start + int(max_s * sr)
    # Suavizado de 0.3 s para elegir una pausa real y no un instante entre sílabas
    k = max(1, int(0.3 / FRAME_S))
    smooth = np.convolve(window, np.ones(k) / k, mode="same")
    return (lo + int(np.argmin(smooth))) * hop


def split(
    audio: np.ndarray,
    sr: int = config.SAMPLE_RATE,
    max_s: float = 28.0,
    min_s: float = 12.0,
    first_max_s: float = 12.0,
) -> list[tuple[int, int]]:
    """Devuelve [(inicio, fin)] en muestras. La primera ventana es más corta para que el primer
    texto aparezca rápido; el resto busca el silencio más profundo entre min_s y max_s."""
    rms = frame_rms(audio, sr)
    chunks = []
    start = 0
    while start < len(audio):
        end = next_end(audio, rms, start, sr, first_max_s if not chunks else max_s, min_s)
        chunks.append((start, end))
        start = end
    return chunks


def is_silent(audio: np.ndarray, threshold: float = 0.004) -> bool:
    """Ventanas casi mudas se saltan: Whisper tiende a inventar texto en silencio."""
    if len(audio) == 0:
        return True
    rms = frame_rms(audio)
    if len(rms) == 0:
        return True
    # Percentil alto: basta con que haya algo de voz en la ventana
    return float(np.percentile(rms, 95)) < threshold
