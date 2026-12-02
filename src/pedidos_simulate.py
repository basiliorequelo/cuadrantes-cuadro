"""Reparto de pedidos semanales según horas de fichaje."""

from __future__ import annotations

import hashlib
import json
import math
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from .build import DATA
from .fichaje_simulate import simulate_fichaje

PEDIDOS_DIR = DATA / "pedidos"

DEFAULT_MEDIA = 2.0
DEFAULT_OSCILACION_PCT = 10.0


def _seed_for(*parts: Any) -> int:
    raw = "|".join(str(p) for p in parts).encode("utf-8")
    return int(hashlib.sha256(raw).hexdigest()[:16], 16)


def _parse_dt(value: str) -> datetime:
    # "dd-mm-YYYY HH:MM:SS"
    return datetime.strptime(value, "%d-%m-%Y %H:%M:%S")


def _fmt_dt(dt: datetime) -> str:
    return dt.strftime("%d-%m-%Y %H:%M:%S")


def _fmt_day(dt: datetime) -> str:
    return dt.strftime("%d-%m-%Y")


def largest_remainder(weights: list[float], total: int) -> list[int]:
    """Asigna enteros que suman exactamente `total` por resto mayor."""
    if total <= 0 or not weights:
        return [0] * len(weights)
    positive = [max(0.0, w) for w in weights]
    s = sum(positive)
    if s <= 0:
        # repartir uniforme
        base = total // len(positive)
        out = [base] * len(positive)
        for i in range(total - sum(out)):
            out[i % len(out)] += 1
        return out
    raw = [total * w / s for w in positive]
    floors = [int(math.floor(x)) for x in raw]
    rem = total - sum(floors)
    order = sorted(
        range(len(raw)),
        key=lambda i: (raw[i] - floors[i], positive[i], -i),
        reverse=True,
    )
    for i in order[:rem]:
        floors[i] += 1
    return floors


def oscillation_factor(
    name: str, year: int, week: int, oscilacion_pct: float
) -> float:
    """Factor estable 1±oscilación para la misma persona/semana."""
    if oscilacion_pct <= 0:
        return 1.0
    rng = random.Random(_seed_for("osc", name, year, week))
    sign = -1.0 if rng.random() < 0.5 else 1.0
    magnitude = rng.uniform(0.0, oscilacion_pct / 100.0)
    return 1.0 + sign * magnitude


# Tiempo de reparto realista: media ~8.5 min, techo 11 min
DELIVERY_MIN_SEC = 6 * 60 + 30  # 6.5 min
DELIVERY_MODE_SEC = 8 * 60 + 30  # moda 8.5 → media ~8–9
DELIVERY_MAX_SEC = 11 * 60  # como mucho 11 min


def _fmt_duration(seconds: float) -> str:
    total = max(0, int(round(seconds)))
    mm, ss = divmod(total, 60)
    hh, mm = divmod(mm, 60)
    return f"{hh:02d}:{mm:02d}:{ss:02d}"


def _sample_delivery_seconds(rng: random.Random) -> float:
    """Triangular centrada en 8.5 min, acotada a [6.5, 11]."""
    return rng.triangular(DELIVERY_MIN_SEC, DELIVERY_MAX_SEC, DELIVERY_MODE_SEC)


def _split_idle(total_idle: float, n_gaps: int, rng: random.Random) -> list[float]:
    """Reparte el tiempo muerto en huecos (antes/entre/después) sin solapes."""
    if n_gaps <= 0:
        return []
    if total_idle <= 0:
        return [0.0] * n_gaps
    weights = [rng.random() + 0.15 for _ in range(n_gaps)]
    s = sum(weights)
    return [total_idle * w / s for w in weights]


