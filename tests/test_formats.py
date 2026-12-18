from chorus import formats

SEGS = [{"start": 0.0, "end": 1.5, "text": "Hola"}, {"start": 3661.25, "end": 3662.0, "text": "adiós"}]


def test_srt_vtt_timestamps():
    srt = formats.to_srt(SEGS)
    assert "00:00:00,000 --> 00:00:01,500" in srt
    assert "01:01:01,250 --> 01:01:02,000" in srt
    assert formats.to_vtt(SEGS).startswith("WEBVTT")


def test_write_all(tmp_path):
    files = formats.write_all({"source": "x.mp4", "language": "es", "duration": 4.0, "segments": SEGS}, tmp_path, "x")
    assert set(files) == {"txt", "srt", "vtt", "md", "json"}
    assert files["txt"].read_text(encoding="utf-8") == "Hola\nadiós\n"
