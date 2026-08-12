# Sleeveproof Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an offline Python CLI that turns a folder of cover-art variants into labelled, multi-page PNG contact sheets plus a review manifest and Markdown index.

**Architecture:** Keep discovery, page geometry, rendering, report generation, and command handling independent. The build orchestrator is the only module allowed to create final output; it writes into a temporary sibling directory and atomically renames it after rendering and reporting succeed.

**Tech Stack:** Python 3.11+, Pillow, pytest, Hatchling.

## Global Constraints

- Do not modify source artwork.
- Preserve aspect ratio; never crop thumbnails.
- Flatten alpha only into the configured matte colour.
- Support `.png`, `.jpg`, `.jpeg`, `.webp`, `.tif`, and `.tiff`.
- Default grid is 4 columns × 5 rows with a 360 px square thumbnail canvas.
- Output directory must not exist and must not be inside input directory.
- Runtime dependency is Pillow only; pytest is development-only.
- Keep terminal output factual and concise; use `warning` for skipped files.

---

## File structure

```text
sleeveproof/
├── sleeveproof/
│   ├── __init__.py
│   ├── __main__.py
│   ├── build.py
│   ├── cli.py
│   ├── discovery.py
│   ├── layout.py
│   ├── models.py
│   ├── render.py
│   └── report.py
├── tests/
│   ├── conftest.py
│   ├── test_build.py
│   ├── test_cli.py
│   ├── test_discovery.py
│   ├── test_layout.py
│   └── test_render.py
├── .gitignore
├── README.md
└── pyproject.toml
```

### Task 1: Project foundation and variant discovery

**Files:**

- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `sleeveproof/__init__.py`
- Create: `sleeveproof/__main__.py`
- Create: `sleeveproof/models.py`
- Create: `sleeveproof/discovery.py`
- Create: `tests/conftest.py`
- Create: `tests/test_discovery.py`

**Interfaces:**

- Produces `RenderConfig`, `Variant`, and `DiscoveryResult` dataclasses.
- Produces `discover_variants(input_dir: Path) -> DiscoveryResult`.
- `DiscoveryResult` has `variants: tuple[Variant, ...]` and
  `warnings: tuple[str, ...]`.
- `Variant` has `path: Path`, `relative_path: Path`, `width: int`,
  `height: int`, and `bytes: int`.

- [ ] **Step 1: Write failing natural-sort and metadata tests**

```python
def test_discover_variants_natural_sorts_and_reads_metadata(tmp_path):
    make_image(tmp_path / "FT010-v10.png", size=(3000, 3000))
    make_image(tmp_path / "FT010-v2.png", size=(1400, 1400))
    make_image(tmp_path / "nested" / "FT010-v01.jpg", size=(1080, 1350))

    result = discover_variants(tmp_path)

    assert [item.relative_path.as_posix() for item in result.variants] == [
        "FT010-v01.jpg", "FT010-v2.png", "FT010-v10.png",
    ]
    assert [(item.width, item.height) for item in result.variants] == [
        (1080, 1350), (1400, 1400), (3000, 3000),
    ]
```

- [ ] **Step 2: Add failing unsupported/corrupt-file tests**

```python
def test_discover_variants_skips_corrupt_and_unsupported_files(tmp_path):
    make_image(tmp_path / "usable.png")
    (tmp_path / "broken.jpg").write_bytes(b"not-an-image")
    (tmp_path / "notes.txt").write_text("ignore me")

    result = discover_variants(tmp_path)

    assert [item.relative_path.name for item in result.variants] == ["usable.png"]
    assert any("broken.jpg" in warning for warning in result.warnings)
```

- [ ] **Step 3: Run the focused tests and confirm failure**

Run: `pytest tests/test_discovery.py -q`

Expected: FAIL because `sleeveproof.discovery` does not exist.

- [ ] **Step 4: Implement data models and discovery**

```python
@dataclass(frozen=True)
class Variant:
    path: Path
    relative_path: Path
    width: int
    height: int
    bytes: int


def discover_variants(input_dir: Path) -> DiscoveryResult:
    """Return naturally ordered readable image files and warnings."""
```

Use `Image.open()` only to read metadata. Close every image with a context
manager. Use a tokenising natural-sort key that converts digit runs to
integers. Catch `UnidentifiedImageError` and `OSError` per candidate, adding a
warning without abandoning the rest of the batch.

- [ ] **Step 5: Run focused tests and the full suite**

Run: `pytest tests/test_discovery.py -q && pytest -q`

Expected: PASS.

- [ ] **Step 6: Commit the foundation**

```bash
git add pyproject.toml .gitignore sleeveproof tests
git commit -m "feat: discover artwork variants"
```

### Task 2: Deterministic layout and safe sheet rendering

**Files:**

