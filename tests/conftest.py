import numpy as np
import pytest

SR = 16000


def tone(seconds: float, amp: float = 0.2, freq: float = 220.0) -> np.ndarray:
    t = np.arange(int(seconds * SR)) / SR
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def silence(seconds: float) -> np.ndarray:
    return np.zeros(int(seconds * SR), dtype=np.float32)


class FakeEngine:
    """Motor falso: un segmento por cada tramo con 'voz' (tono) de la entrada."""

    name = "fake"
    model = "fake-model"
    device = "cpu"

    def warmup(self):
        pass

    def transcribe_chunk(self, audio, language, word_timestamps=False, initial_prompt=None):
        dur = len(audio) / SR
        voiced = float(np.abs(audio).max()) > 0.05 if len(audio) else False
        segs = [{"start": 0.0, "end": round(dur, 2), "text": f"voz {dur:.1f}s"}] if voiced else []
        return {"language": language or "es", "segments": segs}

    def transcribe_stream(self, audio, language, word_timestamps):
        yield {"type": "language", "language": language or "es"}
        yield {"type": "segment", "start": 0.0, "end": 1.0, "text": "hola"}
        yield {"type": "progress", "position": 1.0}
        yield {"type": "segment", "start": 1.0, "end": 2.0, "text": "mundo"}
        yield {"type": "progress", "position": len(audio) / SR}


@pytest.fixture
def fake_engine(monkeypatch, tmp_path):
    from chorus import config, stt

    eng = FakeEngine()
    monkeypatch.setattr(stt, "_engine", eng)
    monkeypatch.setitem(stt.status, "state", "ready")
    monkeypatch.setattr(config, "OUTPUT_DIR", tmp_path)
    return eng
