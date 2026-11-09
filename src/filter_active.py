"""Filtro de trabajadores activos en una semana ISO."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any


EXCLUDE_NAMES = {
    "MARIA ISABEL MEJIAS JIMENEZ",
    "CONSOLACION RIOJA VELA",
    "EDELMIRA",
    "MARIA JOSE",
}


def parse_date(value: str | None) -> date | None:
    if not value or value == "-":
        return None
    return datetime.strptime(value, "%d-%m-%Y").date()


def week_bounds(year: int, week: int) -> tuple[date, date]:
    start = date.fromisocalendar(year, week, 1)
    end = date.fromisocalendar(year, week, 7)
    return start, end


def short_name(full_name: str) -> str:
    parts = full_name.split()
    if len(parts) <= 2:
        return full_name
    # Nombre + primer apellido (estilo referente)
    return f"{parts[0]} {parts[1]}"


def is_active_in_week(worker: dict[str, Any], week_start: date, week_end: date) -> bool:
    if worker.get("role") == "admin":
        return False
    if worker.get("name") in EXCLUDE_NAMES:
        return False
    if worker.get("hours_contract") is None:
        return False

    start = parse_date(worker.get("start"))
    end = parse_date(worker.get("end"))
    if start is None:
        return False
    if start > week_end:
        return False
    if end is not None and end < week_start:
        return False
    return True


def filter_active_workers(
    workers: list[dict[str, Any]],
    year: int,
    week: int,
) -> list[dict[str, Any]]:
    """Devuelve riders activos en la semana, uno por persona (periodo vigente)."""
    week_start, week_end = week_bounds(year, week)
    by_name: dict[str, dict[str, Any]] = {}

    for worker in workers:
        if not is_active_in_week(worker, week_start, week_end):
            continue
        name = worker["name"]
        start = parse_date(worker["start"])
        assert start is not None
        current = by_name.get(name)
        if current is None or start > parse_date(current["start"]):  # type: ignore[operator]
            by_name[name] = {
                **worker,
                "display_name": short_name(name),
                "hours_contract": float(worker["hours_contract"]),
            }

    active = sorted(by_name.values(), key=lambda w: w["display_name"])
    return active
