from __future__ import annotations

from sleeveproof.discovery import discover_variants


def test_discover_variants_natural_sorts_and_reads_metadata(tmp_path, make_image):
    make_image(tmp_path / "FT010-v10.png", size=(3000, 3000))
    make_image(tmp_path / "FT010-v2.png", size=(1400, 1400))
    make_image(tmp_path / "nested" / "FT010-v01.jpg", size=(1080, 1350))

    result = discover_variants(tmp_path)

    assert [item.relative_path.as_posix() for item in result.variants] == [
        "nested/FT010-v01.jpg",
        "FT010-v2.png",
        "FT010-v10.png",
    ]
    assert [(item.width, item.height) for item in result.variants] == [
        (1080, 1350),
        (1400, 1400),
        (3000, 3000),
    ]


def test_discover_variants_skips_corrupt_and_unsupported_files(tmp_path, make_image):
    make_image(tmp_path / "usable.png")
    (tmp_path / "broken.jpg").write_bytes(b"not-an-image")
    (tmp_path / "notes.txt").write_text("ignore me")

    result = discover_variants(tmp_path)

    assert [item.relative_path.name for item in result.variants] == ["usable.png"]
    assert any("broken.jpg" in warning for warning in result.warnings)

