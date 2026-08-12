from __future__ import annotations

from pathlib import Path

from sleeveproof.layout import paginate
from sleeveproof.models import RenderConfig, Variant


def test_paginate_starts_a_second_page_after_default_capacity():
    variants = tuple(
        Variant(
            path=Path(f"variant-{index}.png"),
            relative_path=Path(f"variant-{index}.png"),
            width=3000,
            height=3000,
            bytes=100,
        )
        for index in range(21)
    )

    placements = paginate(variants, RenderConfig())

    assert placements[0].page == 1
    assert placements[19].page == 1
    assert placements[20].page == 2
    assert (placements[20].row, placements[20].column) == (0, 0)

