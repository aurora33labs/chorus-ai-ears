"""Dictado en vivo: recibe PCM float32 16 kHz por trozos y emite texto parcial y final.

Lógica pura (sin red) para poder probarla: el servidor llama `add()` con el audio que llega y
`poll()` periódicamente desde un hilo. Los tiempos se miden en muestras, no en reloj.

- partial: transcripción provisional de la frase en curso (se reescribe ~1 vez por segundo).
- final: la frase se cierra tras una pausa (o al llegar a `max_s` cortando en un silencio).
"""

import threading
import time
from typing import Callable

import numpy as np

from .. import config
from .chunker import FRAME_S, frame_rms

# Frases que Whisper inventa sobre ruido o silencio (subtítulos de YouTube en su entrenamiento)
HALLUCINATIONS = {
    "subtítulos realizados por la comunidad de amara.org",
    "subtítulos por la comunidad de amara.org",
    "¡suscríbete!",
    "suscríbete al canal",
    "gracias por ver el video.",
    "gracias por ver el vídeo.",
    "thanks for watching!",
    "thank you for watching.",
    "please subscribe.",
}

TranscribeFn = Callable[[np.ndarray, str | None, str | None], dict]


def _clean(text: str) -> str:
    t = " ".join(text.split())
    return "" if t.lower().strip(" .¡!¿?") in {h.strip(" .¡!¿?") for h in HALLUCINATIONS} else t


class LiveSession:
    def __init__(
        self,
        transcribe: TranscribeFn,
        language: str | None = None,
        sr: int = config.SAMPLE_RATE,
        partial_every_s: float = 0.8,
        end_silence_s: float = 0.7,
        paragraph_gap_s: float = 2.0,
        max_s: float = 12.0,
    ):
        self._transcribe = transcribe
        self.language = language or None
        self.sr = sr
        self.partial_every = int(partial_every_s * sr)
        self.end_silence = end_silence_s
        self.paragraph_gap = int(paragraph_gap_s * sr)
        self.max_len = int(max_s * sr)
        self._lock = threading.Lock()
        self._buf = np.zeros(0, dtype=np.float32)
        self._offset = 0  # muestra absoluta de _buf[0]
        self._last_partial_len = 0
        self._partial_cost = 0.0  # segundos que tardó el último parcial (CPU ~3 s, GPU ~0.15 s)
        self._last_partial_text = ""
        self._last_final_end: int | None = None
        self._prompt: str | None = None
        self._floor = 0.003
        self.detected: str | None = language or None
        self.segments: list[dict] = []

    # ---------- entrada ----------
    def add(self, pcm: np.ndarray):
        with self._lock:
            self._buf = np.concatenate([self._buf, pcm.astype(np.float32, copy=False)])

    def _drop(self, n: int):
        with self._lock:
            self._buf = self._buf[n:]
            self._offset += n
        self._last_partial_len = 0

    # ---------- detección de voz ----------
    def _voiced(self, rms: np.ndarray) -> np.ndarray:
        if len(rms):
            self._floor = 0.9 * self._floor + 0.1 * float(np.percentile(rms, 10))
        # Umbral adaptativo al ruido de fondo, acotado para no perder voz suave
        return rms > float(np.clip(self._floor * 3, 0.008, 0.025))

    # ---------- transcripción ----------
    def _run(self, audio: np.ndarray) -> str:
        # Idioma automático: se detecta en cada frase (se puede alternar español/inglés).
        # El contexto previo solo se usa con idioma fijo, para no empujar la traducción.
        raw = self._transcribe(audio, self.language, self._prompt if self.language else None)
        if raw.get("language"):
            self.detected = raw["language"]
        return _clean(" ".join(s["text"] for s in raw.get("segments", [])))

    def _final(self, end: int, first_voice: int) -> dict:
        with self._lock:
            audio = self._buf[:end].copy()
        start_abs = self._offset + first_voice
        text = self._run(audio)
        paragraph = self._last_final_end is None or start_abs - self._last_final_end >= self.paragraph_gap
        end_abs = self._offset + end
        self._drop(end)
        self._last_partial_text = ""
        ev = {
            "type": "final",
            "text": text,
            "start": round(start_abs / self.sr, 2),
            "end": round(end_abs / self.sr, 2),
            "paragraph": paragraph,
        }
        if text:
            self._last_final_end = end_abs
            self._prompt = " ".join((((self._prompt or "") + " " + text).split())[-24:])
            self.segments.append({"start": ev["start"], "end": ev["end"], "text": text, "language": self.detected})
        return ev

    def poll(self) -> list[dict]:
        with self._lock:
            buf = self._buf.copy()
        n = len(buf)
        if n < int(0.3 * self.sr):
            return []
        hop = int(self.sr * FRAME_S)
        rms = frame_rms(buf, self.sr)
        voiced = self._voiced(rms)
        idx = np.flatnonzero(voiced)

        if len(idx) < 3:  # sin voz: no acumular silencio
            keep = int(0.3 * self.sr)
            if n > self.sr:
                self._drop(n - keep)
            return []

        first_voice = max(0, int(idx[0]) * hop - int(0.2 * self.sr))
        last_voice_end = (int(idx[-1]) + 1) * hop
        trailing_silence = (n - last_voice_end) / self.sr

        if trailing_silence >= self.end_silence:
            return [self._final(min(n, last_voice_end + int(0.25 * self.sr)), first_voice)]

        if n >= self.max_len:
            # Frase demasiado larga sin pausa: corta en el punto más silencioso de la 2.ª mitad
            lo, hi = len(rms) // 2, len(rms)
            k = max(1, int(0.3 / FRAME_S))
            smooth = np.convolve(rms[lo:hi], np.ones(k) / k, mode="same")
            cut = (lo + int(np.argmin(smooth))) * hop
            return [self._final(cut, first_voice)]

        # Parcial cada `partial_every` de audio nuevo, pero nunca más seguido de lo que tarda en
        # calcularse: en CPU, pedirlos cada 0.8 s amontonaba trabajo y retrasaba el texto final.
        gap = max(self.partial_every, int(self._partial_cost * 1.25 * self.sr))
        if n - self._last_partial_len >= gap:
            self._last_partial_len = n
            t0 = time.monotonic()
            text = self._run(buf[first_voice:])
            self._partial_cost = time.monotonic() - t0
            if text and text != self._last_partial_text:
                self._last_partial_text = text
                return [{"type": "partial", "text": text}]
        return []

    def flush(self) -> list[dict]:
        """Cierra la frase pendiente (al detener el micrófono)."""
        with self._lock:
            buf = self._buf.copy()
        if len(buf) < int(0.3 * self.sr):
            return []
        rms = frame_rms(buf, self.sr)
        idx = np.flatnonzero(self._voiced(rms))
        if len(idx) < 3:
            return [{"type": "final", "text": "", "paragraph": False}] if self._last_partial_text else []
        hop = int(self.sr * FRAME_S)
        return [self._final(len(buf), max(0, int(idx[0]) * hop - int(0.2 * self.sr)))]
