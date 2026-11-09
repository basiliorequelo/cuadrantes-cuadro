"""Calendario laboral de Utrera (Sevilla): nacionales/AN + festivos locales."""

from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parents[1] / "data"
FESTIVOS_PATH = DATA / "festivos_utrera.json"

SUNDAY_INDEX = 6


@lru_cache(maxsize=1)
def _load_local_config() -> dict[str, Any]:
    with FESTIVOS_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def _andalucia_holidays(year: int) -> dict[date, str]:
    try:
        import holidays
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "Falta el paquete 'holidays'. Instala con: pip install holidays"
        ) from exc
    cal = holidays.country_holidays("ES", subdiv="AN", years=year)
    return {d: str(name) for d, name in cal.items()}


def _local_utrera_holidays(year: int) -> dict[date, str]:
    cfg = _load_local_config()
    by_year = cfg.get("locales_por_anio") or {}
    entries = by_year.get(str(year)) or cfg.get("locales_default") or []
    out: dict[date, str] = {}
    for mmdd, name in entries:
        month, day = (int(x) for x in str(mmdd).split("-"))
        out[date(year, month, day)] = str(name)
    return out


@lru_cache(maxsize=32)
def utrera_holidays(year: int) -> dict[date, str]:
    """Festivos aplicables en Utrera: ES-AN + 2 locales municipales."""
    merged = dict(_andalucia_holidays(year))
    for d, name in _local_utrera_holidays(year).items():
        # Local pisa si coincide (etiqueta más específica)
        merged[d] = name
    return merged


def holiday_name(d: date) -> str | None:
    return utrera_holidays(d.year).get(d)


def is_utrera_holiday(d: date) -> bool:
    return d in utrera_holidays(d.year)


def rules_day_index(weekday_index: int, d: date) -> int:
    """Índice de reglas de staffing: festivo → domingo."""
    if is_utrera_holiday(d):
        return SUNDAY_INDEX
    return weekday_index


def annotate_week_days(days: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Añade is_holiday, holiday_name y rules_as a cada día de la semana."""
    for day in days:
        d = day["date"]
        if not isinstance(d, date):
            d = date.fromisoformat(str(d))
            day["date"] = d
        name = holiday_name(d)
        day["is_holiday"] = name is not None
        day["holiday_name"] = name
        day["rules_as"] = rules_day_index(int(day["index"]), d)
    return days
