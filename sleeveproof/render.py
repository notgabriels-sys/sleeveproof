"""Pillow rendering for dark, labelled contact-sheet pages."""

from __future__ import annotations

from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageOps

from .layout import Placement
from .models import RenderConfig


_MARGIN = 40
_HEADER_HEIGHT = 80
_LABEL_HEIGHT = 72
_GUTTER = 16


def _rgb(colour: str) -> tuple[int, int, int]:
    value = ImageColor.getrgb(colour)
    if len(value) != 3:
        raise ValueError(f"expected an opaque RGB colour, got {colour!r}")
    return value


def _page_size(config: RenderConfig) -> tuple[int, int]:
    cell_height = config.thumb_size + _LABEL_HEIGHT
    width = _MARGIN * 2 + config.columns * config.thumb_size + (config.columns - 1) * _GUTTER
    height = _HEADER_HEIGHT + _MARGIN + config.rows * cell_height + (config.rows - 1) * _GUTTER + _MARGIN
    return width, height


def _format_bytes(count: int) -> str:
    if count < 1024:
        return f"{count} B"
    if count < 1024 * 1024:
        return f"{count / 1024:.1f} KiB"
    return f"{count / (1024 * 1024):.1f} MiB"


def _truncate(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, width: int) -> str:
    if width <= 0:
        return ""
    if draw.textlength(text, font=font) <= width:
        return text

    suffix = "…"
    if draw.textlength(suffix, font=font) > width:
        return ""
    clipped = text
    while clipped and draw.textlength(clipped + suffix, font=font) > width:
        clipped = clipped[:-1]
    return clipped + suffix if clipped else suffix


def _normalise_variant(path, matte: tuple[int, int, int], thumb_size: int) -> Image.Image:
    with Image.open(path) as source:
        oriented = ImageOps.exif_transpose(source)
        rgba = oriented.convert("RGBA")

    flattened = Image.new("RGBA", rgba.size, matte + (255,))
    flattened.alpha_composite(rgba)
    rendered = flattened.convert("RGB")
    rendered.thumbnail((thumb_size, thumb_size), Image.Resampling.LANCZOS)
    return rendered


def render_page(
    placements: tuple[Placement, ...],
    config: RenderConfig,
    title: str,
) -> Image.Image:
    """Render a contact-sheet page, containing rather than cropping artwork."""

    background = _rgb(config.background)
    matte = _rgb(config.matte)
    label_colour = _rgb(config.label_colour)
    image = Image.new("RGB", _page_size(config), background)
    drawing = ImageDraw.Draw(image)
    title_font = ImageFont.load_default(size=20)
    label_font = ImageFont.load_default(size=12 if config.thumb_size < 160 else 14)

    drawing.text((_MARGIN, 28), title, fill=label_colour, font=title_font)

    for placement in placements:
        x = _MARGIN + placement.column * (config.thumb_size + _GUTTER)
        y = _HEADER_HEIGHT + _MARGIN + placement.row * (config.thumb_size + _LABEL_HEIGHT + _GUTTER)
        drawing.rectangle(
            (x, y, x + config.thumb_size - 1, y + config.thumb_size - 1),
            fill=matte,
        )
        rendered = _normalise_variant(placement.variant.path, matte, config.thumb_size)
        image.paste(
            rendered,
            (
                x + (config.thumb_size - rendered.width) // 2,
                y + (config.thumb_size - rendered.height) // 2,
            ),
        )

        sequence = f"{placement.page:02d}-{placement.row * config.columns + placement.column + 1:02d}  "
        filename_width = int(config.thumb_size - drawing.textlength(sequence, font=label_font) - 1)
        filename = _truncate(
            drawing,
            placement.variant.relative_path.as_posix(),
            label_font,
            filename_width,
        )
        dimensions = _truncate(
            drawing,
            f"{placement.variant.width}×{placement.variant.height}",
            label_font,
            config.thumb_size - 1,
        )
        source_size = _truncate(
            drawing,
            _format_bytes(placement.variant.bytes),
            label_font,
            config.thumb_size - 1,
        )
        label_y = y + config.thumb_size + 7
        drawing.text((x, label_y), f"{sequence}{filename}", fill=label_colour, font=label_font)
        drawing.text((x, label_y + 21), dimensions, fill=label_colour, font=label_font)
        drawing.text((x, label_y + 42), source_size, fill=label_colour, font=label_font)

    return image
