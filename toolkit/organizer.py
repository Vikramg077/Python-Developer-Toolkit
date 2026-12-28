"""Safe file organizer with dry-run preview mode enabled by default."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_MANIFEST_NAME = ".pytoolkit-manifest.json"

CATEGORY_MAP: dict[str, set[str]] = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp", ".ico"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt", ".ppt", ".pptx"},
    "Spreadsheets": {".csv", ".tsv", ".xls", ".xlsx", ".ods"},
    "Audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"},
    "Video": {".mp4", ".mkv", ".avi", ".mov", ".webm", ".wmv"},
    "Archives": {".zip", ".tar", ".gz", ".bz2", ".xz", ".7z", ".rar"},
    "Code": {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".c", ".cpp", ".h", ".go", ".rs", ".html", ".css", ".json", ".yaml", ".yml", ".toml", ".sql", ".sh"},
}


def classify_file(path: Path) -> str:
    """Return the destination category folder name for a file."""
    ext = path.suffix.lower()
    for category, extensions in CATEGORY_MAP.items():
        if ext in extensions:
            return category
    return "Other"


def _unique_destination(dest: Path, reserved: set[Path] | None = None) -> Path:
    """Avoid overwriting existing or already-planned files by appending a numeric suffix."""
    taken = reserved or set()
    if not dest.exists() and dest not in taken:
        return dest
    counter = 1
    while True:
        candidate = dest.with_name(f"{dest.stem} ({counter}){dest.suffix}")
        if not candidate.exists() and candidate not in taken:
            return candidate
        counter += 1


def plan_organization(directory: str | Path) -> list[tuple[Path, Path]]:
    """Build a list of ``(source, destination)`` moves without modifying disk."""
    root = Path(directory).expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"Directory not found: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Path is not a directory: {root}")

    planned: list[tuple[Path, Path]] = []
    reserved: set[Path] = set()
    for item in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if not item.is_file() or item.name.startswith("."):
            continue
        category = classify_file(item)
        dest = _unique_destination(root / category / item.name, reserved)
        reserved.add(dest)
        planned.append((item, dest))
    return planned


def organize_directory(
    directory: str | Path,
    *,
    apply: bool = False,
    manifest_path: str | Path | None = None,
) -> list[tuple[Path, Path]]:
    """Plan (and optionally apply) organizing top-level files into category folders."""
    root = Path(directory).expanduser().resolve()
    moves = plan_organization(root)
    if not apply:
        return moves

    for src, dst in moves:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))

    if moves:
        out_manifest = Path(manifest_path).expanduser().resolve() if manifest_path else root / DEFAULT_MANIFEST_NAME
        payload = {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "root": str(root),
            "moves": [{"source": str(src), "destination": str(dst)} for src, dst in moves],
        }
        out_manifest.parent.mkdir(parents=True, exist_ok=True)
        out_manifest.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return moves


def undo_organization(manifest_path: str | Path) -> list[tuple[Path, Path]]:
    """Reverse file moves recorded in a JSON manifest without overwriting existing files."""
    path = Path(manifest_path).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(f"Manifest file not found: {path}")

    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("moves")
    if not isinstance(entries, list):
        raise ValueError("Invalid manifest format: missing 'moves' list.")

    restored: list[tuple[Path, Path]] = []
    touched_dirs: set[Path] = set()
    for entry in reversed(entries):
        src = Path(entry["source"])
        dst = Path(entry["destination"])
        if not dst.exists():
            continue
        if src.exists():
            raise RuntimeError(f"Refusing to overwrite existing file during undo: {src}")
        src.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(dst), str(src))
        touched_dirs.add(dst.parent)
        restored.append((dst, src))

    # Remove empty category directories left behind after restoring files.
    root = Path(data["root"]).resolve() if "root" in data else None
    for folder in sorted(touched_dirs, key=lambda p: len(p.parts), reverse=True):
        if root is not None and folder.resolve() == root:
            continue
        if folder.exists() and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()

    return restored
