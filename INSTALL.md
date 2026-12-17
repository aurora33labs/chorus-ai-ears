# Installing VoxLocal: a guide for AI agents

This file is written for an AI agent (Claude Code, Codex, Gemini CLI or any agent that can run shell commands) to follow **step by step** and leave VoxLocal installed and open for a person who may not be technical. People can follow it too.

**Goal:** the project in `~/VoxLocal` (or a folder the user picks), the speech model downloaded, a **VoxLocal** shortcut on the desktop and the app open at `http://localhost:8765`.

**Requirements:** macOS 12+ (Apple Silicon or Intel), Windows 10/11 or Linux x86_64/arm64; about 4 GB of free disk space; internet only during the install.

## Rules for the agent

1. **Talk to the user in their language and in plain words.** Before each step, say in one sentence what it does ("Now I'm downloading the speech model, about 1.6 GB, this is the slow part"). Don't paste long logs at them.
2. **Run the commands yourself.** Stop only when a command needs a password, an administrator prompt or the user's approval (for example, your sandbox asking for network access or permission to write outside the working folder: ask the user to approve it).
3. **Don't install Python, ffmpeg or Homebrew.** `uv` brings Python 3.12 by itself and ffmpeg comes bundled (the `imageio-ffmpeg` package).
4. **Verify every step** with the check listed under it before going on. If a check fails, look at [Troubleshooting](#troubleshooting) before improvising.
5. **Don't start the app with `voxlocal serve` inside your own session** as the final step: it shuts down when your session ends. Open it with the desktop shortcut (step 6).
6. VoxLocal's command output is in Spanish (for example `Listo ✓` means "Done"). That's expected.

Use the commands for the user's system. On Windows, run them in PowerShell.

---

## 1. Install `uv`

First check whether it's already there: `uv --version`. If it is, skip to step 2.

| System | Command |
|---|---|
| macOS / Linux | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Windows | `powershell -ExecutionPolicy Bypass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |

**Check:** `uv --version` prints a version. If you get "command not found", the install worked but this shell doesn't see it yet: add it to the `PATH` of your session with `export PATH="$HOME/.local/bin:$PATH"` (Windows: `$env:Path = "$HOME\.local\bin;$env:Path"`) and try again.

## 2. Download VoxLocal

macOS / Linux:

```bash
git clone --depth 1 https://github.com/aurora33labs/voxlocal.git ~/VoxLocal
cd ~/VoxLocal
```

Windows:

```powershell
git clone --depth 1 https://github.com/aurora33labs/voxlocal.git "$HOME\VoxLocal"
cd "$HOME\VoxLocal"
```

If `git` isn't installed, download the ZIP instead and unpack it into that folder: `https://github.com/aurora33labs/voxlocal/archive/refs/heads/main.zip` (the ZIP contains a `voxlocal-main` folder; move its contents into `VoxLocal`). On macOS, if `git` opens a dialog to install the "Command Line Tools", use the ZIP instead of waiting for it.

If the folder already exists from an earlier install, don't clone again: go into it and run `git pull`.

**Check:** the file `VoxLocal/pyproject.toml` exists.

## 3. Install the dependencies

From inside the `VoxLocal` folder:

```bash
uv sync --no-dev
```

It takes 1–3 minutes. On a Mac with Apple Silicon it installs `mlx-whisper` (uses the chip's GPU); on Windows, Linux and Intel Macs it installs `faster-whisper` (uses an NVIDIA GPU if there is one, otherwise the CPU).

**Check:** `uv run voxlocal --help` lists the commands.

## 4. Choose and download the model

Pick the model profile from the computer's hardware:

| Profile | Size | When |
|---|---|---|
| `rapido` (default) | ~1.6 GB | Almost always: any Apple Silicon Mac, any computer with an NVIDIA GPU, or 16 GB of RAM or more. |
| `ligero` | ~480 MB | No NVIDIA GPU, not Apple Silicon, **and** 8 GB of RAM or less. Less accurate. |
| `preciso` | ~3 GB | Only if the user asks for maximum accuracy and has a good GPU. |

To find out the RAM: macOS `sysctl -n hw.memsize`, Linux `free -g`, Windows `(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory`. NVIDIA GPU: `nvidia-smi` runs without error.

```bash
uv run voxlocal setup                    # rapido
uv run voxlocal --model ligero setup     # ligero (note: --model goes before the command)
```

The model goes to `~/.cache/huggingface` and is downloaded only once. If you chose a profile other than `rapido`, pass the same `--model` to steps 5 and 6.

**Check:** it ends with `Listo ✓`.

## 5. Check everything

```bash
uv run voxlocal doctor --json
```

**Check:** the JSON has `"ok": true`. Each item in `checks` has `ok` and a `detail` that says what to do when it fails.

## 6. Create the shortcut and open the app

```bash
uv run voxlocal install-launcher
```

It creates `VoxLocal.command` (macOS), `VoxLocal.bat` (Windows) or `voxlocal.desktop` (Linux) on the desktop and prints the path. Open the app **with that shortcut**, which starts it in its own terminal window that keeps running after you finish, and opens the browser:

| System | Command to open it |
|---|---|
| macOS | `open "<path printed by install-launcher>"` (usually `~/Desktop/VoxLocal.command`) |
| Windows | `start "" "<path printed by install-launcher>"` |
| Linux | `gtk-launch voxlocal`; if that doesn't exist: `nohup uv run voxlocal serve --open >/dev/null 2>&1 &` from the project folder |

**Check:** after a few seconds, `curl -s http://localhost:8765/api/status` (Windows: `irm http://localhost:8765/api/status`) shows `"state": "ready"`. It may say `"loading"` for up to a minute while the model loads; wait and check again.

## 7. Tell the user

Finish with a short message in the user's language, along these lines:

- VoxLocal is installed and open in your browser.
- Next time, **double-click VoxLocal on your desktop**. Keep the terminal window it opens running while you use the app; closing it turns the app off.
- **File:** drag in a video or audio file. It starts playing right away and the text appears while it's processed. When it's done, use Copy or Export (SRT subtitles, VTT, TXT, Markdown or JSON).
- **Live:** press *Start dictating* and allow the microphone.
- Everything stays on your computer. Transcripts are saved in `~/VoxLocal/outputs/` and show up in the History.

---

## Optional: connect it to Claude (MCP)

Only if the user asks for it or uses Claude Code:

```bash
claude mcp add voxlocal -- uv --directory ~/VoxLocal run voxlocal mcp
```

Then Claude can transcribe local files with the `transcribe` tool.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `uv: command not found` right after installing it | Open a new terminal, or `export PATH="$HOME/.local/bin:$PATH"` (Windows: `$env:Path = "$HOME\.local\bin;$env:Path"`). |
| `doctor`: port 8765 is busy | Another app is using it (maybe VoxLocal is already open: check `http://localhost:8765`). Otherwise use another port: `VOXLOCAL_PORT=8766 uv run voxlocal serve --open` (Windows: `$env:VOXLOCAL_PORT=8766` first). |
| The model download was interrupted, or the app shows an error loading the model and `doctor` says `falta descargar` ("not downloaded") | Run `uv run voxlocal setup` again; it continues where it stopped. An interrupted download leaves files without the model weights, and that doesn't count as downloaded. |
| Very slow on Windows/Linux without a GPU | Use `--model ligero`. With an NVIDIA GPU, CUDA is used automatically; if CUDA libraries are missing it falls back to the CPU. To force the CPU: `VOXLOCAL_DEVICE=cpu`. |
| Windows: the antivirus blocks `ffmpeg.exe` or `uv.exe` | Ask the user to allow them in the antivirus, then repeat the step that failed. |
| Windows: "running scripts is disabled on this system" | Use the commands with `powershell -ExecutionPolicy Bypass -c "..."` exactly as written above. |
| The microphone doesn't work in *Live* | Open the app at `http://localhost:8765` (not by IP) and allow the microphone in the browser. On macOS: System Settings → Privacy & Security → Microphone → the browser. |
| Linux: `install-launcher` created the file but it doesn't show up | Right-click the icon on the desktop → "Allow Launching". |
| Update to a new version | `cd ~/VoxLocal && git pull && uv sync --no-dev`. |
| Uninstall | Delete `~/VoxLocal`, the desktop shortcut and, to free space, `~/.cache/huggingface/hub/models--*whisper*`. |

## Shortcut: the install scripts

These do steps 1–6 in one go (they end by running the app in the current terminal, so they suit a person at a terminal better than an agent):

```bash
curl -LsSf https://raw.githubusercontent.com/aurora33labs/voxlocal/main/scripts/install.sh | bash
```

```powershell
powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/aurora33labs/voxlocal/main/scripts/install.ps1 | iex"
```

Options (environment variables): `VOXLOCAL_DIR` (target folder), `VOXLOCAL_MODEL` (`rapido` | `preciso` | `ligero`), `VOXLOCAL_NO_START=1` (don't open the app at the end).
