from __future__ import annotations

from sleeveproof.discovery import discover_variants
from sleeveproof.layout import Placement
from sleeveproof.models import RenderConfig
from sleeveproof.render import render_page


def test_render_page_flattens_transparent_pixels_on_configured_matte(tmp_path, make_image):
    source = make_image(tmp_path / "alpha.png", mode="RGBA", transparent=True)
    variant = discover_variants(tmp_path).variants[0]

    image = render_page(
        (Placement(1, 0, 0, variant),),
        RenderConfig(columns=1, rows=1, thumb_size=100),
        "TEST",
    )

    assert source.is_file()
    assert image.mode == "RGB"
    assert image.getpixel((80, 140)) == (22, 24, 31)


def test_render_page_contains_non_square_artwork_without_crop(tmp_path, make_image):
    make_image(
        tmp_path / "wide.png",
        size=(1200, 600),
        edge_markers=True,
    )
    variant = discover_variants(tmp_path).variants[0]

    image = render_page(
        (Placement(1, 0, 0, variant),),
        RenderConfig(columns=1, rows=1, thumb_size=100),
        "TEST",
    )

    rendered_colours = set(image.get_flattened_data())
    assert (255, 0, 0) in rendered_colours
    assert (0, 255, 0) in rendered_colours
