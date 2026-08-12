from __future__ import annotations

from sleeveproof.cli import main


def test_cli_build_creates_package(tmp_path, capsys, make_image):
    source = tmp_path / "variants"
    make_image(source / "FT010-v01.png")
    output = tmp_path / "proof"

    code = main(["build", str(source), "--output", str(output), "--title", "FT010"])

    captured = capsys.readouterr()
    assert code == 0
    assert (output / "manifest.json").is_file()
    assert "1 variant" in captured.out
    assert str(output.resolve()) in captured.out
    assert captured.err == ""


def test_cli_rejects_invalid_grid_values(tmp_path, capsys, make_image):
    source = tmp_path / "variants"
    make_image(source / "FT010-v01.png")

    code = main(["build", str(source), "--output", str(tmp_path / "proof"), "--columns", "0"])

    captured = capsys.readouterr()
    assert code == 2
    assert "columns" in captured.err


def test_cli_rejects_non_hex_colour_values(tmp_path, capsys, make_image):
    source = tmp_path / "variants"
    make_image(source / "FT010-v01.png")

    code = main(
        [
            "build",
            str(source),
            "--output",
            str(tmp_path / "proof"),
            "--background",
            "black",
        ]
    )

    captured = capsys.readouterr()
    assert code == 2
    assert "background" in captured.err

