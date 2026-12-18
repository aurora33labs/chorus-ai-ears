"""Exporta segmentos a TXT, SRT, VTT y JSON."""

import json
from pathlib import Path


def _ts(seconds: float, sep: str) -> str:
    ms = int(round(max(seconds, 0.0) * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def to_txt(segments: list[dict]) -> str:
    return "\n".join(s["text"].strip() for s in segments if s["text"].strip()) + "\n"


def to_srt(segments: list[dict]) -> str:
    blocks = []
    for i, s in enumerate(segments, 1):
        blocks.append(f"{i}\n{_ts(s['start'], ',')} --> {_ts(s['end'], ',')}\n{s['text'].strip()}\n")
    return "\n".join(blocks)


def to_vtt(segments: list[dict]) -> str:
    blocks = ["WEBVTT\n"]
    for s in segments:
        blocks.append(f"{_ts(s['start'], '.')} --> {_ts(s['end'], '.')}\n{s['text'].strip()}\n")
    return "\n".join(blocks)


def to_md(result: dict) -> str:
    lines = [f"# {result.get('source', 'Transcripción')}", ""]
    meta = [result.get("language") or "", _ts(result.get("duration") or 0, ".")[:8]]
    lines += ["_" + " · ".join(m for m in meta if m) + "_", ""]
    for s in result["segments"]:
        lines.append(f"**[{_ts(s['start'], '.')[:8]}]** {s['text'].strip()}  ")
    return "\n".join(lines) + "\n"


def write_all(result: dict, out_dir: Path, stem: str) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    segments = result["segments"]
    files = {
        "txt": out_dir / f"{stem}.txt",
        "srt": out_dir / f"{stem}.srt",
        "vtt": out_dir / f"{stem}.vtt",
        "md": out_dir / f"{stem}.md",
        "json": out_dir / f"{stem}.json",
    }
    files["txt"].write_text(to_txt(segments), encoding="utf-8")
    files["srt"].write_text(to_srt(segments), encoding="utf-8")
    files["vtt"].write_text(to_vtt(segments), encoding="utf-8")
    files["md"].write_text(to_md(result), encoding="utf-8")
    files["json"].write_text(json.dumps({**result, "files": {k: v.name for k, v in files.items()}}, ensure_ascii=False, indent=2), encoding="utf-8")
    return files
