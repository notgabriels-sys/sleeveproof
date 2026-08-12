"""Enable `python -m sleeveproof`."""

from .cli import main


if __name__ == "__main__":  # pragma: no cover - exercised by the Python runtime
    raise SystemExit(main())

