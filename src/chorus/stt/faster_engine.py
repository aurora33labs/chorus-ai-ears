"""Whisper vía faster-whisper / CTranslate2 (Windows, Linux, Intel Mac). Streaming nativo."""

import os
import subprocess
import sys
from pathlib import Path
from typing import Iterator

import numpy as np

from .. import config


def physical_cores() -> int:
    """Núcleos físicos: con SMT/Hyper-Threading, usar todos los hilos lógicos es ~15 % más lento.
    Si no se puede saber, todos los lógicos menos uno (lo seguro en CPUs sin SMT)."""
    logical = os.cpu_count() or 4
    try:
        topo = Path("/sys/devices/system/cpu")
        if topo.is_dir():  # Linux: un grupo de hermanos por núcleo físico
            groups = {p.read_text().strip() for p in topo.glob("cpu[0-9]*/topology/thread_siblings_list") if p.is_file()}
            if groups:
                return max(1, len(groups))
        if sys.platform == "darwin":
            out = subprocess.run(["sysctl", "-n", "hw.physicalcpu"], capture_output=True, text=True, timeout=5)
            return max(1, int(out.stdout.strip()))
        if sys.platform == "win32":
            ps = "(Get-CimInstance Win32_Processor | Measure-Object NumberOfCores -Sum).Sum"
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps],
                capture_output=True, text=True, timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return max(1, int(out.stdout.strip()))
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return max(1, logical - 1)


class FasterEngine:
    name = "faster-whisper"

    def __init__(self, model: str | None = None):
        from . import cuda_libs

        cuda_libs.preload()  # cuBLAS/cuDNN del extra `gpu`, antes de que CTranslate2 los busque
        from faster_whisper import WhisperModel

        self.gpu_error: str | None = None
        try:
            import ctranslate2

            cuda = ctranslate2.get_cuda_device_count() > 0
        except Exception:
            cuda = False
        if config.env("DEVICE").lower() == "cpu":
            cuda = False
        self.model = model or config.model_for("faster")
        self._WhisperModel = WhisperModel
        try:
            self._load(cuda)
        except Exception as e:  # noqa: BLE001 — la GPU no arrancó: seguimos en CPU y se dice por qué
            if not cuda:
                raise
            self.gpu_error = f"{type(e).__name__}: {e}"[:300]
            self._load(False)

    def _load(self, cuda: bool):
        self.cuda = cuda
        self.device = "GPU NVIDIA (CUDA)" if cuda else "CPU"
        if not cuda:
            self._model = self._WhisperModel(self.model, device="cpu", compute_type="int8", cpu_threads=physical_cores())
            return
        # GPU: pesos int8 y cálculo en float16 = misma velocidad que float16 con ~la mitad de VRAM.
        # Las GPU sin int8 eficiente (anteriores a Pascal) lo rechazan: entonces float16.
        try:
            self._model = self._WhisperModel(self.model, device="cuda", compute_type="int8_float16")
        except ValueError:
            self._model = self._WhisperModel(self.model, device="cuda", compute_type="float16")

    def warmup(self):
        try:
            self.transcribe_chunk(np.zeros(config.SAMPLE_RATE, dtype=np.float32), "en")
        except Exception as e:
            # GPU NVIDIA sin las librerías CUDA (cuBLAS/cuDNN): seguimos en CPU y se dice por qué
            if not self.cuda:
                raise
            self.gpu_error = f"{type(e).__name__}: {e}"[:300]
            self._load(False)
            self.transcribe_chunk(np.zeros(config.SAMPLE_RATE, dtype=np.float32), "en")

    @staticmethod
    def _seg(s, word_timestamps: bool) -> dict:
        seg = {"start": round(float(s.start), 3), "end": round(float(s.end), 3), "text": s.text.strip()}
        if word_timestamps and s.words:
            seg["words"] = [
                {"start": round(float(w.start), 3), "end": round(float(w.end), 3), "word": w.word.strip()} for w in s.words
            ]
        return seg

    def transcribe_chunk(self, audio, language, word_timestamps=False, initial_prompt=None) -> dict:
        seg_iter, info = self._model.transcribe(
            audio.astype(np.float32),
            language=language,
            word_timestamps=word_timestamps,
            initial_prompt=initial_prompt,
            condition_on_previous_text=False,
            beam_size=1,  # dictado en vivo: latencia antes que exactitud máxima
        )
        segs = [self._seg(s, word_timestamps) for s in seg_iter if s.text.strip()]
        return {"language": info.language, "segments": segs}

    def transcribe_stream(self, audio, language, word_timestamps) -> Iterator[dict]:
        seg_iter, info = self._model.transcribe(
            audio.astype(np.float32),
            language=language,
            word_timestamps=word_timestamps,
            vad_filter=True,
            condition_on_previous_text=False,
            multilingual=language is None,  # detecta idioma por segmento: videos que mezclan ES/EN
        )
        yield {"type": "language", "language": info.language}
        for s in seg_iter:  # generador: cada segmento sale en cuanto se decodifica
            if s.text.strip():
                yield {"type": "segment", **self._seg(s, word_timestamps)}
            yield {"type": "progress", "position": round(float(s.end), 2)}
