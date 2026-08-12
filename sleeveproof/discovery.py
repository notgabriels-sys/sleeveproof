"""Find and describe artwork variants without modifying them."""

from __future__ import annotations

import re
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from .models import DiscoveryResult, Variant


SUPPORTED_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff"})
_NATURAL_PARTS = re.compile(r"(\d+)")


def natural_sort_key(value: str) -> tuple[tuple[int, int | str], ...]:
    """Return a case-insensitive key that orders digit runs numerically."""

    return tuple(
        (0, int(part)) if part.isdigit() else (1, part.casefold())
        for part in _NATURAL_PARTS.split(value)
        if part
    )


def _candidate_sort_key(path: Path) -> tuple[tuple[tuple[int, int | str], ...], tuple[tuple[int, int | str], ...]]:
    return natural_sort_key(path.name), natural_sort_key(path.as_posix())


def discover_variants(input_dir: Path) -> DiscoveryResult:
    """Return naturally ordered readable image files and per-file warnings."""

    candidates = sorted(
        (
            path
            for path in input_dir.rglob("*")
            if path.is_file() and path.suffix.casefold() in SUPPORTED_SUFFIXES
        ),
        key=lambda path: _candidate_sort_key(path.relative_to(input_dir)),
    )

    variants: list[Variant] = []
    warnings: list[str] = []
    for path in candidates:
        relative_path = path.relative_to(input_dir)
        try:
            with Image.open(path) as image:
                width, height = image.size
                image.verify()
        except (UnidentifiedImageError, OSError, ValueError) as error:
            warnings.append(f"warning: skipped unreadable image {relative_path.as_posix()}: {error}")
            continue

        variants.append(
            Variant(
                path=path,
                relative_path=relative_path,
                width=width,
                height=height,
                bytes=path.stat().st_size,
            )
        )

    return DiscoveryResult(variants=tuple(variants), warnings=tuple(warnings))

