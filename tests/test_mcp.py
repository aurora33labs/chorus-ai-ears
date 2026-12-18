import json
import sys

import pytest
from fastapi.testclient import TestClient

from chorus import mcp_install, mcp_server



@pytest.fixture
def client(fake_engine):
    from chorus import server

    with TestClient(server.app, base_url="http://localhost:8765", client=("127.0.0.1", 50000)) as c:
        yield c


def test_status_identifica_a_chorus(client):
    st = client.get("/api/status").json()
    assert mcp_server.is_chorus(st)
    assert not mcp_server.is_chorus({"version": "0.2.0"})  # un VoxLocal viejo en el puerto


def test_mcp_y_api_local_solo_desde_este_equipo(fake_engine):
    from chorus import server

    with TestClient(server.app, base_url="http://localhost:8765", client=("192.168.1.50", 50000)) as c:
        h = {mcp_server.CLIENT_HEADER: "mcp"}
        assert c.post("/api/local/transcribe", json={"path": "/etc/hosts"}, headers=h).status_code == 403
        assert c.post("/api/local/persist", headers=h).status_code == 403
        r = c.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, headers={"Accept": "application/json, text/event-stream"})
        assert r.status_code == 403


def test_persist_quita_el_cierre_automatico(client):
    from chorus import server

    server.activity["idle_exit"] = 30
    assert client.post("/api/local/persist", headers={mcp_server.CLIENT_HEADER: "mcp"}).status_code == 200
    assert server.activity["idle_exit"] is None


def _rpc(client, method, params=None):
    r = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
        headers={"Accept": "application/json, text/event-stream"},
    )
    assert r.status_code == 200, r.text
    data = next(line[5:] for line in r.text.splitlines() if line.startswith("data:"))
    return json.loads(data)["result"]


def test_mcp_http_lista_las_herramientas(client):
    names = {t["name"] for t in _rpc(client, "tools/list")["tools"]}
    assert names == {"transcribe", "status"}


def test_api_local_exige_cabecera_y_origen(client, tmp_path):
    body = {"path": str(tmp_path / "x.wav")}
    assert client.post("/api/local/transcribe", json=body).status_code == 403
    r = client.post("/api/local/transcribe", json=body, headers={mcp_server.CLIENT_HEADER: "mcp", "Origin": "https://evil.example"})
    assert r.status_code == 403




def test_api_local_rechaza_ruta_relativa_o_inexistente(client, tmp_path):
    h = {mcp_server.CLIENT_HEADER: "mcp"}
    assert client.post("/api/local/transcribe", json={"path": "relativa.wav"}, headers=h).status_code == 400
    assert client.post("/api/local/transcribe", json={"path": str(tmp_path / "no.wav")}, headers=h).status_code == 400


def test_mcp_install_json_y_toml(tmp_path, monkeypatch):
    monkeypatch.setattr(mcp_install, "_home", lambda: tmp_path)
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / ".codex"))
    monkeypatch.setattr(mcp_install.shutil, "which", lambda _: None)  # sin Claude Code
    (tmp_path / ".gemini").mkdir()
    (tmp_path / ".gemini" / "settings.json").write_text(json.dumps({"theme": "x", "mcpServers": {"voxlocal": {}}}))
    (tmp_path / ".codex").mkdir()
    (tmp_path / ".codex" / "config.toml").write_text('model = "x"\n\n[mcp_servers.voxlocal]\ncommand = "old"\n\n[mcp_servers.otro]\ncommand = "y"\n')

    res = dict(mcp_install.install())
    assert res["Gemini CLI"] == "registrado" and res["Codex"] == "registrado" and res["Cursor"] == "no instalado"

    gem = json.loads((tmp_path / ".gemini" / "settings.json").read_text())
    assert gem["theme"] == "x" and "voxlocal" not in gem["mcpServers"]
    assert gem["mcpServers"]["chorus"]["command"] == sys.executable
    toml = (tmp_path / ".codex" / "config.toml").read_text()
    assert "[mcp_servers.chorus]" in toml and "[mcp_servers.voxlocal]" not in toml and "[mcp_servers.otro]" in toml and 'model = "x"' in toml
    assert (tmp_path / ".codex" / "config.toml.bak").is_file()

    assert dict(mcp_install.install())["Codex"] == "sin cambios"  # idempotente
    res = dict(mcp_install.install(remove=True))
    assert res["Codex"] == "quitado" and "chorus" not in (tmp_path / ".codex" / "config.toml").read_text()


def test_mcp_install_no_reescribe_json_ilegible(tmp_path, monkeypatch):
    monkeypatch.setattr(mcp_install, "_home", lambda: tmp_path)
    (tmp_path / ".cursor").mkdir()
    bad = tmp_path / ".cursor" / "mcp.json"
    bad.write_text('{ // comentario\n "mcpServers": {} }')
    status = mcp_install._json_apply(bad, {}, remove=False, dry=False)
    assert status.startswith("no se pudo leer") and "comentario" in bad.read_text()


def test_api_local_transcribe_por_ruta_absoluta(client, tmp_path):
    import subprocess

    from chorus import media

    wav = tmp_path / "in.wav"
    subprocess.run([media.ffmpeg_bin(), "-v", "error", "-f", "lavfi", "-i", "sine=frequency=300:duration=3", str(wav)], check=True)
    r = client.post("/api/local/transcribe", json={"path": str(wav), "language": "es"}, headers={mcp_server.CLIENT_HEADER: "mcp"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["text"].split() == ["hola", "mundo"] and d["files"]["srt"].endswith(".srt")


@pytest.mark.parametrize("toml", [
    'model = "x"\n[mcp_servers]\nchorus = { command = "uv" }\n',  # tabla en línea
    '[mcp_servers]\nchorus.command = "uv"\n',  # clave con punto
    'notes = """\n[mcp_servers.chorus]\n"""\n',  # cabecera dentro de una cadena multilínea
    'esto no es toml = = =\n',  # archivo ya inválido
])
def test_mcp_install_no_rompe_toml_dificil(tmp_path, monkeypatch, toml):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path))
    cfg = tmp_path / "config.toml"
    cfg.write_text(toml)
    status = mcp_install._codex_apply(remove=False, dry=False)
    assert status.startswith("no se pudo") or mcp_install._toml_parse(cfg.read_text()) is not None
    if status.startswith("no se pudo"):
        assert cfg.read_text() == toml  # intacto


def test_mcp_install_guarda_ajustes_del_usuario(monkeypatch):
    monkeypatch.setenv("CHORUS_PORT", "8766")
    monkeypatch.setenv("VOXLOCAL_MODEL", "ligero")  # nombre anterior: también cuenta
    env = mcp_install._entry()["env"]
    assert env["CHORUS_PORT"] == "8766" and env["CHORUS_MODEL"] == "ligero"
