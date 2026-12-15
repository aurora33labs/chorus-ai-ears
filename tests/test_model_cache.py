"""model_cached: una descarga a medias no cuenta como modelo descargado."""

from voxlocal import stt

REPO = "org/modelo"


def _snapshot(tmp_path, monkeypatch):
    monkeypatch.setenv("HF_HOME", str(tmp_path))
    monkeypatch.setattr(stt, "_hf_repo", lambda: REPO)
    root = tmp_path / "hub" / "models--org--modelo"
    rev = root / "snapshots" / "abc123"
    rev.mkdir(parents=True)
    (root / "blobs").mkdir()
    (rev / "config.json").write_text("{}")
    return root, rev


def test_sin_pesos_no_esta_en_cache(tmp_path, monkeypatch):
    _snapshot(tmp_path, monkeypatch)
    assert stt.model_cached() is False


def test_blob_incompleto_no_esta_en_cache(tmp_path, monkeypatch):
    root, rev = _snapshot(tmp_path, monkeypatch)
    (rev / "model.bin").write_bytes(b"x")
    (root / "blobs" / "deadbeef.incomplete").write_bytes(b"")
    assert stt.model_cached() is False


def test_pesos_completos_estan_en_cache(tmp_path, monkeypatch):
    _, rev = _snapshot(tmp_path, monkeypatch)
    (rev / "model.bin").write_bytes(b"x")
    assert stt.model_cached() is True


def test_pesos_mlx_estan_en_cache(tmp_path, monkeypatch):
    _, rev = _snapshot(tmp_path, monkeypatch)
    (rev / "weights.npz").write_bytes(b"x")
    assert stt.model_cached() is True
