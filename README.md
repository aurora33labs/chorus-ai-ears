![Chorus: ears for your AI. Video and audio to text, 100% on your computer](docs/img/chorus-hero.jpg)

<p align="center"><b>English</b> · <a href="README.es.md">Español</a></p>

<p align="center"><a href="https://ko-fi.com/aurora33"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Support us on Ko-fi" height="36"></a></p>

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

## How it works

Chorus reads your file, transcribes it with Whisper on your computer and saves the result. Once the model is downloaded, it needs no internet.

![How Chorus works: your file, ffmpeg, Whisper on your computer and the exported files](docs/img/chorus-how-it-works.png)

Engine, environment variables, MCP details and development: [docs/advanced.md](docs/advanced.md).

## Support the project

Chorus is free. If it is useful to you, [buy us a coffee on Ko-fi](https://ko-fi.com/aurora33).

## License

[GNU AGPL-3.0](LICENSE) © Aurora33 Labs.

You can use, study, modify and share Chorus freely. If you distribute a modified version **or offer it as a service over a network** (for example, a transcription website), you must publish its full source code under the same AGPL-3.0 license. This keeps anyone from turning it into a closed product.

The fonts in `web/fonts/` (Space Grotesk, Oxygen and Oxygen Mono) are distributed under the [SIL Open Font License 1.1](web/fonts/); their licenses come with the files.

The video in the screenshot is John F. Kennedy's address at Rice University (1962), in the public domain, from [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:President_Kennedy%27s_Speech_at_Rice_University.ogv).
