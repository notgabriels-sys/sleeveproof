"""Safe, atomic creation of Sleeveproof review packages."""

from __future__ import annotations

from dataclasses import dataclass
import re
import shutil
import tempfile
import unicodedata
from pathlib import Path

from .discovery import discover_variants
from .layout import paginate
from .models import RenderConfig, Variant
from .render import render_page
from .report import write_reports


class BuildError(RuntimeError):
    """Raised when Sleeveproof cannot safely produce a complete package."""


@dataclass(frozen=True)
class BuildResult:
    """The final proof package and its input inventory."""

    output_dir: Path
    pages: tuple[Path, ...]
    variants: tuple[Variant, ...]
    warnings: tuple[str, ...]


def _slugify(value: str) -> str:
    normalised = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", normalised.casefold()).strip("-")
    return slug or "contact-sheet"


def _validate_paths(input_dir: Path, output_dir: Path) -> tuple[Path, Path]:
    input_path = input_dir.expanduser().resolve()
    output_path = output_dir.expanduser().resolve()
    if not input_path.is_dir():
        raise BuildError(f"input directory does not exist or cannot be read: {input_path}")
    if output_path.exists():
        raise BuildError(f"output directory already exists: {output_path}")
    try:
        output_path.relative_to(input_path)
    except ValueError:
        pass
    else:
        raise BuildError("output directory cannot be inside the input directory")
    return input_path, output_path


def build_proof(
    input_dir: Path,
    output_dir: Path,
    *,
    title: str,
    config: RenderConfig,
) -> BuildResult:
    """Render an all-or-nothing contact-sheet package without changing input files."""

    input_path, output_path = _validate_paths(input_dir, output_dir)
    discovery = discover_variants(input_path)
    if not discovery.variants:
        raise BuildError("no readable supported image files found")

    resolved_title = title.strip() or input_path.name
    placements = paginate(discovery.variants, config)
    total_pages = placements[-1].page
    page_names = tuple(
        f"{_slugify(resolved_title)}-contact-sheet-{page_number:02d}.png"
        for page_number in range(1, total_pages + 1)
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_dir = Path(
        tempfile.mkdtemp(prefix=f".{output_path.name}-", dir=output_path.parent)
    )
    try:
        for page_number, page_name in enumerate(page_names, start=1):
            page_placements = tuple(item for item in placements if item.page == page_number)
            page = render_page(
                page_placements,
                config,
                f"{resolved_title}  ·  {page_number}/{total_pages}",
            )
            page.save(temporary_dir / page_name, format="PNG")

        write_reports(
            temporary_dir,
            input_dir=input_path,
            title=resolved_title,
            config=config,
            placements=placements,
            pages=page_names,
            warnings=discovery.warnings,
        )
        if output_path.exists():
            raise BuildError(f"output directory already exists: {output_path}")
        temporary_dir.rename(output_path)
    except Exception:
        shutil.rmtree(temporary_dir, ignore_errors=True)
        raise

    return BuildResult(
        output_dir=output_path,
        pages=tuple(output_path / page_name for page_name in page_names),
        variants=discovery.variants,
        warnings=discovery.warnings,
    )