def place_orders_in_sessions(
    sessions: list[dict[str, Any]],
    n_orders: int,
    *,
    name: str,
    year: int,
    week: int,
) -> list[dict[str, Any]]:
    """Coloca pedidos dentro de cada sesión firmada.

    - Tiempo de reparto: media ~8–9 min, máximo 11 min.
    - El rider no reparte sin parar: hay huecos libres entre pedidos.
    - hora_dia / hora_entrega siempre dentro de la firma.
    """
    if n_orders <= 0 or not sessions:
        return []
    durations = [max(float(s.get("horas") or 0), 0.0) for s in sessions]
    counts = largest_remainder(durations, n_orders)
    orders: list[dict[str, Any]] = []
    for sess, count in zip(sessions, counts):
        if count <= 0:
            continue
        start = _parse_dt(sess["fecha_inicio"])
        end = _parse_dt(sess["fecha_fin"])
        span = max((end - start).total_seconds(), 1.0)
        rng = random.Random(
            _seed_for("sess_pedidos", name, year, week, sess["fecha_inicio"], count)
        )

        # Capacidad: no caben más pedidos de los que permiten 11 min + algo de hueco
        max_fit = max(1, int(span // (DELIVERY_MAX_SEC + 90)))
        count = min(count, max_fit)

        delivery_secs = [_sample_delivery_seconds(rng) for _ in range(count)]
        busy = sum(delivery_secs)
        # Margen mínimo de ocio: al menos ~35% del turno libre (o lo que sobre)
        min_idle_ratio = 0.35
        target_busy = min(busy, span * (1.0 - min_idle_ratio))
        if busy > target_busy + 1 and busy > 0:
            scale = target_busy / busy
            delivery_secs = [
                max(DELIVERY_MIN_SEC, min(DELIVERY_MAX_SEC, d * scale))
                for d in delivery_secs
            ]
            busy = sum(delivery_secs)

        # Si aún no caben, recorta el último / reduce pedidos
        while count > 0 and busy + 30 > span:
            count -= 1
            delivery_secs = delivery_secs[:count]
            busy = sum(delivery_secs)
        if count <= 0:
            continue

        idle_total = max(span - busy, 0.0)
        gaps = _split_idle(idle_total, count + 1, rng)

        cursor = start
        for i, delivery_sec in enumerate(delivery_secs):
            cursor = cursor + timedelta(seconds=gaps[i])
            hora_dia = cursor
            hora_entrega = hora_dia + timedelta(seconds=delivery_sec)
            if hora_entrega > end:
                hora_entrega = end
                hora_dia = max(start, hora_entrega - timedelta(seconds=delivery_sec))
            if hora_entrega <= hora_dia:
                continue
            if hora_dia < start or hora_entrega > end:
                continue
            real_sec = (hora_entrega - hora_dia).total_seconds()
            orders.append(
                {
                    "dia": _fmt_day(hora_dia),
                    "hora_dia": _fmt_dt(hora_dia),
                    "hora_entrega": _fmt_dt(hora_entrega),
                    "tiempo_reparto": _fmt_duration(real_sec),
                    "tiempo_reparto_min": round(real_sec / 60.0, 2),
                    "fecha_pedido": _fmt_dt(hora_dia),
                    "fecha_inicio_firma": sess["fecha_inicio"],
                    "fecha_fin_firma": sess["fecha_fin"],
                    "session_horas": float(sess["horas"]),
                    "solapado": False,
                }
            )
            cursor = hora_entrega
    orders.sort(key=lambda o: _parse_dt(o["hora_dia"]))
    return apply_double_delivery_overlaps(orders, name=name, year=year, week=week)


def _force_overlap_with_prev(
    cur: dict[str, Any],
    prev: dict[str, Any],
    rng: random.Random,
) -> bool:
    """Mueve `cur` para que pise el intervalo de `prev` (mismo turno)."""
    prev_start = _parse_dt(prev["hora_dia"])
    prev_end = _parse_dt(prev["hora_entrega"])
    sess_end = _parse_dt(cur["fecha_fin_firma"])
    sess_start = _parse_dt(cur["fecha_inicio_firma"])
    duration = float(cur.get("tiempo_reparto_min") or 8.5) * 60.0
    duration = max(DELIVERY_MIN_SEC, min(DELIVERY_MAX_SEC, duration))
    offset = rng.uniform(90, 240)
    hora_dia = prev_start + timedelta(seconds=offset)
    if hora_dia >= prev_end - timedelta(seconds=20):
        hora_dia = prev_start + timedelta(
            seconds=max(60.0, (prev_end - prev_start).total_seconds() * 0.35)
        )
    hora_entrega = hora_dia + timedelta(seconds=duration)
    if hora_entrega > sess_end:
        hora_entrega = sess_end
        hora_dia = max(sess_start, hora_entrega - timedelta(seconds=duration))
    if not (sess_start <= hora_dia < hora_entrega <= sess_end):
        return False
    if not (hora_dia < prev_end and hora_entrega > prev_start):
        hora_dia = min(prev_end - timedelta(seconds=90), prev_start + timedelta(seconds=120))
        if hora_dia <= prev_start:
            hora_dia = prev_start + timedelta(seconds=60)
        hora_entrega = min(sess_end, hora_dia + timedelta(seconds=duration))
        if hora_entrega <= hora_dia or hora_dia >= prev_end:
            return False
    real_sec = (hora_entrega - hora_dia).total_seconds()
    cur["hora_dia"] = _fmt_dt(hora_dia)
    cur["hora_entrega"] = _fmt_dt(hora_entrega)
    cur["tiempo_reparto"] = _fmt_duration(real_sec)
    cur["tiempo_reparto_min"] = round(real_sec / 60.0, 2)
    cur["fecha_pedido"] = _fmt_dt(hora_dia)
    cur["dia"] = _fmt_day(hora_dia)
    cur["solapado"] = True
    return True


def apply_double_delivery_overlaps(
    orders: list[dict[str, Any]],
    *,
    name: str,
    year: int,
    week: int,
) -> list[dict[str, Any]]:
    """Solapa ~1 de cada 7 pedidos con otro del mismo turno (doble reparto)."""
    if len(orders) < 2:
        return orders
    ordered = sorted(orders, key=lambda o: _parse_dt(o["hora_dia"]))
    rng = random.Random(_seed_for("doble", name, year, week, len(ordered)))

    # 1) Cada 7ª entrada del informe del rider
    for i in range(6, len(ordered), 7):
        cur = ordered[i]
        prev = None
        for j in range(i - 1, -1, -1):
            if ordered[j].get("fecha_inicio_firma") == cur.get("fecha_inicio_firma"):
                prev = ordered[j]
                break
        if prev is None:
            continue
        _force_overlap_with_prev(cur, prev, rng)

    # 2) Completar hasta ~1/7 del total del rider usando pares de la misma sesión
    target = max(1, len(ordered) // 7) if len(ordered) >= 7 else (1 if len(ordered) >= 4 else 0)
    by_sess: dict[str, list[dict[str, Any]]] = {}
    for o in ordered:
        by_sess.setdefault(str(o.get("fecha_inicio_firma")), []).append(o)
    for sess_orders in by_sess.values():
        sess_orders.sort(key=lambda o: _parse_dt(o["hora_dia"]))
        for i in range(1, len(sess_orders)):
            if sum(1 for x in ordered if x.get("solapado")) >= target:
                break
            cur = sess_orders[i]
            if cur.get("solapado"):
                continue
            # Preferir índices múltiplos de ~7, si no, ir rellenando
            if i % 7 != 0 and sum(1 for x in ordered if x.get("solapado")) > 0:
                # ya hay alguno: solo seguir en huecos 7,14…
                if (i + 1) % 7 != 0:
                    continue
            _force_overlap_with_prev(cur, sess_orders[i - 1], rng)

    ordered.sort(key=lambda o: _parse_dt(o["hora_dia"]))
    return ordered


def group_orders_by_day(
    orders: list[dict[str, Any]],
    sessions: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Agrupa pedidos por día con resumen (pedidos, horas servicio, media)."""
    hours_by_day: dict[str, float] = {}
    for sess in sessions:
        day = sess.get("dia") or _fmt_day(_parse_dt(sess["fecha_inicio"]))
        hours_by_day[day] = hours_by_day.get(day, 0.0) + float(sess.get("horas") or 0)

    by_day: dict[str, list[dict[str, Any]]] = {}
    for order in orders:
        by_day.setdefault(order["dia"], []).append(order)

    days_out: list[dict[str, Any]] = []
    for day in sorted(by_day.keys(), key=lambda d: datetime.strptime(d, "%d-%m-%Y")):
        day_orders = by_day[day]
        horas = round(hours_by_day.get(day, 0.0), 4)
        n = len(day_orders)
        days_out.append(
            {
                "dia": day,
                "pedidos": n,
                "horas_servicio": horas,
                "media_pedidos_hora": round(n / horas, 4) if horas else 0.0,
                "orders": day_orders,
            }
        )
    return days_out


def allocate_pedidos(
    fichaje_payload: dict[str, Any],
    *,
    media: float | None = None,
    total_pedidos: int | None = None,
    oscilacion_pct: float = DEFAULT_OSCILACION_PCT,
) -> dict[str, Any]:
    year = int(fichaje_payload["year"])
    week = int(fichaje_payload["week"])
    riders = list(fichaje_payload.get("riders") or [])
    total_hours = round(sum(float(r.get("fichaje_hours") or 0) for r in riders), 4)

    if total_pedidos is not None:
        total_pedidos = int(max(0, total_pedidos))
        use_media = (total_pedidos / total_hours) if total_hours > 0 else float(media or 0)
    else:
        use_media = DEFAULT_MEDIA if media is None else float(media)
        total_pedidos = int(round(max(0.0, use_media) * total_hours))

    osc = max(0.0, float(oscilacion_pct))
    weights: list[float] = []
    factors: list[float] = []
    for r in riders:
        hours = float(r.get("fichaje_hours") or 0)
        name = str(r.get("name") or r.get("display_name") or r.get("id"))
        factor = oscillation_factor(name, year, week, osc)
        factors.append(factor)
        weights.append(hours * factor)

    counts = largest_remainder(weights, total_pedidos)
    riders_out: list[dict[str, Any]] = []
    for r, count, factor in zip(riders, counts, factors):
        name = str(r.get("name") or r.get("display_name") or r.get("id"))
        sessions = r.get("sessions") or []
        orders = place_orders_in_sessions(
            sessions, count, name=name, year=year, week=week
        )
        placed = len(orders)
        fichaje_h = float(r.get("fichaje_hours") or 0)
        days = group_orders_by_day(orders, sessions)
        riders_out.append(
            {
                "id": r["id"],
                "name": r.get("name"),
                "display_name": r.get("display_name"),
                "fichaje_hours": fichaje_h,
                "horas_servicio": fichaje_h,
                "weight_factor": round(factor, 4),
                "pedidos": placed,
                "pedidos_por_hora": round(placed / fichaje_h, 4) if fichaje_h else 0.0,
                "media_pedidos_hora": round(placed / fichaje_h, 4) if fichaje_h else 0.0,
                "orders": orders,
                "days": days,
                "sessions": sessions,
            }
        )

    assigned = sum(r["pedidos"] for r in riders_out)
    return {
        "year": year,
        "week": week,
        "extra_hours_pct": fichaje_payload.get("extra_hours_pct", 0),
        "week_start": fichaje_payload.get("week_start"),
        "week_end": fichaje_payload.get("week_end"),
        "generated_at": fichaje_payload.get("generated_at"),
        "media": round(use_media, 4),
        "oscilacion_pct": osc,
        "total_pedidos": assigned,
        "total_fichaje_hours": total_hours,
        "riders": riders_out,
    }


def save_pedidos_json(payload: dict[str, Any], path: Path | None = None) -> Path:
    PEDIDOS_DIR.mkdir(parents=True, exist_ok=True)
    out = path or (PEDIDOS_DIR / f"semana_{payload['week']}_{payload['year']}.json")
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def build_pedidos_from_cuadrante(
    data: dict[str, Any],
    *,
    media: float | None = None,
    total_pedidos: int | None = None,
    oscilacion_pct: float = DEFAULT_OSCILACION_PCT,
) -> dict[str, Any]:
    fichaje = simulate_fichaje(data)
    return allocate_pedidos(
        fichaje,
        media=media,
        total_pedidos=total_pedidos,
        oscilacion_pct=oscilacion_pct,
    )
