"""Deterministic page placement for artwork variants."""

from __future__ import annotations

from dataclasses import dataclass

from .models import RenderConfig, Variant


@dataclass(frozen=True)
class Placement:
    """The zero-based grid position of a variant on a one-based page."""

    page: int
    row: int
    column: int
    variant: Variant


def paginate(variants: tuple[Variant, ...], config: RenderConfig) -> tuple[Placement, ...]:
    """Assign variants to pages in their existing order."""

    capacity = config.columns * config.rows
    if capacity < 1:
        raise ValueError("grid capacity must be at least one")

    return tuple(
        Placement(
            page=index // capacity + 1,
            row=(index % capacity) // config.columns,
            column=(index % capacity) % config.columns,
            variant=variant,
        )
        for index, variant in enumerate(variants)
    )

