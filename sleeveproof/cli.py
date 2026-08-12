"""Command-line interface for building Sleeveproof packages."""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Sequence
from pathlib import Path

from .build import BuildError, build_proof
from .models import RenderConfig


class _UsageError(Exception):
    """An argument error that can be rendered without raising SystemExit."""


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise _UsageError(message)


def _bounded_integer(name: str, minimum: int, maximum: int):
    def parse(value: str) -> int:
        try:
            number = int(value)
        except ValueError as error:
            raise argparse.ArgumentTypeError(f"{name} must be an integer") from error
        if not minimum <= number <= maximum:
            raise argparse.ArgumentTypeError(f"{name} must be between {minimum} and {maximum}")
        return number

    return parse


def _hex_colour(name: str):
    def parse(value: str) -> str:
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise argparse.ArgumentTypeError(f"{name} must be a #RRGGBB colour")
        return value.lower()

    return parse


def create_parser() -> argparse.ArgumentParser:
    """Create the command parser without reading or writing any files."""

    parser = _ArgumentParser(
        prog="sleeveproof",
        description="Turn cover-art variants into labelled review contact sheets.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="write a new proof package")
    build.add_argument("input_dir", type=Path, help="folder containing cover-art variants")
    build.add_argument("-o", "--output", required=True, type=Path, help="new proof package directory")
    build.add_argument("--title", help="sheet title; defaults to the input folder name")
    build.add_argument("--columns", type=_bounded_integer("columns", 1, 12), default=4)
    build.add_argument("--rows", type=_bounded_integer("rows", 1, 12), default=5)
    build.add_argument("--thumb-size", type=_bounded_integer("thumb-size", 96, 1200), default=360)
    build.add_argument("--background", type=_hex_colour("background"), default="#101116")
    build.add_argument("--matte", type=_hex_colour("matte"), default="#16181f")
    build.add_argument("--label-colour", type=_hex_colour("label-colour"), default="#ece7dd")
    return parser


def _plural(count: int, singular: str) -> str:
    return f"{count} {singular}" if count == 1 else f"{count} {singular}s"


def main(argv: Sequence[str] | None = None) -> int:
    """Run Sleeveproof and return a shell-friendly exit status."""

    parser = create_parser()
    try:
        arguments = parser.parse_args(argv)
    except _UsageError as error:
        print(parser.format_usage().rstrip(), file=sys.stderr)
        print(f"{parser.prog}: error: {error}", file=sys.stderr)
        return 2

    config = RenderConfig(
        columns=arguments.columns,
        rows=arguments.rows,
        thumb_size=arguments.thumb_size,
        background=arguments.background,
        matte=arguments.matte,
        label_colour=arguments.label_colour,
    )
    try:
        result = build_proof(
            arguments.input_dir,
            arguments.output,
            title=arguments.title or arguments.input_dir.name,
            config=config,
        )
    except (BuildError, OSError, ValueError) as error:
        print(f"sleeveproof: error: {error}", file=sys.stderr)
        return 2

    print(
        f"Created {_plural(len(result.pages), 'contact sheet')} from "
        f"{_plural(len(result.variants), 'variant')}."
    )
    for warning in result.warnings:
        print(warning, file=sys.stderr)
    print(f"Output: {result.output_dir}")
    return 0

