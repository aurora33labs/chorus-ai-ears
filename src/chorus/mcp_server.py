"""Servidor MCP de Chorus: herramientas `transcribe` y `status` para agentes de IA, 100% local.

Dos formas de usarlo, con el mismo modelo compartido:
- HTTP: la app abierta lo sirve en http://127.0.0.1:8765/mcp (clientes que aceptan MCP por HTTP).
- stdio: `chorus mcp` es un puente ligero hacia la app. Si la app no está abierta, la arranca en
  segundo plano (se cierra sola tras 5 minutos sin uso; CHORUS_IDLE_MINUTES lo cambia). Así varias sesiones de IA no cargan cada una
  su propia copia del modelo. Si no logra arrancarla, transcribe en su propio proceso.

Registro en todas las apps de IA instaladas: `chorus mcp-install`.
"""

import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from . import config

# Si la transcripción es más larga, solo se devuelve el texto y las rutas (el JSON completo queda en disco)
MAX_INLINE_SEGMENTS = 60


def idle_minutes() -> float:
    """Minutos sin uso tras los que se cierra una app que arrancó el puente MCP (nunca la que abre
    el usuario). Corto a propósito: libera ~2 GB de RAM y ~1.3 GB de VRAM; volver a cargar el
    modelo cuesta ~2 s con GPU y ~5 s en CPU. CHORUS_IDLE_MINUTES lo cambia."""
    try:
        return max(1.0, float(config.env("IDLE_MINUTES", "5")))
    except ValueError:
        return 5.0

# Cabecera que exige la API local de transcripción por ruta: un navegador no puede enviarla a otra web
CLIENT_HEADER = "X-Chorus-Client"

server = MCPServer(
    name="chorus",
    instructions=(
        "Chorus: transcripción 100% local (Whisper) de audio y video en español e inglés. "
        "Usa `transcribe` con rutas absolutas (mp4, mov, mkv, webm, opus de WhatsApp, m4a, mp3, wav…). "
        "Devuelve el texto y rutas a .txt/.srt/.vtt/.md/.json (el .srt sirve como subtítulos); "
        "usa word_timestamps=True para subtítulos animados palabra por palabra."
    ),
)


# ---------- backends: en este proceso o en la app abierta ----------

# Llamadas locales sin proxy: con HTTP_PROXY definido (VPN, redes de empresa) urllib mandaría
# hasta 127.0.0.1 por el proxy y nunca encontraría la app
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
API_VERSION = 1  # sube si cambia /api/local/*; el puente no usa apps con una versión menor

_lock = threading.Lock()
active_calls = 0  # transcripciones MCP en curso en este proceso (la app no se apaga mientras haya)


class LocalBackend:
    """Carga el modelo en este proceso (lo usa la app; y el puente stdio si no hay app)."""

    def transcribe(self, path: str, language: str | None, word_timestamps: bool) -> dict:
        from . import stt

        return stt.transcribe_file(path, language, word_timestamps)

    def status(self) -> dict:
        from . import stt

        return stt.info()


class AppUnavailable(RuntimeError):
    """La app no respondió o no es una versión de Chorus con esta API: usar otro backend."""


class AppBackend:
    """Envía el trabajo a la app abierta en este equipo (un solo modelo para todas las sesiones)."""

    def __init__(self, base: str):
        self.base = base

    def _call(self, method: str, path: str, body: dict | None = None, timeout: float | None = None) -> dict:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        req.add_header(CLIENT_HEADER, "mcp")
        try:
            with _opener.open(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (404, 405):
                raise AppUnavailable(f"La app en {self.base} no tiene {path}") from None
            try:
                detail = json.loads(e.read()).get("detail")
            except Exception:  # noqa: BLE001
                detail = None
            raise RuntimeError(detail or f"La app respondió {e.code}") from None
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            raise AppUnavailable(str(e)) from None

    def transcribe(self, path: str, language: str | None, word_timestamps: bool) -> dict:
        body = {"path": path, "language": language, "word_timestamps": word_timestamps}
        return self._call("POST", "/api/local/transcribe", body)

    def status(self) -> dict:
        return self._call("GET", "/api/status", timeout=5)["model"]


_in_app = False  # True dentro de la app: las herramientas usan su propio modelo
_local: LocalBackend | None = None
_spawned: subprocess.Popen | None = None


def _base_url() -> str:
    host = "127.0.0.1" if config.HOST in ("0.0.0.0", "::", "") else config.HOST
    return f"http://{host}:{config.PORT}"


def app_status(base: str, timeout: float = 1.5) -> dict | None:
    """/api/status de lo que responda en `base`, o None si nada responde."""
    try:
        with _opener.open(base + "/api/status", timeout=timeout) as r:
            data = json.loads(r.read())
            return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        return None


def is_chorus(status: dict | None) -> bool:
    """Una app de Chorus con esta API (no VoxLocal ni otra app que use el puerto)."""
    return bool(status) and status.get("app") == "chorus" and int(status.get("api") or 0) >= API_VERSION


def _port_busy() -> bool:
    host = "127.0.0.1" if config.HOST in ("0.0.0.0", "::", "") else config.HOST
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, config.PORT)) == 0


