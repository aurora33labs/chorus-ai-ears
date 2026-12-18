"""Crea un acceso directo de doble clic en el Escritorio (macOS, Windows, Linux)."""

import os
import stat
import subprocess
import sys
from pathlib import Path

from . import config


def _desktop() -> Path:
    home = Path.home()
    if sys.platform == "win32":
        try:
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                capture_output=True, text=True, timeout=15,
            )
            if out.stdout.strip():
                return Path(out.stdout.strip())
        except Exception:
            pass
        for cand in (home / "OneDrive" / "Desktop", home / "OneDrive" / "Escritorio", home / "Desktop"):
            if cand.is_dir():
                return cand
    if sys.platform.startswith("linux"):
        try:
            out = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=5)
            if out.stdout.strip():
                return Path(out.stdout.strip())
        except Exception:
            pass
    for cand in (home / "Desktop", home / "Escritorio"):
        if cand.is_dir():
            return cand
    return home


# Accesos directos con el nombre anterior de la app: se borran al crear los nuevos
_OLD_NAMES = ("VoxLocal.bat", "VoxLocal.command", "voxlocal.desktop")


def _remove_old(*dirs: Path) -> None:
    for d in dirs:
        for name in _OLD_NAMES:
            try:
                (d / name).unlink(missing_ok=True)
            except OSError:
                pass


def install(model: str | None = None) -> list[Path]:
    root = config.ROOT
    py = Path(sys.executable)  # python del .venv del proyecto
    extra = f" --model {model}" if model else ""
    created = []
    desk = _desktop()
    desk.mkdir(parents=True, exist_ok=True)

    if sys.platform == "win32":
        _remove_old(desk)
        bat = desk / "Chorus.bat"
        bat.write_text(
            f'@echo off\r\ntitle Chorus\r\ncd /d "{root}"\r\n"{py}" -m chorus.cli{extra} serve --open\r\npause\r\n',
            encoding="utf-8",
        )
        created.append(bat)
    elif sys.platform == "darwin":
        _remove_old(desk)
        cmd = desk / "Chorus.command"
        cmd.write_text(f'#!/bin/bash\ncd "{root}"\nexec "{py}" -m chorus.cli{extra} serve --open\n')
        cmd.chmod(cmd.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        created.append(cmd)
    else:
        entry = (
            "[Desktop Entry]\nType=Application\nName=Chorus\nComment=Transcribir video y audio en local\n"
            f'Exec=sh -c \'cd "{root}" && "{py}" -m chorus.cli{extra} serve --open\'\n'
            "Terminal=true\nIcon=audio-input-microphone\nCategories=AudioVideo;Utility;\n"
        )
        apps = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "applications"
        apps.mkdir(parents=True, exist_ok=True)
        _remove_old(apps, desk)
        for target in (apps / "chorus.desktop", desk / "chorus.desktop"):
            target.write_text(entry)
            target.chmod(target.stat().st_mode | stat.S_IXUSR)
            created.append(target)
    return created
