import numpy as np

from chorus.stt import chunker

from .conftest import SR, silence, tone


def test_short_audio_single_chunk():
    assert chunker.split(tone(5)) == [(0, 5 * SR)]


def test_cuts_in_silence_and_covers_everything():
    audio = np.concatenate([tone(9), silence(1.0), tone(15), silence(1.0), tone(20)])
    chunks = chunker.split(audio)
    assert chunks[0][0] == 0 and chunks[-1][1] == len(audio)
    for (a, b), (c, _) in zip(chunks, chunks[1:]):
        assert b == c  # contiguos, sin huecos
    # el primer corte cae dentro del silencio tras los 9 s de tono
    first_cut = chunks[0][1] / SR
    assert 9.0 <= first_cut <= 10.0
    assert all((b - a) / SR <= 28.01 for a, b in chunks)


def test_is_silent():
    assert chunker.is_silent(silence(3))
    assert not chunker.is_silent(np.concatenate([silence(2), tone(0.5)]))