- Create: `sleeveproof/layout.py`
- Create: `sleeveproof/render.py`
- Create: `tests/test_layout.py`
- Create: `tests/test_render.py`

**Interfaces:**

- Consumes `RenderConfig` and ordered `Variant` tuples.
- Produces `Placement(page: int, row: int, column: int, variant: Variant)`.
- Produces `paginate(variants: tuple[Variant, ...], config: RenderConfig) -> tuple[Placement, ...]`.
- Produces `render_page(placements: tuple[Placement, ...], config: RenderConfig, title: str) -> Image.Image`.

- [ ] **Step 1: Write failing pagination tests**

```python
def test_paginate_starts_a_second_page_after_default_capacity(variants):
    config = RenderConfig()
    placements = paginate(tuple(variants[:21]), config)

    assert placements[0].page == 1
    assert placements[19].page == 1
    assert placements[20].page == 2
    assert (placements[20].row, placements[20].column) == (0, 0)
```

- [ ] **Step 2: Write failing alpha/matting and containment tests**

```python
def test_render_page_flattens_transparent_pixels_on_configured_matte(tmp_path):
    source = make_image(tmp_path / "alpha.png", mode="RGBA", transparent=True)
    variant = read_variant(source, tmp_path)
    image = render_page((Placement(1, 0, 0, variant),), RenderConfig(columns=1, rows=1), "TEST")

    assert image.getpixel((80, 140))[:3] == (22, 24, 31)


def test_render_page_contains_non_square_artwork_without_crop(tmp_path):
    source = make_image(tmp_path / "wide.png", size=(1200, 600), edge_markers=True)
    variant = read_variant(source, tmp_path)
    image = render_page((Placement(1, 0, 0, variant),), RenderConfig(columns=1, rows=1), "TEST")

    assert marker_colours_are_visible(image)
```

- [ ] **Step 3: Run focused tests and confirm failure**

Run: `pytest tests/test_layout.py tests/test_render.py -q`

Expected: FAIL because page layout/rendering functions do not exist.

- [ ] **Step 4: Implement geometry and renderer**

```python
def paginate(variants: tuple[Variant, ...], config: RenderConfig) -> tuple[Placement, ...]:
    capacity = config.columns * config.rows
    return tuple(
        Placement(
            page=index // capacity + 1,
            row=(index % capacity) // config.columns,
            column=(index % capacity) % config.columns,
            variant=variant,
        )
        for index, variant in enumerate(variants)
    )
```

Use `ImageOps.exif_transpose()` before `convert("RGBA")`, composite alpha onto
the matte, then use `Image.thumbnail((thumb_size, thumb_size),
Image.Resampling.LANCZOS)` and paste the resized image centred in a square
thumbnail rectangle. Draw only readable filename and metadata labels beneath
the thumbnail; do not crop source pixels.

- [ ] **Step 5: Run focused tests and the full suite**

Run: `pytest tests/test_layout.py tests/test_render.py -q && pytest -q`

Expected: PASS.

- [ ] **Step 6: Commit rendering**

```bash
git add sleeveproof/layout.py sleeveproof/render.py tests/test_layout.py tests/test_render.py
git commit -m "feat: render paginated contact sheets"
```

### Task 3: Atomic build and review reports

**Files:**

- Create: `sleeveproof/build.py`
- Create: `sleeveproof/report.py`
- Create: `tests/test_build.py`

**Interfaces:**

- Consumes `input_dir: Path`, `output_dir: Path`, `title: str`, and
  `RenderConfig`.
- Produces `BuildResult(output_dir: Path, pages: tuple[Path, ...], variants:
  tuple[Variant, ...], warnings: tuple[str, ...])`.
- Produces `build_proof(...) -> BuildResult`.

- [ ] **Step 1: Write failing multi-page package tests**

```python
def test_build_writes_two_pages_manifest_and_index(tmp_path):
    source = make_variant_folder(tmp_path / "variants", count=21)
    output = tmp_path / "proof"

    result = build_proof(source, output, title="FATE THROUGH 010", config=RenderConfig())

    assert [page.name for page in result.pages] == [
        "fate-through-010-contact-sheet-01.png",
        "fate-through-010-contact-sheet-02.png",
    ]
    manifest = json.loads((output / "manifest.json").read_text())
    assert len(manifest["variants"]) == 21
    assert len(manifest["pages"]) == 2
    assert "FATE THROUGH 010" in (output / "INDEX.md").read_text()
```

- [ ] **Step 2: Write failing safety tests**

```python
def test_build_rejects_existing_or_nested_output_without_writing(tmp_path):
    source = make_variant_folder(tmp_path / "variants", count=1)
    existing = tmp_path / "existing-proof"
    existing.mkdir()

    with pytest.raises(BuildError, match="already exists"):
        build_proof(source, existing, title="Test", config=RenderConfig())

    with pytest.raises(BuildError, match="inside the input directory"):
        build_proof(source, source / "proof", title="Test", config=RenderConfig())
```

