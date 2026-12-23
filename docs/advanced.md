# Chorus in detail

<p align="center"><b>English</b> · <a href="advanced.es.md">Español</a></p>

MCP, engine, settings and development. To install and use it, see the [README](../README.md).

## MCP

**One model for every session.** All your AI sessions talk to the same Chorus app, so the model is loaded once (not once per chat). If the app is closed, the first request starts it in the background, and it closes itself after 5 minutes without use (`CHORUS_IDLE_MINUTES` changes it). Loading it again takes about 2 seconds with a GPU. Apps that speak MCP over HTTP can also connect straight to `http://127.0.0.1:8765/mcp` while the app is open. Everything stays on your computer: the server only accepts local connections.

To undo it: `uv run chorus mcp-install --remove`. To see what it would change: `--dry-run`.

## How it works

- **Engine:** Whisper *large-v3-turbo*: [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) on Apple Silicon and [faster-whisper](https://github.com/SYSTRAN/faster-whisper) on Windows, Linux and Intel Macs (NVIDIA GPU when there is one, CPU otherwise).
- **Files:** ffmpeg (bundled) decodes the audio into memory and splits it into windows of up to 28 s cut at silences (the first one up to 12 s, so text shows up fast). Each window is transcribed and its segments are sent to the browser with Server-Sent Events. If Whisper skips the end of a window (for example when the language changes), that stretch is processed again on its own. With faster-whisper the segments come straight from its generator.
- **Live:** the browser sends PCM audio over a WebSocket (AudioWorklet). The server re-transcribes the current sentence about once per second (provisional text) and fixes it after a 0.7 s pause or at 12 s.
- **Offline:** once the model is downloaded, the app makes no network connections.

## Settings (environment variables)

| Variable | Default | |
|---|---|---|
| `CHORUS_MODEL` | `rapido` | `rapido` (large-v3-turbo, ~1.6 GB), `preciso` (large-v3, ~3 GB), `ligero` (small, ~480 MB) |
| `CHORUS_OUTPUT_DIR` | `./outputs` | Where transcripts are saved |
| `CHORUS_PORT` / `CHORUS_HOST` | `8765` / `127.0.0.1` | Web server (local only) |
| `CHORUS_STT_ENGINE` | auto | `mlx` or `faster` |
| `CHORUS_DEVICE` | auto | `cpu` to skip the NVIDIA GPU (the GPU needs `uv sync --extra gpu`) |
| `CHORUS_STT_MODEL_MLX` / `_FASTER` | — | Exact repo/model (overrides the profile) |
| `CHORUS_MCP_NO_AUTOSTART` | — | `1` so the MCP bridge never starts the app in the background (it transcribes in its own process instead) |
| `CHORUS_IDLE_MINUTES` | `5` | Minutes without use before an app started by the MCP closes itself (one you open yourself never does) |

Chorus used to be called VoxLocal: the old `VOXLOCAL_*` variables still work.

## For developers

```bash
git clone https://github.com/aurora33labs/chorus-ai-ears.git && cd chorus-ai-ears
uv sync                  # includes pytest
uv sync --extra gpu      # same, with an NVIDIA GPU (plain uv sync removes the CUDA library)
uv run pytest -q         # tests with a fake engine, no model needed
uv run chorus serve    # http://localhost:8765
```

```
src/chorus/
  media.py         ffmpeg → audio in memory
  stt/             engines (mlx, faster), chunker, live dictation, model loading
  jobs.py          queue + events for SSE
  server.py        FastAPI (SSE, WebSocket, history)
  cli.py           serve | transcribe | setup | doctor | install-launcher | mcp | mcp-install
  doctor.py        installation check
  launcher.py      desktop shortcut
  mcp_server.py    MCP server (HTTP in the app, stdio bridge to the app)
  mcp_install.py   registers the MCP in the AI apps
web/               interface (HTML/CSS/JS, no build step)
scripts/           installers (sh / ps1)
tests/             pytest (no model)
.github/workflows/ CI: the tests on Linux, Windows and macOS (Apple Silicon)
```

Native app (its own window instead of the browser): see [docs/NATIVE.md](NATIVE.md).
