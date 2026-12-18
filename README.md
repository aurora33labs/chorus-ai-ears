![Chorus: ears for your AI. Video and audio to text, 100% on your computer](docs/img/chorus-hero.jpg)

<p align="center"><b>English</b> · <a href="README.es.md">Español</a></p>

# Chorus

[![tests](https://github.com/aurora33labs/chorus-ai-ears/actions/workflows/tests.yml/badge.svg)](https://github.com/aurora33labs/chorus-ai-ears/actions/workflows/tests.yml)

**Ears for your AI.** Chorus transcribes **video and audio in English and Spanish, entirely on your computer**, and lets every AI app on your machine (Claude, ChatGPT/Codex, Gemini, Cursor…) listen through it. Drop a file and it starts playing right away while the text writes itself as it is processed, with live subtitles over the video. You can also dictate from your microphone. Nothing is uploaded anywhere: no cloud, no account, no API keys.

![Chorus transcribing a video: player with subtitles and the transcript synced to it](docs/img/chorus-app.jpg)

- **Fast:** the first words show up within a second. With an NVIDIA GPU a 2.5-minute video takes about 2 seconds (~70× real time on an RTX 3080); on an M-series Mac, 10–25× real time; on a desktop CPU, around 7×.
- **Video first:** player with live subtitles, click a line to jump there, word-by-word highlight and search.
- **Live dictation:** provisional text while you talk, fixed when you pause, automatic paragraphs.
- **Export:** SRT, VTT, TXT, Markdown and JSON (with segment and word timings). Everything is kept in your history.
- **English, Spanish or automatic detection**, including videos that mix both.
- **Ears for your AI agents:** one MCP server that every AI app on your computer can use, all sharing a single copy of the model. One command registers it everywhere.
- **Windows, macOS and Linux.** Uses your GPU when it can: Apple Silicon or NVIDIA.

## Install it with a prompt

The easiest way: ask an AI agent to install it for you. Copy this prompt and paste it into one of the apps below:

```text
Install Chorus on my computer by following https://github.com/aurora33labs/chorus-ai-ears/blob/main/INSTALL.md step by step. Run the commands yourself, tell me in plain words what each step does, and only stop if something needs my password or my approval. When it's done, connect it to my AI apps with `chorus mcp-install`, open the app and tell me how to open it next time.
```

It takes 5–10 minutes, most of it downloading the speech model (~1.6 GB). You end up with a **Chorus** icon on your desktop.

> **Where to paste it:** in an AI app that can run commands on your computer.
>
> - **Claude:** the Claude desktop app in Code mode, or [Claude Code](https://claude.com/claude-code) in the terminal.
> - **ChatGPT:** the ChatGPT desktop app with its coding agent (Codex), or the Codex CLI.
> - **Gemini:** [Gemini CLI](https://github.com/google-gemini/gemini-cli).
>
> It does **not** work in a browser chat (claude.ai, chatgpt.com, gemini.google.com) or on your phone: those can't install programs on your computer. The prompt is written for any agent that can run commands; so far we have tried it with Claude Code. If you use another one, [tell us how it went](https://github.com/aurora33labs/chorus-ai-ears/issues).

## Install it with one command

macOS / Linux:

```bash
curl -LsSf https://raw.githubusercontent.com/aurora33labs/chorus-ai-ears/main/scripts/install.sh | bash
```

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/aurora33labs/chorus-ai-ears/main/scripts/install.ps1 | iex"
```

The script installs [uv](https://docs.astral.sh/uv/) (which brings its own Python), downloads Chorus to `~/Chorus` (with NVIDIA's CUDA library if it finds an NVIDIA GPU), downloads the model, creates the desktop shortcut and opens the app. You don't need to install Python or ffmpeg. Step by step and troubleshooting: [INSTALL.md](INSTALL.md).

## Use it

Double-click **Chorus** on your desktop. The app opens in your browser at `http://localhost:8765`; keep its terminal window open while you use it.

- **File:** drag in a video or audio file (MP4, MOV, MKV, WEBM, MP3, M4A, WAV, OPUS…). When it finishes, use **Copy** or **Export**.
- **Live:** press *Start dictating* and allow the microphone.

From the terminal, inside the `Chorus` folder:

```bash
uv run chorus serve --open                    # web app at http://localhost:8765
uv run chorus transcribe video.mp4 memo.opus  # prints the text as it is transcribed
uv run chorus transcribe class.mov -l en -w   # fixed language + word timings
uv run chorus doctor                          # check the installation
uv run chorus --model ligero serve            # for modest computers (rapido | preciso | ligero)
```

Files are saved in `outputs/` as `.txt`, `.srt`, `.vtt`, `.md` and `.json`.

### Give your AI apps ears (MCP)

```bash
uv run chorus mcp-install
```

This registers Chorus in every AI app it finds on your computer, for all their sessions: **Claude Code, Claude Desktop, Codex (ChatGPT), Gemini CLI, Cursor and Windsurf**. It backs up each config file first, skips the apps you don't have and never rewrites a file it can't read. Restart the AI apps that were open, then just ask: *"transcribe ~/Videos/interview.mp4 and give me the subtitles"*.

| Tool | What it does |
|---|---|
| `transcribe(path, language?, word_timestamps?)` | Transcribes a local file. Returns the text, language, duration and paths to the txt/srt/vtt/md/json files. |
| `status()` | Engine, model and device. |

**One model for every session.** All your AI sessions talk to the same Chorus app, so the model is loaded once (not once per chat). If the app is closed, the first request starts it in the background, and it closes itself after 5 minutes without use (`CHORUS_IDLE_MINUTES` changes it). Loading it again takes about 2 seconds with a GPU. Apps that speak MCP over HTTP can also connect straight to `http://127.0.0.1:8765/mcp` while the app is open. Everything stays on your computer: the server only accepts local connections.

To undo it: `uv run chorus mcp-install --remove`. To see what it would change: `--dry-run`.

## How it works

![How Chorus works: your file, ffmpeg, Whisper on your computer and the exported files](docs/img/chorus-how-it-works.png)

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

Native app (its own window instead of the browser): see [docs/NATIVE.md](docs/NATIVE.md).

## License

[GNU AGPL-3.0](LICENSE) © Aurora33 Labs.

You can use, study, modify and share Chorus freely. If you distribute a modified version **or offer it as a service over a network** (for example, a transcription website), you must publish its full source code under the same AGPL-3.0 license. This keeps anyone from turning it into a closed product.

The fonts in `web/fonts/` (Space Grotesk, Oxygen and Oxygen Mono) are distributed under the [SIL Open Font License 1.1](web/fonts/); their licenses come with the files.

The video in the screenshot is John F. Kennedy's address at Rice University (1962), in the public domain, from [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:President_Kennedy%27s_Speech_at_Rice_University.ogv).
