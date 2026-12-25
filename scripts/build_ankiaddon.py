"""Package addon/ into a root-level .ankiaddon archive ready for AnkiWeb upload."""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADDON_DIR = ROOT / "addon"
DIST_DIR = ROOT / "dist"

EXCLUDE_NAMES = {"__pycache__", "meta.json", ".DS_Store", "Thumbs.db"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".pyd"}


def build() -> Path:
    manifest = json.loads((ADDON_DIR / "manifest.json").read_text(encoding="utf-8"))
    version = manifest.get("human_version", "1.0.0")
    out_path = DIST_DIR / f"hitsuji-auto-audio-v{version}.ankiaddon"
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(ADDON_DIR.rglob("*")):
            if path.is_dir():
                continue
            if any(part in EXCLUDE_NAMES for part in path.parts):
                continue
            if path.suffix.lower() in EXCLUDE_SUFFIXES:
                continue
            arcname = path.relative_to(ADDON_DIR).as_posix()
            zf.write(path, arcname)

    with zipfile.ZipFile(out_path, "r") as zf:
        names = zf.namelist()
        if "__init__.py" not in names or "manifest.json" not in names:
            raise RuntimeError("Built archive is missing __init__.py or manifest.json at root!")
        print(f"Built: {out_path} ({out_path.stat().st_size:,} bytes, {len(names)} files)")
        for name in names:
            print(f"  - {name}")
    return out_path


if __name__ == "__main__":
    try:
        build()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
