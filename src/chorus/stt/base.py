from typing import Iterator, Protocol

import numpy as np


class Engine(Protocol):
    name: str
    model: str
    device: str

    def transcribe_chunk(
        self, audio: np.ndarray, language: str | None, word_timestamps: bool = False, initial_prompt: str | None = None
    ) -> dict:
        """Transcribe ≤30 s. Devuelve {"language", "segments": [{start, end, text, words?}]} (tiempos relativos)."""
        ...

    def transcribe_stream(self, audio: np.ndarray, language: str | None, word_timestamps: bool) -> Iterator[dict]:
        """Emite eventos en orden: {"type": "language", "language"}, {"type": "segment", ...},
        {"type": "progress", "position": seg}."""
        ...