def _start_app() -> subprocess.Popen:
    """Arranca la app en segundo plano, desligada de este proceso (sigue viva si el agente cierra).
    Hereda el entorno, así que respeta CHORUS_PORT, CHORUS_MODEL, etc. del registro MCP."""
    log = config.OUTPUT_DIR.parent / ".chorus-mcp.log"
    kwargs: dict = {"cwd": str(config.ROOT), "stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL}
    try:
        big = log.is_file() and log.stat().st_size > 1_000_000
        kwargs["stderr"] = open(log, "wb" if big else "ab")  # noqa: SIM115 — lo hereda el proceso hijo
    except OSError:
        kwargs["stderr"] = subprocess.DEVNULL
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    else:
        kwargs["start_new_session"] = True
    cmd = [sys.executable, "-m", "chorus.cli", "serve", "--idle-exit", f"{idle_minutes():g}"]
    return subprocess.Popen(cmd, env={**os.environ, "PYTHONUNBUFFERED": "1"}, **kwargs)


def _local_backend() -> LocalBackend:
    global _local
    _local = _local or LocalBackend()
    return _local


def _get_backend() -> LocalBackend | AppBackend:
    """Dentro de la app: su modelo. En el puente: la app abierta; si no hay, la arranca y espera
    mientras arranca; si el puerto lo ocupa otra cosa o no logra arrancarla, modelo propio.
    Se decide en cada llamada, así que una app que termina de arrancar tarde se aprovecha después."""
    global _spawned
    if _in_app:
        return _local_backend()
    base = _base_url()
    if is_chorus(app_status(base)):
        return AppBackend(base)
    if _port_busy() or os.environ.get("CHORUS_MCP_NO_AUTOSTART") == "1":
        return _local_backend()  # otra app (o un VoxLocal viejo) usa el puerto: no esperar en vano
    with _lock:
        if _spawned is None or _spawned.poll() is not None:
            try:
                _spawned = _start_app()
            except OSError:
                return _local_backend()
        proc = _spawned
    # Arranque en frío (antivirus, disco lento): esperar mientras el proceso viva. Si termina,
    # quizá otro agente arrancó la app al mismo tiempo y ganó el puerto: un margen para verla.
    deadline, grace = time.time() + 180, None
    while time.time() < deadline:
        if is_chorus(app_status(base)):
            return AppBackend(base)
        if proc.poll() is not None:
            grace = grace or time.time() + 20
            if time.time() > grace:
                break
        time.sleep(0.5)
    return _local_backend()


def _transcribe(path: str, language: str | None, word_timestamps: bool) -> dict:
    backend = _get_backend()
    try:
        return run_transcription(backend, path, language, word_timestamps)
    except AppUnavailable:
        # La app se cerró o no es compatible: un intento más eligiendo de nuevo
        return run_transcription(_get_backend(), path, language, word_timestamps)


def run_transcription(backend, path: str, language: str | None, word_timestamps: bool) -> dict:
    """Valida la entrada, transcribe y recorta la respuesta para no saturar el contexto del agente."""
    p = Path(path).expanduser()
    if not p.is_absolute():
        raise ValueError("Usa una ruta absoluta al archivo.")
    if not p.is_file():
        raise FileNotFoundError(f"No existe el archivo: {p}")
    language = (language or "").strip().lower() or None
    if language == "auto":
        language = None
    global active_calls
    with _lock:
        active_calls += 1
    try:
        result = backend.transcribe(str(p.resolve()), language, bool(word_timestamps))
    finally:
        with _lock:
            active_calls -= 1
    if len(result.get("segments") or []) > MAX_INLINE_SEGMENTS:
        result.pop("segments")
        result["note"] = "Segmentos omitidos por longitud; están en files.json."
    return result


# ---------- herramientas ----------


@server.tool()
def transcribe(path: str, language: str | None = None, word_timestamps: bool = False) -> str:
    """Transcribe un archivo local de audio o video, sin internet.

    Args:
        path: Ruta absoluta al archivo.
        language: "es" o "en". Vacío = autodetectar.
        word_timestamps: Incluir tiempos por palabra (útil para subtítulos animados).

    Devuelve JSON con el texto, idioma, duración, rutas a .txt/.srt/.vtt/.md/.json y, si es corta, los segmentos.
    """
    return json.dumps(_transcribe(path, language, word_timestamps), ensure_ascii=False)


@server.tool()
def status() -> str:
    """Estado del motor de transcripción (modelo, dispositivo, si está descargado)."""
    try:
        return json.dumps(_get_backend().status(), ensure_ascii=False)
    except AppUnavailable:
        return json.dumps(_get_backend().status(), ensure_ascii=False)


def run():
    """`chorus mcp`: puente stdio. mcp 2.x reclama el fd 1 y desvía prints de librerías."""
    server.run("stdio")


def use_local_backend():
    """La app sirve las herramientas con el modelo de su propio proceso."""
    global _in_app
    _in_app = True
