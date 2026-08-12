from __future__ import annotations

import json
from pathlib import Path

import pytest

from sleeveproof.build import BuildError, build_proof
from sleeveproof.models import RenderConfig


def make_variant_folder(make_image, path: Path, count: int) -> Path:
    for index in range(1, count + 1):
        make_image(path / f"FT010-v{index:02d}.png", size=(800, 800))
    return path


def test_build_writes_two_pages_manifest_and_index(tmp_path, make_image):
    source = make_variant_folder(make_image, tmp_path / "variants", count=21)
    output = tmp_path / "proof"

    result = build_proof(source, output, title="FATE THROUGH 010", config=RenderConfig(thumb_size=96))

    assert [page.name for page in result.pages] == [
        "fate-through-010-contact-sheet-01.png",
        "fate-through-010-contact-sheet-02.png",
    ]
    assert all(page.is_file() for page in result.pages)
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["title"] == "FATE THROUGH 010"
    assert manifest["input_dir"] == str(source.resolve())
    assert manifest["pages"] == [page.name for page in result.pages]
    assert len(manifest["variants"]) == 21
    assert manifest["variants"][0] == {
        "number": 1,
        "file": "FT010-v01.png",
        "width": 800,
        "height": 800,
        "bytes": (source / "FT010-v01.png").stat().st_size,
        "page": 1,
        "row": 1,
        "column": 1,
    }
    assert manifest["variants"][-1]["page"] == 2
    assert "FATE THROUGH 010" in (output / "INDEX.md").read_text(encoding="utf-8")


def test_build_rejects_existing_or_nested_output_without_writing(tmp_path, make_image):
    source = make_variant_folder(make_image, tmp_path / "variants", count=1)
    existing = tmp_path / "existing-proof"
    existing.mkdir()

    with pytest.raises(BuildError, match="already exists"):
        build_proof(source, existing, title="Test", config=RenderConfig(thumb_size=96))

    nested = source / "proof"
    with pytest.raises(BuildError, match="inside the input directory"):
        build_proof(source, nested, title="Test", config=RenderConfig(thumb_size=96))

    assert list(existing.iterdir()) == []
    assert not nested.exists()


def test_build_keeps_source_unchanged_and_reports_discovery_warnings(tmp_path, make_image):
    source = make_variant_folder(make_image, tmp_path / "variants", count=1)
    source_image = source / "FT010-v01.png"
    before = source_image.read_bytes()
    (source / "broken.jpg").write_bytes(b"not-an-image")
    output = tmp_path / "proof"

    result = build_proof(source, output, title="FT010", config=RenderConfig(thumb_size=96))

    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert source_image.read_bytes() == before
    assert result.warnings == tuple(manifest["warnings"])
    assert any("broken.jpg" in warning for warning in manifest["warnings"])
    assert "broken.jpg" in (output / "INDEX.md").read_text(encoding="utf-8")


def test_build_rejects_a_folder_with_no_readable_supported_images(tmp_path):
    source = tmp_path / "variants"
    source.mkdir()
    output = tmp_path / "proof"

    with pytest.raises(BuildError, match="no readable supported image files"):
        build_proof(source, output, title="Test", config=RenderConfig(thumb_size=96))

    assert not output.exists()

