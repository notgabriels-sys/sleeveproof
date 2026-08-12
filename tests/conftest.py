from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image, ImageDraw


@pytest.fixture
def make_image():
    def _make_image(
        path: Path,
        *,
        size: tuple[int, int] = (400, 400),
        mode: str = "RGB",
        transparent: bool = False,
        edge_markers: bool = False,
    ) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        if mode == "RGBA":
            background = (0, 0, 0, 0) if transparent else (72, 92, 116, 255)
        else:
            background = (72, 92, 116)

        image = Image.new(mode, size, background)
        if edge_markers:
            drawing = ImageDraw.Draw(image)
            drawing.rectangle((0, 0, 20, size[1] - 1), fill=(255, 0, 0))
            drawing.rectangle((size[0] - 21, 0, size[0] - 1, size[1] - 1), fill=(0, 255, 0))
        image.save(path)
        return path

    return _make_image

