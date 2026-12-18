# Chorus — notas para agentes

Chorus (antes VoxLocal; repo `aurora33labs/chorus-ai-ears`): los oídos de tu IA. Transcripción local (Whisper) de video y audio en español e inglés, con resultados en streaming, dictado en vivo, interfaz web y servidor MCP compartido.

## Si te piden instalarlo o "dejarlo corriendo"

Sigue [INSTALL.md](INSTALL.md) paso a paso. Resumen: `uv sync --no-dev` (con `--extra gpu` si `nvidia-smi -L` lista una GPU) → `uv run chorus setup` → `uv run chorus doctor --json` (debe dar `"ok": true`) → `uv run chorus install-launcher` → abrir la app con ese acceso directo (no con `chorus serve` en tu sesión: se apagaría al terminar). No instales Python ni ffmpeg a mano: uv y `imageio-ffmpeg` los cubren.

## Comandos de desarrollo

```bash
uv sync                    # incluye pytest; en un equipo con GPU NVIDIA: uv sync --extra gpu
                           # (un `uv sync` sin el extra desinstala cuBLAS y la app vuelve a CPU)
uv run pytest -q           # tests sin modelo (motor falso)
                           # CI (.github/workflows/tests.yml) los corre en Linux, Windows y macOS
uv run chorus serve      # http://localhost:8765
uv run chorus transcribe archivo.mp4   # imprime segmentos en vivo
```

## Arquitectura

- `src/chorus/media.py` — ffmpeg (sistema o imageio-ffmpeg) → ndarray float32 16 kHz por pipe; `probe` sin ffprobe.
- `src/chorus/stt/` — `mlx_engine` (Apple Silicon, ventanas cortadas en silencios por `chunker.py`, re-procesa tramos omitidos) y `faster_engine` (generador nativo). Ambos implementan `transcribe_stream` (eventos `language`/`segment`/`progress`) y `transcribe_chunk`. `__init__.py`: carga única del modelo, `model_lock`, `iter_transcribe`, modo offline automático si el modelo está en caché (`model_cached` exige los pesos completos, no basta la carpeta).
- `src/chorus/stt/live.py` — `LiveSession`: lógica pura de dictado (parcial/final por pausas); probada sin red.
- `src/chorus/jobs.py` — cola de un worker; cada `Job` acumula eventos con `Condition` para SSE.
- `src/chorus/server.py` — FastAPI: `POST /api/transcribe`, `GET /api/jobs/{id}/events` (SSE, soporta Last-Event-ID), `WS /api/live`, `/api/history`, `/api/status`, `/api/files`.
- `web/` — HTML/CSS/JS sin build (ES modules en `web/js/`). UI bilingüe en `i18n.js`.
- `mcp_server.py` — tools `transcribe` y `status`. La app las sirve por HTTP en `/mcp` con su propio modelo; `chorus mcp` (stdio) es un puente ligero que reenvía a la app por `POST /api/local/transcribe` (exige la cabecera `X-Chorus-Client`) y, si no está abierta, la arranca en segundo plano con `serve --idle-exit 5` (`CHORUS_IDLE_MINUTES`). Así todas las sesiones de IA comparten un modelo.
- `mcp_install.py` — `chorus mcp-install`: registra el puente en Claude Code (scope user), Claude Desktop, Codex, Gemini CLI, Cursor y Windsurf; guarda `.bak` y no reescribe archivos que no puede leer.
- `stt/cuda_libs.py` — carga cuBLAS (extra `gpu`, wheel nvidia-cublas-cu12) antes que CTranslate2; si la GPU falla, `FasterEngine` sigue en CPU y deja el motivo en `status.gpu_error`. GPU: `int8_float16` (cae a float16); CPU: núcleos físicos.
- `config.env()` — variables `CHORUS_*`; las `VOXLOCAL_*` siguen funcionando (instalaciones previas).

## Convenciones

- Comentarios y textos de UI en español; UI con traducción inglesa en `web/js/i18n.js` (añade ambas claves).
- Sin paso de build en el frontend; sin dependencias JS.
- Todo debe funcionar sin red una vez descargado el modelo.
