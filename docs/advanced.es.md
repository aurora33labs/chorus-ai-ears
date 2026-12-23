# Chorus a detalle

<p align="center"><a href="advanced.md">English</a> · <b>Español</b></p>

MCP, motor, configuración y desarrollo. Para instalarlo y usarlo, ve el [README](../README.es.md).

## MCP

**Un modelo para todas las sesiones.** Todas tus sesiones de IA hablan con la misma app de Chorus, así que el modelo se carga una vez (no una por chat). Si la app está cerrada, la primera petición la arranca en segundo plano y se cierra sola tras 5 minutos sin uso (`CHORUS_IDLE_MINUTES` lo cambia). Volver a cargarla tarda unos 2 segundos con GPU. Las apps que hablan MCP por HTTP también pueden conectarse directo a `http://127.0.0.1:8765/mcp` mientras la app está abierta. Todo se queda en tu computadora: el servidor solo acepta conexiones locales.

Para deshacerlo: `uv run chorus mcp-install --remove`. Para ver qué cambiaría: `--dry-run`.

## Cómo funciona

- **Motor:** Whisper *large-v3-turbo*: [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) en Apple Silicon y [faster-whisper](https://github.com/SYSTRAN/faster-whisper) en Windows, Linux y Mac Intel (GPU NVIDIA si hay, si no CPU).
- **Archivos:** ffmpeg (incluido) decodifica a memoria; el audio se divide en ventanas de ≤28 s cortadas en silencios (la primera de ≤12 s para que el texto aparezca rápido). Cada ventana se transcribe y sus segmentos se envían al navegador por Server-Sent Events. Si Whisper omite el final de una ventana (p. ej. un cambio de idioma), ese tramo se vuelve a procesar aislado. Con faster-whisper los segmentos salen directamente de su generador.
- **En vivo:** el navegador envía audio PCM por WebSocket (AudioWorklet). El servidor re-transcribe la frase en curso ~1 vez por segundo (texto provisional) y la fija al detectar una pausa de 0.7 s o a los 12 s.
- **Sin conexión:** una vez descargado el modelo, la app no hace ninguna conexión de red.

## Configuración (variables de entorno)

| Variable | Default | |
|---|---|---|
| `CHORUS_MODEL` | `rapido` | `rapido` (large-v3-turbo, ~1.6 GB), `preciso` (large-v3, ~3 GB), `ligero` (small, ~480 MB) |
| `CHORUS_OUTPUT_DIR` | `./outputs` | Dónde se guardan las transcripciones |
| `CHORUS_PORT` / `CHORUS_HOST` | `8765` / `127.0.0.1` | Servidor web (solo local) |
| `CHORUS_STT_ENGINE` | auto | `mlx` o `faster` |
| `CHORUS_DEVICE` | auto | `cpu` para no usar la GPU NVIDIA (la GPU necesita `uv sync --extra gpu`) |
| `CHORUS_STT_MODEL_MLX` / `_FASTER` | — | Repo/modelo exacto (sobrescribe el perfil) |
| `CHORUS_MCP_NO_AUTOSTART` | — | `1` para que el puente MCP nunca arranque la app en segundo plano (transcribe en su propio proceso) |
| `CHORUS_IDLE_MINUTES` | `5` | Minutos sin uso tras los que se cierra una app que arrancó el MCP (la que abres tú nunca se cierra sola) |

Chorus antes se llamaba VoxLocal: las variables `VOXLOCAL_*` siguen funcionando.

## Para desarrolladores

```bash
git clone https://github.com/aurora33labs/chorus-ai-ears.git && cd chorus-ai-ears
uv sync                  # incluye pytest
uv sync --extra gpu      # igual, con GPU NVIDIA (un uv sync sin el extra quita la librería CUDA)
uv run pytest -q         # pruebas con un motor falso, sin modelo
uv run chorus serve    # http://localhost:8765
```

```
src/chorus/
  media.py         ffmpeg → audio en memoria
  stt/             motores (mlx, faster), chunker, live (dictado), carga del modelo
  jobs.py          cola + eventos para SSE
  server.py        FastAPI (SSE, WebSocket, historial)
  cli.py           serve | transcribe | setup | doctor | install-launcher | mcp | mcp-install
  doctor.py        verificación de la instalación
  launcher.py      acceso directo en el Escritorio
  mcp_server.py    servidor MCP (HTTP en la app, puente stdio hacia la app)
  mcp_install.py   registra el MCP en las apps de IA
web/               interfaz (HTML/CSS/JS sin build)
scripts/           instaladores (sh / ps1)
tests/             pytest (sin modelo)
.github/workflows/ CI: las pruebas en Linux, Windows y macOS (Apple Silicon)
```

App nativa (ventana propia en vez del navegador): ver [docs/NATIVE.md](NATIVE.md).