- [ ] **Step 3: Run focused tests and confirm failure**

Run: `pytest tests/test_build.py -q`

Expected: FAIL because build/report modules do not exist.

- [ ] **Step 4: Implement atomic orchestration and reports**

```python
def build_proof(input_dir: Path, output_dir: Path, title: str, config: RenderConfig) -> BuildResult:
    validate_output_path(input_dir, output_dir)
    discovery = discover_variants(input_dir)
    if not discovery.variants:
        raise BuildError("no readable supported image files found")
    temp_dir = Path(tempfile.mkdtemp(prefix=f".{output_dir.name}-", dir=output_dir.parent))
    try:
        # render pages, write manifest and index into temp_dir
        temp_dir.replace(output_dir)
    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
```

`manifest.json` must include `input_dir`, `title`, `settings`, `pages`,
`variants`, and `warnings`. Every variant entry must include `file`, `width`,
`height`, `bytes`, `page`, `row`, and `column`. `INDEX.md` must use a compact
table with the sequence number, file, dimensions, weight, and page.

- [ ] **Step 5: Run focused tests and the full suite**

Run: `pytest tests/test_build.py -q && pytest -q`

Expected: PASS.

- [ ] **Step 6: Commit output package support**

```bash
git add sleeveproof/build.py sleeveproof/report.py tests/test_build.py
git commit -m "feat: build atomic proof packages"
```

### Task 4: Command-line UX, documentation, and end-to-end verification

**Files:**

- Create: `sleeveproof/cli.py`
- Create: `README.md`
- Create: `tests/test_cli.py`
- Modify: `sleeveproof/__main__.py`

**Interfaces:**

- Provides `main(argv: Sequence[str] | None = None) -> int`.
- Exposes the `sleeveproof` console script through `pyproject.toml`.
- Calls `build_proof()` and prints output page count, variant count, warning
  count, and absolute output path.

- [ ] **Step 1: Write failing CLI tests**

```python
def test_cli_build_creates_package(tmp_path, capsys):
    source = make_variant_folder(tmp_path / "variants", count=1)
    output = tmp_path / "proof"

    code = main(["build", str(source), "--output", str(output), "--title", "FT010"])

    assert code == 0
    assert (output / "manifest.json").is_file()
    assert "1 variant" in capsys.readouterr().out


def test_cli_rejects_invalid_grid_values(tmp_path, capsys):
    source = make_variant_folder(tmp_path / "variants", count=1)
    code = main(["build", str(source), "--output", str(tmp_path / "proof"), "--columns", "0"])

    assert code == 2
    assert "columns" in capsys.readouterr().err
```

- [ ] **Step 2: Run focused tests and confirm failure**

Run: `pytest tests/test_cli.py -q`

Expected: FAIL because `sleeveproof.cli` does not exist.

- [ ] **Step 3: Implement CLI and documentation**

```python
parser = argparse.ArgumentParser(
    prog="sleeveproof",
    description="Turn cover-art variants into labelled review contact sheets.",
)
build = subparsers.add_parser("build", help="write a new proof package")
build.add_argument("input_dir", type=Path)
build.add_argument("-o", "--output", required=True, type=Path)
build.add_argument("--title")
build.add_argument("--columns", type=positive_grid_value, default=4)
build.add_argument("--rows", type=positive_grid_value, default=5)
build.add_argument("--thumb-size", type=thumb_size, default=360)
```

Document setup with `uv venv && uv pip install -e '.[dev]'`, a quick build
example, all output files, safety behaviour, and `pytest` verification.

- [ ] **Step 4: Run all tests and a real temporary smoke build**

Run:

```bash
pytest -q
python -m sleeveproof build /tmp/variants --output /tmp/proof --title "FT010"
```

Expected: all tests pass; the output has at least one `contact-sheet-01.png`,
`manifest.json`, and `INDEX.md`.

- [ ] **Step 5: Commit the usable CLI**

```bash
git add sleeveproof/cli.py sleeveproof/__main__.py README.md tests/test_cli.py pyproject.toml
git commit -m "feat: add Sleeveproof command-line workflow"
```

## Self-review

- Scope: all acceptance criteria have a corresponding task: discovery (Task 1),
  rendering/pagination (Task 2), safe package/report output (Task 3), and user
  interface/documentation (Task 4).
- Placeholder scan: no TODO/TBD or vague implementation steps remain.
- Type consistency: `Variant`, `RenderConfig`, `Placement`, `DiscoveryResult`,
  and `BuildResult` are introduced before later tasks consume them.
- Safety: output validation and temporary sibling directory creation are tested
  before any command-line write path is exposed.

