"""Whisper vía MLX (Apple Silicon). Streaming por ventanas cortadas en silencios."""

from typing import Iterator

import numpy as np

from .. import config
from . import chunker


class MLXEngine:
    name = "mlx-whisper"
    device = "Apple Silicon (Metal)"

    def __init__(self, model: str | None = None):
        import mlx_whisper  # import diferido: solo existe en macOS arm64

        self._mlx_whisper = mlx_whisper
        self.model = model or config.model_for("mlx")

    def warmup(self):
        self.transcribe_chunk(np.zeros(config.SAMPLE_RATE, dtype=np.float32), "en")

    def transcribe_chunk(self, audio, language, word_timestamps=False, initial_prompt=None) -> dict:
        raw = self._mlx_whisper.transcribe(
            audio.astype(np.float32),
            path_or_hf_repo=self.model,
            language=language,
            word_timestamps=word_timestamps,
            initial_prompt=initial_prompt,
            condition_on_previous_text=False,  # reduce alucinaciones repetitivas
            verbose=None,
        )
        segments = []
        for s in raw.get("segments", []):
            text = s["text"].strip()
            if not text:
                continue
            seg = {"start": float(s["start"]), "end": float(s["end"]), "text": text}
            if word_timestamps and s.get("words"):
                seg["words"] = [
                    {"start": float(w["start"]), "end": float(w["end"]), "word": w["word"].strip()} for w in s["words"]
                ]
            segments.append(seg)
        return {"language": raw.get("language"), "segments": segments}

    def transcribe_stream(self, audio, language, word_timestamps) -> Iterator[dict]:
        sr = config.SAMPLE_RATE
        rms = chunker.frame_rms(audio, sr)
        total = len(audio)
        prompt = None
        last_lang = None
        start = 0
        first = True
        retry_end = None  # fin de un tramo omitido que se re-procesa aislado
        while start < total:
            end = retry_end or chunker.next_end(audio, rms, start, sr, max_s=12.0 if first else 28.0)
            first = False
            retrying, retry_end = retry_end is not None, None
            piece = audio[start:end]
            offset = start / sr
            next_start = end
            if not chunker.is_silent(piece):
                # Con idioma automático se detecta en cada ventana: un video puede mezclar español e inglés.
                # El prompt (contexto previo) solo se usa con idioma fijo, para no sesgar hacia otro idioma.
                raw = self.transcribe_chunk(piece, language, word_timestamps, prompt if language else None)
                lang = language or raw["language"]
                if lang and lang != last_lang:
                    last_lang = lang
                    yield {"type": "language", "language": lang}
                texts = []
                for s in raw["segments"]:
                    s["start"] = round(min(s["start"] + offset, end / sr), 3)
                    s["end"] = round(min(s["end"] + offset, end / sr), 3)
                    for w in s.get("words", []):
                        w["start"] = round(w["start"] + offset, 3)
                        w["end"] = round(w["end"] + offset, 3)
                    texts.append(s["text"])
                    yield {"type": "segment", **s}
                prompt = " ".join(" ".join(texts).split()[-24:]) or None
                # Si el texto acaba mucho antes que la ventana y ese resto tiene voz, Whisper lo omitió
                # (típico cuando cambia el idioma a mitad de ventana): la siguiente ventana empieza ahí.
                if raw["segments"] and not retrying:
                    covered = int(raw["segments"][-1]["end"] * sr)
                    if end - covered > 3 * sr and covered - start > 2 * sr and not chunker.is_silent(audio[covered:end]):
                        next_start, retry_end = covered, end
            start = next_start
            yield {"type": "progress", "position": round(start / sr, 2)}
