import json
import subprocess

import numpy as np
import pytest
from fastapi.testclient import TestClient

from chorus import media

from .conftest import tone


@pytest.fixture
def client(fake_engine):
    from chorus import server

    with TestClient(server.app, base_url="http://localhost:8765") as c:
        yield c


@pytest.fixture
def wav(tmp_path):
    path = tmp_path / "in.wav"
    subprocess.run(
        [media.ffmpeg_bin(), "-v", "error", "-f", "lavfi", "-i", "sine=frequency=300:duration=3", str(path)],
        check=True,
    )
    return path


def test_transcribe_streams_segments_before_done(client, wav):
    with wav.open("rb") as f:
        job = client.post("/api/transcribe", files={"file": ("in.wav", f, "audio/wav")}, data={"language": "es"}).json()
    with client.stream("GET", f"/api/jobs/{job['job_id']}/events") as r:
        events = [json.loads(line[5:]) for line in r.iter_lines() if line.startswith("data:") and line != "data: {}"]
    kinds = [e["type"] for e in events]
    assert kinds.index("segment") < kinds.index("done")
    result = events[-1]["result"]
    assert result["text"] == "hola\nmundo"
    assert set(result["files"]) == {"txt", "srt", "vtt", "md", "json"}
    assert client.get(result["files"]["srt"]).status_code == 200

    hist = client.get("/api/history").json()["items"]
    assert hist[0]["id"] == result["id"]
    assert client.get(f"/api/history/{result['id']}").json()["segments"][0]["text"] == "hola"
    assert client.delete(f"/api/history/{result['id']}").status_code == 200


def test_rejects_path_traversal(client):
    assert client.get("/api/files/../../etc/passwd").status_code == 404
    assert client.get("/api/history/..").status_code == 404


def test_live_websocket(client):
    from .conftest import silence

    with client.websocket_connect("ws://localhost:8765/api/live") as ws:
        ws.send_text(json.dumps({"language": "es", "sample_rate": 48000}))
        assert ws.receive_json()["type"] == "ready"
        audio = np.repeat(np.concatenate([tone(1.5), silence(1.5)]), 3)  # 48 kHz
        for i in range(0, len(audio), 4800):
            ws.send_bytes(audio[i : i + 4800].astype(np.float32).tobytes())
        ws.send_text(json.dumps({"type": "stop"}))
        events = []
        while True:
            ev = ws.receive_json()
            events.append(ev)
            if ev["type"] == "saved":
                break
    assert any(e["type"] == "final" and e["text"] for e in events)
    assert events[-1]["result"]["files"]["txt"].startswith("/api/files/dictado-")


def test_blocks_dns_rebinding_host(client):
    assert client.get("/api/history", headers={"host": "evil.example"}).status_code == 400


def test_blocks_cross_origin_writes(client, wav):
    with wav.open("rb") as f:
        r = client.post("/api/transcribe", files={"file": ("in.wav", f, "audio/wav")}, headers={"origin": "https://evil.example"})
    assert r.status_code == 403
    assert client.post("/api/jobs/x/cancel", headers={"origin": "http://localhost:8765"}).status_code == 200


def test_blocks_cross_origin_websocket(client):
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("ws://localhost:8765/api/live", headers={"origin": "https://evil.example"}) as ws:
            ws.receive_text()


def test_branded_404_and_json_api_404(client):
    page = client.get("/no/such/page")
    assert page.status_code == 404 and "Chorus" in page.text and "aurora33" in page.text
    api = client.get("/api/does-not-exist")
    assert api.status_code == 404 and api.headers["content-type"].startswith("application/json")
