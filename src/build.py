"""Construcción compartida del cuadrante (CLI + preview)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .allocate_shifts import allocate_shifts, format_hours
from .filter_active import filter_active_workers, week_bounds
from .render_html import render_cuadrante_html

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "output"


def load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def output_stem(week: int, year: int, extra_hours_pct: float) -> str:
    base = f"semana_{week}_{year}"
    if extra_hours_pct and extra_hours_pct > 0:
        pct = f"{extra_hours_pct:g}".replace(".", "_")
        return f"{base}_pct{pct}"
    return base


def build_cuadrante(year: int, week: int, extra_hours_pct: float = 0.0) -> dict[str, Any]:
    if extra_hours_pct < 0:
        raise ValueError("extra_hours_pct debe ser >= 0")
    workers = load_json(DATA / "workers.json")
    locales = load_json(DATA / "locales.json")
    active = filter_active_workers(workers, year, week)
    if not active:
        raise ValueError(f"No hay riders activos en semana {week} de {year}")
    return allocate_shifts(
        active,
        locales,
        year=year,
        week=week,
        extra_hours_pct=extra_hours_pct,
    )


def export_cuadrante(
    data: dict[str, Any],
    output_dir: Path | None = None,
) -> tuple[Path, Path]:
    out_dir = output_dir or OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = output_stem(data["week"], data["year"], data["extra_hours_pct"])
    html_path = out_dir / f"{stem}.html"
    json_path = out_dir / f"{stem}_shifts.json"
    html_path.write_text(render_cuadrante_html(data), encoding="utf-8")
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return html_path, json_path


def print_summary(data: dict[str, Any]) -> None:
    week_start, week_end = week_bounds(data["year"], data["week"])
    print(f"Semana {data['week']} · {data['year']} ({week_start} → {week_end})")
    print(f"Riders activos: {data['totals']['riders']}")
    print(
        f"Horas contrato / objetivo / asignadas: "
        f"{data['totals']['contract_hours']:g} / "
        f"{data['totals']['target_hours']:g} / "
        f"{data['totals']['assigned_hours']:g}"
    )
    print(f"extra-hours-pct: {data['extra_hours_pct']:g}")
    print("Personas en turno (día/noche):")
    for i, p in enumerate(data["personas_en_turno"]):
        day = data["days"][i]
        print(f"  {day['name']} {day['label']}: {p['day']} / {p['night']}")
    print("Riders:")
    for r in data["riders"]:
        print(
            f"  #{r['id']:02d} {r['display_name']:<22} "
            f"cto={format_hours(r['hours_contract'])} "
            f"obj={format_hours(r['hours_target'])} "
            f"asig={r['hours_assigned_label']}"
        )
