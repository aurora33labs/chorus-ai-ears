![VoxLocal: video and audio to text, 100% on your computer](docs/img/voxlocal-hero.jpg)

<p align="center"><b>English</b> · <a href="README.es.md">Español</a></p>

# VoxLocal

[![tests](https://github.com/aurora33labs/voxlocal/actions/workflows/tests.yml/badge.svg)](https://github.com/aurora33labs/voxlocal/actions/workflows/tests.yml)

Transcribe **video and audio in English and Spanish, entirely on your computer**. Drop a file and it starts playing right away while the text writes itself as it is processed, with live subtitles over the video. You can also dictate from your microphone. Nothing is uploaded anywhere: no cloud, no account, no API keys.

![VoxLocal transcribing a video: player with subtitles and the transcript synced to it](docs/img/voxlocal-app.jpg)

- **Streaming:** the first words show up about a second after you drop the file. On an M-series Mac it runs at 10–25× real time.
- **Video first:** player with live subtitles, click a line to jump there, word-by-word highlight and search.
- **Live dictation:** provisional text while you talk, fixed when you pause, automatic paragraphs.
- **Export:** SRT, VTT, TXT, Markdown and JSON (with segment and word timings). Everything is kept in your history.
- **English, Spanish or automatic detection**, including videos that mix both.
- **Works with AI agents:** an MCP server lets Claude (or any MCP client) transcribe your local files.
- **Windows, macOS and Linux.** Uses your GPU when it can: Apple Silicon or NVIDIA.

## Install it with a prompt

The easiest way: ask an AI agent to install it for you. Copy this prompt and paste it into one of the apps below:

```text
Install VoxLocal on my computer by following https://github.com/aurora33labs/voxlocal/blob/main/INSTALL.md step by step. Run the commands yourself, tell me in plain words what each step does, and only stop if something needs my password or my approval. When it's done, open the app and tell me how to open it next time.
```

It takes 5–10 minutes, most of it downloading the speech model (~1.6 GB). You end up with a **VoxLocal** icon on your desktop.

> **Where to paste it:** in an AI app that can run commands on your computer.
>
> - **Claude:** the Claude desktop app in Code mode, or [Claude Code](https://claude.com/claude-code) in the terminal.
> - **ChatGPT:** the ChatGPT desktop app with its coding agent (Codex), or the Codex CLI.
> - **Gemini:** [Gemini CLI](https://github.com/google-gemini/gemini-cli).
>
> It does **not** work in a browser chat (claude.ai, chatgpt.com, gemini.google.com) or on your phone: those can't install programs on your computer. The prompt is written for any agent that can run commands; so far we have tried it with Claude Code. If you use another one, [tell us how it went](https://github.com/aurora33labs/voxlocal/issues).

## Install it with one command

macOS / Linux:

```bash
curl -LsSf https://raw.githubusercontent.com/aurora33labs/voxlocal/main/scripts/install.sh | bash
```

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/aurora33labs/voxlocal/main/scripts/install.ps1 | iex"
```

The script installs [uv](https://docs.astral.sh/uv/) (which brings its own Python), downloads VoxLocal to `~/VoxLocal`, downloads the model, creates the desktop shortcut and opens the app. You don't need to install Python or ffmpeg. Step by step and troubleshooting: [INSTALL.md](INSTALL.md).

## Use it

Double-click **VoxLocal** on your desktop. The app opens in your browser at `http://localhost:8765`; keep its terminal window open while you use it.

- **File:** drag in a video or audio file (MP4, MOV, MKV, WEBM, MP3, M4A, WAV, OPUS…). When it finishes, use **Copy** or **Export**.
- **Live:** press *Start dictating* and allow the microphone.

From the terminal, inside the `VoxLocal` folder:

```bash
uv run voxlocal serve --open                    # web app at http://localhost:8765
uv run voxlocal transcribe video.mp4 memo.opus  # prints the text as it is transcribed
uv run voxlocal transcribe class.mov -l en -w   # fixed language + word timings
uv run voxlocal doctor                          # check the installation
uv run voxlocal --model ligero serve            # for modest computers (rapido | preciso | ligero)
```

Files are saved in `outputs/` as `.txt`, `.srt`, `.vtt`, `.md` and `.json`.

### Connect it to Claude (MCP)

```bash
claude mcp add voxlocal -- uv --directory ~/VoxLocal run voxlocal mcp
```

| Tool | What it does |
|---|---|
| `transcribe(path, language?, word_timestamps?)` | Transcribes a local file. Returns the text, language, duration and paths to the txt/srt/vtt/md/json files. |
| `status()` | Engine, model and device. |

## How it works

![How VoxLocal works: your file, ffmpeg, Whisper on your computer and the exported files](docs/img/voxlocal-how-it-works.png)

- **Engine:** Whisper *large-v3-turbo*: [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) on Apple Silicon and [faster-whisper](https://github.com/SYSTRAN/faster-whisper) on Windows, Linux and Intel Macs (NVIDIA GPU when there is one, CPU otherwise).
- **Files:** ffmpeg (bundled) decodes the audio into memory and splits it into windows of up to 28 s cut at silences (the first one up to 12 s, so text shows up fast). Each window is transcribed and its segments are sent to the browser with Server-Sent Events. If Whisper skips the end of a window (for example when the language changes), that stretch is processed again on its own. With faster-whisper the segments come straight from its generator.
- **Live:** the browser sends PCM audio over a WebSocket (AudioWorklet). The server re-transcribes the current sentence about once per second (provisional text) and fixes it after a 0.7 s pause or at 12 s.
- **Offline:** once the model is downloaded, the app makes no network connections.

## Settings (environment variables)

| Variable | Default | |
|---|---|---|
| `VOXLOCAL_MODEL` | `rapido` | `rapido` (large-v3-turbo, ~1.6 GB), `preciso` (large-v3, ~3 GB), `ligero` (small, ~480 MB) |
| `VOXLOCAL_OUTPUT_DIR` | `./outputs` | Where transcripts are saved |
| `VOXLOCAL_PORT` / `VOXLOCAL_HOST` | `8765` / `127.0.0.1` | Web server (local only) |
| `VOXLOCAL_STT_ENGINE` | auto | `mlx` or `faster` |
| `VOXLOCAL_DEVICE` | auto | `cpu` to skip the NVIDIA GPU |
| `VOXLOCAL_STT_MODEL_MLX` / `_FASTER` | — | Exact repo/model (overrides the profile) |

## For developers

```bash
git clone https://github.com/aurora33labs/voxlocal.git && cd voxlocal
uv sync                  # includes pytest
uv run pytest -q         # tests with a fake engine, no model needed
uv run voxlocal serve    # http://localhost:8765
```

```
src/voxlocal/
  media.py         ffmpeg → audio in memory
  stt/             engines (mlx, faster), chunker, live dictation, model loading
  jobs.py          queue + events for SSE
  server.py        FastAPI (SSE, WebSocket, history)
  cli.py           serve | transcribe | setup | doctor | install-launcher | mcp
  doctor.py        installation check
  launcher.py      desktop shortcut
  mcp_server.py    MCP server
web/               interface (HTML/CSS/JS, no build step)
scripts/           installers (sh / ps1)
tests/             pytest (no model)
.github/workflows/ CI: the tests on Linux, Windows and macOS (Apple Silicon)
```

Native app (its own window instead of the browser): see [docs/NATIVE.md](docs/NATIVE.md).

## License

[GNU AGPL-3.0](LICENSE) © Aurora33 Labs.

You can use, study, modify and share VoxLocal freely. If you distribute a modified version **or offer it as a service over a network** (for example, a transcription website), you must publish its full source code under the same AGPL-3.0 license. This keeps anyone from turning it into a closed product.

The fonts in `web/fonts/` (Space Grotesk, Oxygen and Oxygen Mono) are distributed under the [SIL Open Font License 1.1](web/fonts/); their licenses come with the files.

The video in the screenshot is John F. Kennedy's address at Rice University (1962), in the public domain, from [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:President_Kennedy%27s_Speech_at_Rice_University.ogv).
