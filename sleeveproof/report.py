"""Machine- and human-readable reports for a completed proof package."""

from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path

from .layout import Placement
from .models import RenderConfig


def _format_bytes(count: int) -> str:
    if count < 1024:
        return f"{count} B"
    if count < 1024 * 1024:
        return f"{count / 1024:.1f} KiB"
    return f"{count / (1024 * 1024):.1f} MiB"


def _table_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def _variant_records(placements: tuple[Placement, ...]) -> list[dict[str, int | str]]:
    return [
        {
            "number": number,
            "file": placement.variant.relative_path.as_posix(),
            "width": placement.variant.width,
            "height": placement.variant.height,
            "bytes": placement.variant.bytes,
            "page": placement.page,
            "row": placement.row + 1,
            "column": placement.column + 1,
        }
        for number, placement in enumerate(placements, start=1)
    ]


def write_reports(
    output_dir: Path,
    *,
    input_dir: Path,
    title: str,
    config: RenderConfig,
    placements: tuple[Placement, ...],
    pages: tuple[str, ...],
    warnings: tuple[str, ...],
) -> None:
    """Write `manifest.json` and `INDEX.md` into an already-rendered package."""

    records = _variant_records(placements)
    manifest = {
        "input_dir": str(input_dir),
        "title": title,
        "settings": asdict(config),
        "pages": list(pages),
        "variants": records,
        "warnings": list(warnings),
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    lines = [
        f"# {title}",
        "",
        "## Source",
        "",
        f"`{input_dir}`",
        "",
        "## Render settings",
        "",
        f"- Grid: {config.columns} columns × {config.rows} rows",
        f"- Thumbnail canvas: {config.thumb_size} px square",
        f"- Matte: `{config.matte}`",
        "",
        "## Contact sheets",
        "",
    ]
    lines.extend(f"- [{page}]({page})" for page in pages)
    lines.extend(
        [
            "",
            "## Variants",
            "",
            "| # | File | Dimensions | Size | Page | Grid |",
            "| ---: | --- | --- | ---: | ---: | --- |",
        ]
    )
    lines.extend(
        "| {number} | {file} | {width}×{height} | {size} | {page} | {row}, {column} |".format(
            number=record["number"],
            file=_table_cell(str(record["file"])),
            width=record["width"],
            height=record["height"],
            size=_format_bytes(int(record["bytes"])),
            page=record["page"],
            row=record["row"],
            column=record["column"],
        )
        for record in records
    )
    lines.extend(["", "## Warnings", ""])
    if warnings:
        lines.extend(f"- {warning}" for warning in warnings)
    else:
        lines.append("None.")
    (output_dir / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

