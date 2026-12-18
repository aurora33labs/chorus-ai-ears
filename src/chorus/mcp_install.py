"""`chorus mcp-install`: registra el servidor MCP de Chorus en las apps de IA instaladas en este equipo
(para todas sus sesiones, no solo una carpeta). Solo toca las apps que encuentra; antes de cambiar un
archivo de configuración guarda una copia (.bak) y nunca reescribe uno que no puede leer.

Todas usan el puente stdio (`python -m chorus.cli mcp`) con la ruta absoluta al Python del proyecto:
no depende de que `uv` esté en el PATH de la app (en macOS las apps de escritorio no ven el de la terminal).
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

NAME = "chorus"
OLD_NAMES = ("voxlocal",)  # nombre anterior de la app: se quita al registrar
TOOL_TIMEOUT_S = 3600  # un video largo en CPU puede tardar varios minutos


# Ajustes del usuario que el puente y la app que arranca deben respetar: las apps de IA (sobre todo
# las de escritorio en macOS) no heredan las variables de la terminal, así que van en el registro
_SETTINGS = ("PORT", "HOST", "MODEL", "IDLE_MINUTES", "OUTPUT_DIR", "DEVICE", "STT_ENGINE", "STT_MODEL_MLX", "STT_MODEL_FASTER")


def _settings_env() -> dict:
    from . import config

    env = {}
    for key in _SETTINGS:
        value = config.env(key)
        if value:
            env[f"CHORUS_{key}"] = value
    return env


def _entry() -> dict:
    e = {"command": sys.executable, "args": ["-m", "chorus.cli", "mcp"]}
    env = _settings_env()
    if env:
        e["env"] = env
    return e


def _done(remove: bool, dry: bool) -> str:
    if dry:
        return "se quitaría" if remove else "se registraría"
    return "quitado" if remove else "registrado"


def _home() -> Path:
    return Path.home()


# ---------- archivos JSON con "mcpServers" (Claude Desktop, Gemini CLI, Cursor, Windsurf) ----------


def _json_targets() -> list[tuple[str, Path, dict]]:
    home = _home()
    out: list[tuple[str, Path, dict]] = []
    if sys.platform == "darwin":
        desktop = [home / "Library" / "Application Support" / "Claude"]
    elif sys.platform == "win32":
        appdata = Path(os.environ.get("APPDATA", home / "AppData" / "Roaming"))
        local = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
        # La versión de Microsoft Store guarda su configuración en una carpeta virtualizada
        desktop = [appdata / "Claude", *sorted(local.glob("Packages/Claude_*/LocalCache/Roaming/Claude"))]
    else:
        desktop = [Path(os.environ.get("XDG_CONFIG_HOME", home / ".config")) / "Claude"]
    for d in desktop:
        out.append(("Claude Desktop", d / "claude_desktop_config.json", {}))
    out.append(("Gemini CLI", home / ".gemini" / "settings.json", {"timeout": TOOL_TIMEOUT_S * 1000}))
    out.append(("Cursor", home / ".cursor" / "mcp.json", {}))
    out.append(("Windsurf", home / ".codeium" / "windsurf" / "mcp_config.json", {}))
    return out


def _backup(path: Path) -> None:
    if path.is_file():
        shutil.copy2(path, path.with_name(path.name + ".bak"))


def _json_apply(path: Path, extra: dict, remove: bool, dry: bool) -> str:
    if not path.parent.is_dir():
        return "no instalado"
    data: dict = {}
    if path.is_file() and path.read_text(encoding="utf-8").strip():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            return f"no se pudo leer {path} (¿tiene comentarios?): agrégalo a mano"
        if not isinstance(data, dict):
            return f"formato inesperado en {path}: agrégalo a mano"
    servers = data.get("mcpServers") if isinstance(data.get("mcpServers"), dict) else {}
    before = json.dumps(servers, sort_keys=True)
    for old in (*OLD_NAMES, *((NAME,) if remove else ())):
        servers.pop(old, None)
    if not remove:
        servers[NAME] = {**_entry(), **extra}
    if json.dumps(servers, sort_keys=True) == before:
        return "sin cambios"
    if not dry:
        _backup(path)
        data["mcpServers"] = servers
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return _done(remove, dry)


# ---------- Codex (TOML) ----------


def _toml_without(text: str, names: tuple[str, ...]) -> str:
    """Quita las tablas [mcp_servers.<name>] (y sus subtablas) sin tocar el resto del archivo."""
    out, skip = [], False
    for line in text.splitlines(keepends=True):
        m = re.match(r"\s*\[\[?\s*([^\]]+?)\s*\]\]?\s*(#.*)?$", line)
        if m:
            key = m.group(1).replace('"', "").replace("'", "")
            skip = any(key == f"mcp_servers.{n}" or key.startswith(f"mcp_servers.{n}.") for n in names)
        if not skip:
            out.append(line)
    return "".join(out)


def _toml_parse(text: str) -> dict | None:
    try:
        import tomllib  # Python 3.11+
    except ImportError:  # pragma: no cover — uv instala 3.12
        return {}
    try:
        return tomllib.loads(text)
    except ValueError:
        return None


def _codex_apply(remove: bool, dry: bool) -> str:
    home = Path(os.environ.get("CODEX_HOME", _home() / ".codex"))
    if not home.is_dir():
        return "no instalado"
    path = home / "config.toml"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    manual = f"no se pudo editar {path} con seguridad: agrégalo a mano"
    if _toml_parse(text) is None:
        return manual
    new = _toml_without(text, (NAME, *OLD_NAMES))
    stripped = _toml_parse(new)
    # Formas que no se pueden quitar por tablas (tabla en línea, claves con punto, cadenas multilínea):
    # mejor no tocar el archivo que dejar a Codex sin poder arrancar
    if stripped is None or any(n in (stripped.get("mcp_servers") or {}) for n in (NAME, *OLD_NAMES)):
        return manual
    if not remove:
        e = _entry()
        new = new.rstrip("\n") + ("\n\n" if new.strip() else "")
        new += (
            f"[mcp_servers.{NAME}]\n"
            f"command = {json.dumps(e['command'])}\n"
            f"args = {json.dumps(e['args'])}\n"
            f"startup_timeout_sec = 60\n"
            f"tool_timeout_sec = {TOOL_TIMEOUT_S}\n"
        )
        if e.get("env"):
            pairs = ", ".join(f"{k} = {json.dumps(v)}" for k, v in e["env"].items())
            new += f"env = {{ {pairs} }}\n"
        if _toml_parse(new) is None:
            return manual
    if new == text:
        return "sin cambios"
    if not dry:
        _backup(path)
        path.write_text(new, encoding="utf-8")
    return _done(remove, dry)


# ---------- Claude Code (su propia CLI) ----------


def _claude_code_apply(remove: bool, dry: bool) -> str:
    claude = shutil.which("claude")
    if not claude:
        return "no instalado"
    if dry:
        return _done(remove, dry)

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run([claude, "mcp", *args], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)

    try:
        for old in OLD_NAMES:
            run("remove", "--scope", "user", old)
        if remove:
            run("remove", "--scope", "user", NAME)
            return "quitado"
        e = _entry()
        env_args = [a for k, v in (e.get("env") or {}).items() for a in ("-e", f"{k}={v}")]
        add = ["add", "--scope", "user", *env_args, NAME, "--", e["command"], *e["args"]]
        r = run(*add)
        if r.returncode != 0 and "already exists" in (r.stderr + r.stdout).lower():
            # Ya estaba registrado (quizá con otra ruta): se reemplaza
            run("remove", "--scope", "user", NAME)
            r = run(*add)
        return "registrado" if r.returncode == 0 else f"error: {(r.stderr or r.stdout).strip()[:200]}"
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"error: {e}"


def _safe(fn, *args) -> str:
    """Un fallo en una app (permisos, disco) no impide registrar las demás."""
    try:
        return fn(*args)
    except Exception as e:  # noqa: BLE001
        return f"error: {e}"


def install(remove: bool = False, dry_run: bool = False) -> list[tuple[str, str]]:
    results: list[tuple[str, str]] = [("Claude Code", _safe(_claude_code_apply, remove, dry_run))]
    for label, path, extra in _json_targets():
        status = _safe(_json_apply, path, extra, remove, dry_run)
        # La ruta Store de Claude Desktop solo cuenta si existe
        if status == "no instalado" and any(lbl == label for lbl, _ in results):
            continue
        results.append((label, status))
    results.append(("Codex", _safe(_codex_apply, remove, dry_run)))
    return results


def main(remove: bool = False, dry_run: bool = False) -> int:
    results = install(remove, dry_run)
    width = max(len(label) for label, _ in results)
    ok = True
    for label, status in results:
        mark = "✓" if status in ("registrado", "quitado", "sin cambios", "se registraría", "se quitaría") else "·"
        if status.startswith(("error", "no se pudo", "formato")):
            mark, ok = "✗", False
        print(f"  {mark} {label.ljust(width)}  {status}")
    if not remove and not dry_run:
        print("\nReinicia las apps de IA que tenías abiertas para que vean la herramienta `chorus`.")
        print("Todas comparten un solo modelo: usan la app abierta, o la arrancan en segundo plano.")
    return 0 if ok else 1
