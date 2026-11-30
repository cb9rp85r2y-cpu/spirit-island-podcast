#!/usr/bin/env python3
"""Adds an episode to episodes.json, copies the MP3 and rebuilds the feed.

Usage:
  python3 add_episode.py PATH/TO/file.mp3 "Episode title" "Description" [--slug name] [--date 2026-12-01T18:00:00+01:00]
Afterwards: git add -A && git commit -m "Add episode" && git push
"""
import argparse
import json
import re
import shutil
import subprocess
import unicodedata
import uuid
from datetime import datetime, timezone
from pathlib import Path

import build_feed

ROOT = Path(__file__).resolve().parent


def slugify(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def duration(mp3):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(mp3)],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mp3")
    ap.add_argument("title")
    ap.add_argument("description")
    ap.add_argument("--slug")
    ap.add_argument("--date", help="ISO date with timezone, default: now")
    a = ap.parse_args()

    src = Path(a.mp3)
    eps_file = ROOT / "episodes.json"
    eps = json.loads(eps_file.read_text(encoding="utf-8")) if eps_file.exists() else []
    number = max((e.get("number", 0) for e in eps), default=0) + 1
    name = f"{number:03d}-{a.slug or slugify(a.title)}.mp3"
    if any(e["file"] == name for e in eps):
        raise SystemExit(f"Episode file {name} already exists")
    dest = ROOT / "episodes" / name
    dest.parent.mkdir(exist_ok=True)
    shutil.copyfile(src, dest)

    size = dest.stat().st_size
    if size > 95 * 1024 * 1024:
        raise SystemExit("MP3 over 95 MB: GitHub refuses files over 100 MB")
    pub = datetime.fromisoformat(a.date) if a.date else datetime.now(timezone.utc).replace(microsecond=0)
    eps.append({
        "number": number,
        "title": a.title,
        "description": a.description,
        "file": name,
        "bytes": size,
        "duration": round(duration(dest), 2),
        "pub_date": pub.isoformat(),
        "guid": str(uuid.uuid4()),
    })
    eps_file.write_text(json.dumps(eps, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    build_feed.main()
    total = sum(p.stat().st_size for p in (ROOT / "episodes").glob("*.mp3")) / 1e6
    print(f"Added #{number}: {name} ({size / 1e6:.1f} MB). Total audio: {total:.0f} MB of ~1000 MB Pages limit")


if __name__ == "__main__":
    main()
