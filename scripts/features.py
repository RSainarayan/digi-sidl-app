"""Feature IDs and folders for the DIGI SIDL agent team.

CLI (folder defaults to docs/sdlc/features; override with --dir PATH):
  features.py new "<title>"   -> creates the folder and prints its ID (F-NNN-slug)
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import Iterable

DEFAULT_DIR = Path(__file__).resolve().parents[1] / "docs" / "sdlc" / "features"
ID_RE = re.compile(r"^F-(\d{3,})-")


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40].strip("-")
    return slug or "feature"


def next_feature_id(features_dir: Path, title: str, extra_ids: Iterable[str] = ()) -> str:
    """Next F-NNN after every ID seen in the folder AND in extra_ids (e.g. feat/* branch names)."""
    names = [p.name for p in Path(features_dir).iterdir() if p.is_dir()] if Path(features_dir).exists() else []
    names += [str(x).rsplit("/", 1)[-1] for x in extra_ids]
    numbers = [int(m.group(1)) for n in names if (m := ID_RE.match(n))]
    return f"F-{max(numbers, default=0) + 1:03d}-{slugify(title)}"


def branch_feature_ids(repo: Path) -> list[str]:
    """Feature IDs used by local and remote feat/F-* branches (empty if git is unavailable)."""
    try:
        out = subprocess.run(["git", "branch", "-a", "--list", "*feat/F-*", "--format=%(refname:short)"],
                             cwd=repo, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    return [line.strip() for line in out.splitlines() if line.strip()]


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
        feature_id = next_feature_id(folder, " ".join(args[1:]), branch_feature_ids(Path(__file__).resolve().parents[1]))
        create_feature(folder, feature_id)
        print(feature_id)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
