#!/usr/bin/env bash
# Instalador de Chorus para macOS y Linux.
#   curl -LsSf https://raw.githubusercontent.com/aurora33labs/chorus-ai-ears/main/scripts/install.sh | bash
# Opciones (variables de entorno): CHORUS_DIR (carpeta destino), CHORUS_REPO (URL git),
# CHORUS_MODEL (rapido | preciso | ligero), CHORUS_NO_START=1 (no abrir al terminar).
# Los nombres anteriores VOXLOCAL_* también funcionan.
set -euo pipefail

REPO="${CHORUS_REPO:-${VOXLOCAL_REPO:-https://github.com/aurora33labs/chorus-ai-ears.git}}"
DIR="${CHORUS_DIR:-${VOXLOCAL_DIR:-$HOME/Chorus}}"
MODEL="${CHORUS_MODEL:-${VOXLOCAL_MODEL:-}}"
NO_START="${CHORUS_NO_START:-${VOXLOCAL_NO_START:-}}"

say() { printf '\n\033[1m→ %s\033[0m\n' "$*"; }

# Si se ejecuta desde dentro del repo, instala ahí mismo
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"
if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/../pyproject.toml" ] && grep -Eq 'name = "(chorus-ai-ears|voxlocal)"' "$SCRIPT_DIR/../pyproject.toml"; then
  DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
fi

if ! command -v uv >/dev/null 2>&1; then
  say "Instalando uv (gestor de Python)…"
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
fi

if [ ! -f "$DIR/pyproject.toml" ]; then
  say "Descargando Chorus en $DIR…"
  if command -v git >/dev/null 2>&1; then
    git clone --depth 1 "$REPO" "$DIR"
  else
    mkdir -p "$DIR"
    curl -L "${REPO%.git}/archive/refs/heads/main.tar.gz" | tar -xz --strip-components=1 -C "$DIR"
  fi
fi
cd "$DIR"

say "Instalando dependencias (Python 3.12 incluido)…"
EXTRAS=()
if [ "$(uname -s)" != "Darwin" ] && command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi -L >/dev/null 2>&1; then
  say "GPU NVIDIA detectada: se instalan sus librerías CUDA (~550 MB, unas 10 veces más rápido)…"
  EXTRAS=(--extra gpu)
fi
uv sync --no-dev ${EXTRAS[@]+"${EXTRAS[@]}"}

ARGS=()
[ -n "$MODEL" ] && ARGS=(--model "$MODEL")

say "Descargando el modelo de Whisper (solo la primera vez)…"
uv run chorus ${ARGS[@]+"${ARGS[@]}"} setup

say "Verificando…"
uv run chorus ${ARGS[@]+"${ARGS[@]}"} doctor || true

say "Creando acceso directo en el Escritorio…"
uv run chorus ${ARGS[@]+"${ARGS[@]}"} install-launcher

if [ -z "$NO_START" ]; then
  say "Abriendo Chorus en el navegador (Ctrl+C para cerrar)…"
  exec uv run chorus ${ARGS[@]+"${ARGS[@]}"} serve --open
fi
