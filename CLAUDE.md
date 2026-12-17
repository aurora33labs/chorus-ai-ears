# VoxLocal — notas para agentes

Transcripción local (Whisper) de video y audio en español e inglés, con resultados en streaming, dictado en vivo, interfaz web y servidor MCP.

## Si te piden instalarlo o "dejarlo corriendo"

Sigue [INSTALL.md](INSTALL.md) paso a paso. Resumen: `uv sync --no-dev` → `uv run voxlocal setup` → `uv run voxlocal doctor --json` (debe dar `"ok": true`) → `uv run voxlocal install-launcher` → abrir la app con ese acceso directo (no con `voxlocal serve` en tu sesión: se apagaría al terminar). No instales Python ni ffmpeg a mano: uv y `imageio-ffmpeg` los cubren.

## Comandos de desarrollo

```bash
uv sync                    # incluye pytest
uv run pytest -q           # tests sin modelo (motor falso)
                           # CI (.github/workflows/tests.yml) los corre en Linux, Windows y macOS
uv run voxlocal serve      # http://localhost:8765
uv run voxlocal transcribe archivo.mp4   # imprime segmentos en vivo
```

## Arquitectura

- `src/voxlocal/media.py` — ffmpeg (sistema o imageio-ffmpeg) → ndarray float32 16 kHz por pipe; `probe` sin ffprobe.
- `src/voxlocal/stt/` — `mlx_engine` (Apple Silicon, ventanas cortadas en silencios por `chunker.py`, re-procesa tramos omitidos) y `faster_engine` (generador nativo). Ambos implementan `transcribe_stream` (eventos `language`/`segment`/`progress`) y `transcribe_chunk`. `__init__.py`: carga única del modelo, `model_lock`, `iter_transcribe`, modo offline automático si el modelo está en caché (`model_cached` exige los pesos completos, no basta la carpeta).
- `src/voxlocal/stt/live.py` — `LiveSession`: lógica pura de dictado (parcial/final por pausas); probada sin red.
- `src/voxlocal/jobs.py` — cola de un worker; cada `Job` acumula eventos con `Condition` para SSE.
- `src/voxlocal/server.py` — FastAPI: `POST /api/transcribe`, `GET /api/jobs/{id}/events` (SSE, soporta Last-Event-ID), `WS /api/live`, `/api/history`, `/api/status`, `/api/files`.
- `web/` — HTML/CSS/JS sin build (ES modules en `web/js/`). UI bilingüe en `i18n.js`.
- `mcp_server.py` — tools `transcribe` y `status`.

## Convenciones

- Comentarios y textos de UI en español; UI con traducción inglesa en `web/js/i18n.js` (añade ambas claves).
- Sin paso de build en el frontend; sin dependencias JS.
- Todo debe funcionar sin red una vez descargado el modelo.
