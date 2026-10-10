"""Feature IDs and folders for the DIGI SIDL agent team.

CLI (folder defaults to docs/sdlc/features; override with --dir PATH):
  features.py new "<title>"   -> creates the folder and prints its ID (F-NNN-slug)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

DEFAULT_DIR = Path(__file__).resolve().parents[1] / "docs" / "sdlc" / "features"
ID_RE = re.compile(r"^F-(\d{3,})-")


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40].strip("-")
    return slug or "feature"


def next_feature_id(features_dir: Path, title: str) -> str:
    numbers = [int(m.group(1)) for p in Path(features_dir).iterdir() if p.is_dir() and (m := ID_RE.match(p.name))] \
        if Path(features_dir).exists() else []
    return f"F-{max(numbers, default=0) + 1:03d}-{slugify(title)}"


def create_feature(features_dir: Path, feature_id: str) -> Path:
    path = Path(features_dir) / feature_id
    path.mkdir(parents=True, exist_ok=False)  # never overwrite an existing feature
    return path


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    folder = DEFAULT_DIR
    if "--dir" in args:
        i = args.index("--dir")
        folder = Path(args[i + 1])
        del args[i:i + 2]
    if args[:1] == ["new"] and len(args) >= 2:
        feature_id = next_feature_id(folder, " ".join(args[1:]))
        create_feature(folder, feature_id)
        print(feature_id)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
