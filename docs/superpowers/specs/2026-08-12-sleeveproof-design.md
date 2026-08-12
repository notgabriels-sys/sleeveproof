# Sleeveproof Design

## Purpose

Sleeveproof is an offline command-line tool for reviewing batches of album-art
variants. It creates a compact, dark contact-sheet pack from a folder of image
files, so a producer, label, or collaborator can compare versions without
opening each file individually.

It complements `coverforge`: Coverforge prepares a chosen master for delivery;
Sleeveproof helps choose that master in the first place.

## User workflow

```sh
sleeveproof build ./FT010-variants \
  --output ./FT010-proof \
  --title "FATE THROUGH 010" \
  --columns 4 --rows 5
```

The command writes a new output directory containing one or more PNG contact
sheets, `manifest.json`, and `INDEX.md`. It does not alter the source images.

## Scope

### Included

- Discover PNG, JPEG, WebP, TIFF, and TIFF-family source files recursively.
- Natural-sort filenames, so `v2` appears before `v10`.
- Preserve each variant's aspect ratio: thumbnails are contained, never cropped.
- Bake EXIF orientation and flatten alpha onto an explicit matte colour.
- Render a dark, legible grid with sequence number, filename, dimensions, and
  source size under every thumbnail.
- Split large batches into predictable numbered pages.
- Write a machine-readable manifest and a Markdown index alongside the sheets.
- Refuse dangerous output paths: an output directory must not already exist and
  must not live inside the source directory.
- Use a temporary sibling output directory, then rename it only after all pages
  and reports have been written successfully.

### Excluded

- Editing artwork, applying colour grading, or altering source files.
- Automatic aesthetic ranking or AI-generated recommendations.
- Cloud upload, user accounts, browser control, or platform API integration.
- PDF export in the first version; PNG pages are universally viewable and avoid
  uncertain print/pagination behaviour.

## Interface

`sleeveproof build INPUT_DIR --output OUTPUT_DIR` is the only write command.

Options:

- `--title TEXT`: printed in the sheet header and reports; defaults to the
  input directory name.
- `--columns N`: grid columns, default `4`, valid `1..12`.
- `--rows N`: grid rows per page, default `5`, valid `1..12`.
- `--thumb-size PX`: square thumbnail canvas, default `360`, valid `96..1200`.
- `--background #RRGGBB`: page background, default `#101116`.
- `--matte #RRGGBB`: alpha-flattening and thumbnail background, default
  `#16181f`.
- `--label-colour #RRGGBB`: text colour, default `#ece7dd`.

The command exits `0` only when a complete output package exists. It exits `2`
for invalid arguments, unreadable input, no supported images, or unsafe output
paths. Individual unreadable image files are skipped and recorded as warnings
when at least one usable image remains.

## Output contract

For an input title slugged as `fate-through-010`:

```text
FT010-proof/
├── fate-through-010-contact-sheet-01.png
├── fate-through-010-contact-sheet-02.png   # only when needed
├── INDEX.md
└── manifest.json
```

`manifest.json` contains the input path, render settings, warning records,
page filenames, and one item per usable variant: relative filename, dimensions,
bytes, page number, grid row, and grid column.

`INDEX.md` contains the title, source directory, settings, page list, skipped
files, and a numbered variant table. It is intended for a review email or a
release folder handoff.

## Architecture

The package is deliberately split by responsibility:

| Module | Responsibility |
| --- | --- |
| `models.py` | Immutable configuration, variant, placement, and result data. |
| `discovery.py` | Recursive discovery, natural sorting, image metadata, warnings. |
| `layout.py` | Grid geometry and deterministic page/row/column placements. |
| `render.py` | Pillow image normalization, thumbnail containment, and page drawing. |
| `report.py` | `manifest.json` and `INDEX.md` serialization. |
| `build.py` | Safe atomic build orchestration. |
| `cli.py` | Argument parsing, errors, and terminal summary. |

All source image opening uses Pillow. No metadata is written back to source
files. Pillow is the only runtime dependency; pytest is development-only.

## Acceptance criteria

- A folder of 1–20 square and non-square PNG/JPEG/WebP/TIFF files creates one
  contact sheet with correct natural order and no cropped artwork.
- A folder of 21 images with the default 4×5 grid creates two numbered pages.
- Transparent images are flattened onto the requested matte rather than a
  silent white background.
- Corrupt or unsupported files do not crash a usable batch; they appear in the
  warnings and report.
- An empty/unsupported input directory, an existing output directory, and an
  output directory nested inside input all fail before any final output exists.
- The manifest and index accurately list every rendered item and warning.
- Unit and end-to-end tests pass with `pytest`.

