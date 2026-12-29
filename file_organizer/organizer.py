"""Core file scanning, classification, safe moving, and duplicate detection."""
from __future__ import annotations

import hashlib
import json
import logging
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class PlannedMove:
    source: Path
    destination: Path
    category: str


@dataclass(frozen=True)
class ActionResult:
    source: Path
    destination: Path
    status: str
    category: str


def load_categories(config_path: Path) -> dict[str, set[str]]:
    """Load category-to-extension rules from JSON."""
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read category config {config_path}: {exc}") from exc

    if not isinstance(raw, dict) or not raw:
        raise ValueError("Category config must be a non-empty JSON object.")

    categories: dict[str, set[str]] = {}
    for category, extensions in raw.items():
        if not isinstance(category, str) or not category.strip():
            raise ValueError("Category names must be non-empty strings.")
        if not isinstance(extensions, list):
            raise ValueError(f"Extensions for {category!r} must be a list.")
        categories[category] = {
            ext.lower() if ext.startswith(".") else f".{ext.lower()}"
            for ext in extensions
            if isinstance(ext, str) and ext.strip()
        }
    return categories


def classify_file(path: Path, categories: dict[str, set[str]]) -> str:
    """Return the first matching category, or Other."""
    suffix = path.suffix.lower()
    for category, extensions in categories.items():
        if suffix in extensions:
            return category
    return "Other"


def iter_files(source: Path, excluded_names: Iterable[str] = ()) -> Iterable[Path]:
    """Yield files recursively, skipping excluded directory names."""
    excluded = set(excluded_names)
    for path in source.rglob("*"):
        if not path.is_file():
            continue
        relative_parts = path.relative_to(source).parts
        if any(part in excluded for part in relative_parts[:-1]):
            continue
        # Do not reorganize files already inside a top-level category folder.
        if len(relative_parts) > 1:
            continue
        yield path


def unique_destination(destination: Path) -> Path:
    """Return a non-existing path by appending a numeric suffix if needed."""
    if not destination.exists():
        return destination
    counter = 1
    while True:
        candidate = destination.with_name(
            f"{destination.stem}_{counter}{destination.suffix}"
        )
        if not candidate.exists():
            return candidate
        counter += 1


def build_plan(
    source: Path,
    categories: dict[str, set[str]],
    excluded_names: Iterable[str] = (),
) -> list[PlannedMove]:
    """Build a deterministic list of moves without changing the filesystem."""
    if not source.exists() or not source.is_dir():
        raise ValueError(f"Source directory does not exist: {source}")

    plan: list[PlannedMove] = []
    for file_path in sorted(iter_files(source, excluded_names)):
        category = classify_file(file_path, categories)
        destination = unique_destination(source / category / file_path.name)
        plan.append(PlannedMove(file_path, destination, category))
    return plan


def execute_plan(plan: list[PlannedMove], apply: bool = False) -> list[ActionResult]:
    """Execute a plan, or return preview results when apply is False."""
    results: list[ActionResult] = []
    for item in plan:
        if not apply:
            results.append(ActionResult(item.source, item.destination, "PREVIEW", item.category))
            continue

        item.destination.parent.mkdir(parents=True, exist_ok=True)
        # Re-check at execution time in case another process created the path.
        destination = unique_destination(item.destination)
        shutil.move(str(item.source), str(destination))
        LOGGER.info("Moved %s -> %s", item.source, destination)
        results.append(ActionResult(item.source, destination, "MOVED", item.category))
    return results


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Hash a file incrementally to avoid loading large files into memory."""
    digest = hashlib.sha256()
    with path.open("rb") as file_handle:
        for chunk in iter(lambda: file_handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def find_duplicates(source: Path, excluded_names: Iterable[str] = ()) -> dict[str, list[Path]]:
    """Return hash groups containing two or more files."""
    hashes: dict[str, list[Path]] = {}
    excluded = set(excluded_names)
    for path in source.rglob("*"):
        if not path.is_file():
            continue
        if any(part in excluded for part in path.relative_to(source).parts[:-1]):
            continue
        try:
            file_hash = sha256_file(path)
        except OSError as exc:
            LOGGER.warning("Could not hash %s: %s", path, exc)
            continue
        hashes.setdefault(file_hash, []).append(path)

    return {digest: paths for digest, paths in hashes.items() if len(paths) > 1}
