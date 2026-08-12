"""Immutable data used throughout Sleeveproof."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RenderConfig:
    """Visual and grid settings for a contact-sheet page."""

    columns: int = 4
    rows: int = 5
    thumb_size: int = 360
    background: str = "#101116"
    matte: str = "#16181f"
    label_colour: str = "#ece7dd"


@dataclass(frozen=True)
class Variant:
    """A readable source image retained without altering it."""

    path: Path
    relative_path: Path
    width: int
    height: int
    bytes: int


@dataclass(frozen=True)
class DiscoveryResult:
    """Supported readable variants and recoverable discovery warnings."""

    variants: tuple[Variant, ...]
    warnings: tuple[str, ...]

