"""CLI: generar cuadrante semanal HTML + JSON."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .build import OUT, build_cuadrante, export_cuadrante, print_summary


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Genera cuadrante semanal TOP INNOVA")
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--week", type=int, required=True)
    p.add_argument(
        "--extra-hours-pct",
        type=float,
        default=0.0,
        help="Incremento %% sobre horas de contrato (default: 0)",
    )
    p.add_argument(
        "--output-dir",
        type=Path,
        default=OUT,
        help="Directorio de salida (default: output/)",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        data = build_cuadrante(args.year, args.week, args.extra_hours_pct)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    html_path, json_path = export_cuadrante(data, args.output_dir)
    print_summary(data)
    print(f"HTML: {html_path}")
    print(f"JSON: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
