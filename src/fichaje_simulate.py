"""Simulación local de fichaje a partir del cuadrante (±4–8%).

No toca Dashboard ni bases de producción: solo genera datos locales.
"""

from __future__ import annotations

import hashlib
import json
import random
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from .build import DATA, build_cuadrante

FICHAJE_DIR = DATA / "fichaje"

VARIATION_MIN = 0.04
VARIATION_MAX = 0.08
# Llegadas: menos variación que el apagado (minutos)
START_JITTER_MIN_M = -2
START_JITTER_MAX_M = 5


def _seed_for(*parts: Any) -> int:
    raw = "|".join(str(p) for p in parts).encode("utf-8")
    return int(hashlib.sha256(raw).hexdigest()[:16], 16)


def _variation_factor(seed: int) -> tuple[float, float]:
    """Devuelve (factor, variation_signed) con |var| en [4%, 8%]."""
    rng = random.Random(seed)
    magnitude = rng.uniform(VARIATION_MIN, VARIATION_MAX)
    sign = -1.0 if rng.random() < 0.5 else 1.0
    signed = sign * magnitude
    return 1.0 + signed, signed


def _start_jitter_seconds(seed: int) -> int:
    """Offset de llegada en segundos (menos variación que la duración)."""
    rng = random.Random(seed)
    minutes = rng.randint(START_JITTER_MIN_M, START_JITTER_MAX_M)
    seconds = rng.randint(0, 59)
    # minutos negativos: restar también segundos para no quedar “en punto”
    if minutes < 0:
        return minutes * 60 - seconds
    if minutes == 0:
        # a veces llega casi en punto (±29s)
        return rng.randint(-29, 45)
    return minutes * 60 + seconds


def _parse_hm(hm: str) -> tuple[int, int]:
    h, m = hm.split(":")
    return int(h), int(m)


def _combine(date_iso: str, hm: str) -> datetime:
    y, mo, d = (int(x) for x in date_iso.split("-"))
    hh, mm = _parse_hm(hm)
    return datetime(y, mo, d, hh, mm)


def _fmt_day(dt: datetime) -> str:
    return dt.strftime("%d-%m-%Y")


def _fmt_dt(dt: datetime) -> str:
    # Incluye segundos para que no queden todos “en punto”
    return dt.strftime("%d-%m-%Y %H:%M:%S")


def _day_iso(value: Any) -> str:
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def cron_stamp_for_week(week_end: str | date, year: int, week: int) -> str:
    """Fecha de cabecera: lunes siguiente a la semana, 00:00–00:03 con segundos random.

    Simula un cron que corre al empezar la semana siguiente.
    """
    if isinstance(week_end, str):
        end = date.fromisoformat(week_end)
    else:
        end = week_end
    monday_after = end + timedelta(days=1)
    rng = random.Random(_seed_for("cron", year, week, monday_after.isoformat()))
    # 00:00:00 .. 00:03:59
    total_sec = rng.randint(0, 3 * 60 + 59)
    mm, ss = divmod(total_sec, 60)
    stamp = datetime(monday_after.year, monday_after.month, monday_after.day, 0, mm, ss)
    # Estilo cercano al Excel real: d/m/yy H:MM:SS
    return f"{stamp.day}/{stamp.month}/{stamp.strftime('%y')} {stamp.hour}:{stamp.strftime('%M:%S')}"


def simulate_sessions_for_rider(
    rider: dict[str, Any], days: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    sessions: list[dict[str, Any]] = []
    name = rider.get("name") or rider.get("display_name") or ""
    for day_index, day_shifts in enumerate(rider.get("shifts_by_day") or []):
        if day_index >= len(days):
            break
        date_iso = _day_iso(days[day_index]["date"])
        for shift in day_shifts:
            start = shift["start"]
            end = shift["end"]
            hours = float(shift["hours"])
            kind = shift.get("kind", "day")
            seed_dur = _seed_for(name, date_iso, kind, start, "dur")
            seed_start = _seed_for(name, date_iso, kind, start, "start")
            factor, signed = _variation_factor(seed_dur)
            worked = round(hours * factor, 6)
            if worked < 0.25:
                worked = round(max(hours * 0.96, 0.25), 6)

            planned_start = _combine(date_iso, start)
            jitter_s = _start_jitter_seconds(seed_start)
            init_dt = planned_start + timedelta(seconds=jitter_s)
            end_dt = init_dt + timedelta(hours=worked)

            orig_end = _combine(date_iso, end)
            # No cruzar medianoche si el turno original era mismo día
            if end_dt.date() != init_dt.date() and orig_end.date() == planned_start.date():
                cap = init_dt.replace(hour=23, minute=30, second=0, microsecond=0)
                if cap <= init_dt:
                    cap = init_dt + timedelta(minutes=15)
                end_dt = min(end_dt, cap)
                worked = round((end_dt - init_dt).total_seconds() / 3600.0, 6)

            sessions.append(
                {
                    "dia": _fmt_day(init_dt),
                    "fecha_inicio": _fmt_dt(init_dt),
                    "fecha_fin": _fmt_dt(end_dt),
                    "horas": worked,
                    "hours_cuadrante": hours,
                    "variation_pct": round(signed * 100, 3),
                    "start_jitter_sec": jitter_s,
                    "kind": kind,
                    "locale": shift.get("locale"),
                    "date_iso": date_iso,
                }
            )
    return sessions


def simulate_fichaje(data: dict[str, Any]) -> dict[str, Any]:
    days = data["days"]
    riders_out: list[dict[str, Any]] = []
    for rider in data.get("riders", []):
        sessions = simulate_sessions_for_rider(rider, days)
        if not sessions:
            continue
        total_f = round(sum(s["horas"] for s in sessions), 4)
        total_c = round(sum(s["hours_cuadrante"] for s in sessions), 4)
        riders_out.append(
            {
                "id": rider["id"],
                "name": rider.get("name"),
                "display_name": rider.get("display_name"),
                "hours_contract": rider.get("hours_contract"),
                "hours_assigned": rider.get("hours_assigned"),
                "fichaje_hours": total_f,
                "cuadrante_hours": total_c,
                "delta_pct": round(((total_f / total_c) - 1) * 100, 3) if total_c else 0.0,
                "sessions": sessions,
            }
        )
    week_end = data.get("week_end")
    cron_at = cron_stamp_for_week(
        week_end or days[-1]["date"],
        int(data["year"]),
        int(data["week"]),
    )
    return {
        "year": data["year"],
        "week": data["week"],
        "extra_hours_pct": data.get("extra_hours_pct", 0),
        "week_start": data.get("week_start"),
        "week_end": week_end,
        "generated_at": cron_at,
        "variation": {"min_pct": VARIATION_MIN * 100, "max_pct": VARIATION_MAX * 100},
        "riders": riders_out,
    }


def save_fichaje_json(payload: dict[str, Any], path: Path | None = None) -> Path:
    FICHAJE_DIR.mkdir(parents=True, exist_ok=True)
    out = path or (FICHAJE_DIR / f"semana_{payload['week']}_{payload['year']}.json")
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def build_and_simulate(
    year: int, week: int, extra_hours_pct: float = 0.0
) -> dict[str, Any]:
    data = build_cuadrante(year, week, extra_hours_pct)
    return simulate_fichaje(data)
