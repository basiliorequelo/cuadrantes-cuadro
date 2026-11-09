"""Motor de reparto de turnos semanales."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, timedelta
from typing import Any

from .holidays_utrera import SUNDAY_INDEX, annotate_week_days


DAY_NAMES = [
    "LUNES",
    "MARTES",
    "MIERCOLES",
    "JUEVES",
    "VIERNES",
    "SABADO",
    "DOMINGO",
]

MONTH_ES = {
    1: "ene",
    2: "feb",
    3: "mar",
    4: "abr",
    5: "may",
    6: "jun",
    7: "jul",
    8: "ago",
    9: "sept",
    10: "oct",
    11: "nov",
    12: "dic",
}

# Rangos base personas en turno por día: (min, max) para día / noche.
# Los máximos se escalan según horas objetivo (nunca > HARD_CAP_PERSONAS).
# Jueves: "MIN 4" interpretado como noche (día max 3 no puede tener min 4).
SLOT_BOUNDS = {
    0: {"day": (1, 2), "night": (2, 4)},   # L
    1: {"day": (1, 2), "night": (2, 4)},   # M
    2: {"day": (1, 2), "night": (2, 4)},   # X
    3: {"day": (1, 3), "night": (4, 6)},   # J
    4: {"day": (2, 3), "night": (5, 8)},   # V
    5: {"day": (3, 6), "night": (7, 12)},  # S
    6: {"day": (6, 14), "night": (6, 14)}, # D
}

MIN_SLOTS = {d: {"day": b["day"][0], "night": b["night"][0]} for d, b in SLOT_BOUNDS.items()}
MAX_SLOTS_BASE = {d: {"day": b["day"][1], "night": b["night"][1]} for d, b in SLOT_BOUNDS.items()}
# Compat: alias del máximo base (sin escalado)
MAX_SLOTS = MAX_SLOTS_BASE

HARD_CAP_PERSONAS = 16  # nunca más de 16 a la vez (DIA o NOCHE)
AVG_HOURS_PER_SLOT = 1.4  # estimación para dimensionar capacidad

# Peso de necesidad: J→V→S→D→L; M/X más ligeros
DAY_NEED_WEIGHT = {
    3: 5,  # Jueves
    4: 6,  # Viernes
    5: 7,  # Sábado
    6: 7,  # Domingo
    0: 4,  # Lunes
    1: 2,  # Martes
    2: 2,  # Miércoles
}

WEEKDAY_INDEXES = (0, 1, 2, 3)

# Preferencia de pocos horas: V noche + S + D
WEEKEND_FOCUS = {
    (4, "night"),
    (5, "day"),
    (5, "night"),
    (6, "day"),
    (6, "night"),
}

LOW_HOURS_MAX = 2.0
MIN_SHIFT_HOURS = 1.5
MIN_SHIFT_HOURS_PEAK = 1.0  # noches V/S/D en hora pico
EARLIEST_DAY_START = "13:45"
LATEST_NIGHT_END = "23:30"
LATEST_DAY_END = "17:30"
EARLIEST_DAY_START_MIN = 13 * 60 + 45
LATEST_NIGHT_END_MIN = 23 * 60 + 30
LATEST_DAY_END_MIN = 17 * 60 + 30
PEAK_NIGHT_DAYS = (4, 5, 6)  # V, S, D

# Turnos. Día: inicio ≥ 13:45. Noche: fin ≤ 23:30.
DAY_TEMPLATES = [
    ("13:45", "15:15"),
    ("14:00", "15:30"),
    ("14:15", "15:45"),
    ("14:30", "16:00"),
    ("14:45", "16:15"),
    ("15:00", "16:30"),
    ("13:45", "15:45"),
]

NIGHT_TEMPLATES = [
    ("20:45", "22:15"),
    ("21:00", "22:30"),
    ("21:15", "22:45"),
    ("21:30", "23:00"),
    ("21:45", "23:15"),
    ("21:00", "23:00"),
    ("21:30", "23:30"),
    ("22:00", "23:30"),
]

# Picos finde noche (~1h) p.ej. 22:15–23:15
NIGHT_PEAK_TEMPLATES = [
    ("22:15", "23:15"),
    ("22:00", "23:00"),
    ("22:30", "23:30"),
    ("21:45", "22:45"),
    ("22:00", "23:15"),
]


@dataclass
class Shift:
    day_index: int
    locale: str
    color: str
    start: str
    end: str
    hours: float
    kind: str
    text: str = "#000000"


def _hm_to_minutes(hm: str) -> int:
    h, m = hm.split(":")
    return int(h) * 60 + int(m)


def _minutes_to_hm(total: int) -> str:
    total = total % (24 * 60)
    return f"{total // 60}:{total % 60:02d}"


def clamp_shift_window(
    kind: str,
    start: str,
    end: str,
    *,
    min_hours: float = MIN_SHIFT_HOURS,
) -> tuple[str, str, float]:
    """Día ≥ 13:45; noche fin ≤ 23:30; duración ≥ min_hours si es posible."""
    s = _hm_to_minutes(start)
    e = _hm_to_minutes(end)
    min_m = int(round(min_hours * 60))
    if kind == "day":
        s = max(s, EARLIEST_DAY_START_MIN)
        if e <= s:
            e = s + min_m
    else:
        if e > LATEST_NIGHT_END_MIN or e <= s:
            e = LATEST_NIGHT_END_MIN
        if e - s < min_m:
            s = e - min_m
        if s < 20 * 60:
            s = 20 * 60
            e = min(s + min_m, LATEST_NIGHT_END_MIN)
    start_s = _minutes_to_hm(s)
    end_s = _minutes_to_hm(e)
    return start_s, end_s, _shift_hours(start_s, end_s)


def min_hours_for(day_index: int, kind: str, *, rules_as: int | None = None) -> float:
    effective = day_index if rules_as is None else rules_as
    if kind == "night" and effective in PEAK_NIGHT_DAYS:
        return MIN_SHIFT_HOURS_PEAK
    return MIN_SHIFT_HOURS


def _shift_hours(start: str, end: str) -> float:
    s = _hm_to_minutes(start)
    e = _hm_to_minutes(end)
    if e <= s:
        e += 24 * 60
    return round((e - s) / 60.0, 2)


def _overlaps(a_start: str, a_end: str, b_start: str, b_end: str) -> bool:
    a0, a1 = _hm_to_minutes(a_start), _hm_to_minutes(a_end)
    b0, b1 = _hm_to_minutes(b_start), _hm_to_minutes(b_end)
    if a1 <= a0:
        a1 += 24 * 60
    if b1 <= b0:
        b1 += 24 * 60
    return a0 < b1 and b0 < a1


def assign_condiciones(hours_contract: float) -> str:
    if hours_contract >= 6:
        return "COMPLETA"
    if hours_contract >= 5:
        return "SEMICOMPLETA"
    if hours_contract <= 2:
        return "VN /FS / F/"
    return "NOCHES / FS / F"


def contract_label(hours_contract: float) -> str:
    if hours_contract >= 6:
        return "125 cc"
    return "49 cc"


def format_hours(value: float) -> str:
    total_minutes = int(round(value * 60))
    h, m = divmod(total_minutes, 60)
    return f"{h}:{m:02d}"


def is_low_hours(rider: dict[str, Any]) -> bool:
    return rider["hours_contract"] <= LOW_HOURS_MAX


def is_weekend_focus(day_index: int, kind: str, *, rules_as: int | None = None) -> bool:
    effective = day_index if rules_as is None else rules_as
    return (effective, kind) in WEEKEND_FOCUS


def compute_targets(
    contracts: list[float],
    extra_hours_pct: float,
) -> list[float]:
    """
    Amplía horas priorizando a quien tiene menos contrato.
    extra_total = suma_contratos * pct/100, repartido con peso 1/contrato.
    """
    base = list(contracts)
    if extra_hours_pct <= 0:
        return [round(c, 2) for c in base]

    total_contract = sum(base)
    extra_total = total_contract * (extra_hours_pct / 100.0)
    weights = [1.0 / max(c, 0.5) for c in base]
    wsum = sum(weights) or 1.0
    targets = []
    for c, w in zip(base, weights):
        targets.append(round(c + extra_total * (w / wsum), 2))
    return targets


def _slot_capacity_hours(max_slots: dict[int, dict[str, int]]) -> float:
    total = sum(max_slots[d]["day"] + max_slots[d]["night"] for d in range(7))
    return total * AVG_HOURS_PER_SLOT


def compute_scaled_max_slots(
    target_hours: float,
    *,
    base_max: dict[int, dict[str, int]] | None = None,
    base_min: dict[int, dict[str, int]] | None = None,
    need_weight: dict[int, int] | None = None,
) -> dict[int, dict[str, int]]:
    """Amplía máximos de forma equitativa respecto al base; tope 16.

    1) Escala proporcional a la base (mantiene forma J→D / festivo=domingo).
    2) Si aún falta capacidad (picos ya en 16), abre hueco en días de menos peso (M/X→L…).
    """
    src_max = base_max or MAX_SLOTS_BASE
    src_min = base_min or MIN_SLOTS
    weights = need_weight or DAY_NEED_WEIGHT
    max_slots: dict[int, dict[str, int]] = {
        d: {"day": src_max[d]["day"], "night": src_max[d]["night"]} for d in range(7)
    }
    target = max(0.0, float(target_hours))
    base_cap = _slot_capacity_hours(max_slots)
    if target <= base_cap + 0.05:
        return max_slots

    # Fase 1: escala equitativa sobre la base
    scale = target / base_cap if base_cap > 0 else 1.0
    for d in range(7):
        for kind in ("day", "night"):
            base = src_max[d][kind]
            lo = src_min[d][kind]
            scaled = int(round(base * scale))
            max_slots[d][kind] = max(lo, min(HARD_CAP_PERSONAS, max(base, scaled)))

    # Fase 2: si sigue corto, ampliar primero días de menos peso (reparto equitativo)
    guard = 0
    while _slot_capacity_hours(max_slots) + 0.05 < target and guard < 500:
        guard += 1
        cands: list[tuple[int, int, int, int, str]] = []
        for d in range(7):
            for kind in ("night", "day"):
                cur = max_slots[d][kind]
                if cur >= HARD_CAP_PERSONAS:
                    continue
                cands.append(
                    (
                        weights.get(d, 0),
                        cur,
                        0 if kind == "night" else 1,
                        d,
                        kind,
                    )
                )
        if not cands:
            break
        cands.sort()
        _, _, _, d, kind = cands[0]
        max_slots[d][kind] += 1
    return max_slots


def allocate_shifts(
    workers: list[dict[str, Any]],
    locales: list[dict[str, Any]],
    year: int,
    week: int,
    extra_hours_pct: float = 0.0,
) -> dict[str, Any]:
    week_start = date.fromisocalendar(year, week, 1)
    days = [
        {
            "index": i,
            "name": DAY_NAMES[i],
            "date": week_start + timedelta(days=i),
            "label": f"{(week_start + timedelta(days=i)).day}-{MONTH_ES[(week_start + timedelta(days=i)).month]}",
        }
        for i in range(7)
    ]
    annotate_week_days(days)

    def rules_as(day_index: int) -> int:
        return int(days[day_index]["rules_as"])

    # Festivos de Utrera usan rangos/pesos de domingo
    base_max = {
        d: {
            "day": MAX_SLOTS_BASE[rules_as(d)]["day"],
            "night": MAX_SLOTS_BASE[rules_as(d)]["night"],
        }
        for d in range(7)
    }
    base_min = {
        d: {
            "day": MIN_SLOTS[rules_as(d)]["day"],
            "night": MIN_SLOTS[rules_as(d)]["night"],
        }
        for d in range(7)
    }
    need_weight = {d: DAY_NEED_WEIGHT.get(rules_as(d), 0) for d in range(7)}

    contracts = [float(w["hours_contract"]) for w in workers]
    targets = compute_targets(contracts, extra_hours_pct)
    target_total = round(sum(targets), 2)
    max_slots = compute_scaled_max_slots(
        target_total,
        base_max=base_max,
        base_min=base_min,
        need_weight=need_weight,
    )
    min_slots = {d: {"day": base_min[d]["day"], "night": base_min[d]["night"]} for d in range(7)}
    # Los mínimos no pueden superar el máximo escalado
    for d in range(7):
        for kind in ("day", "night"):
            min_slots[d][kind] = min(min_slots[d][kind], max_slots[d][kind])

    riders: list[dict[str, Any]] = []
    for idx, (worker, target) in enumerate(zip(workers, targets), start=1):
        contract = float(worker["hours_contract"])
        riders.append(
            {
                "id": idx,
                "name": worker["name"],
                "display_name": worker.get("display_name", worker["name"]),
                "hours_contract": contract,
                "hours_target": target,
                "hours_assigned": 0.0,
                "condiciones": assign_condiciones(contract),
                "contract_label": contract_label(contract),
                "shifts": [],
            }
        )

    locale_cycle = 0
    template_day_i = 0
    template_night_i = 0
    template_peak_i = 0
    day_assigned = {i: 0.0 for i in range(7)}

    def pick_locale() -> dict[str, Any]:
        nonlocal locale_cycle
        loc = locales[locale_cycle % len(locales)]
        locale_cycle += 1
        return loc

    def pick_template(
        day_index: int,
        kind: str,
        *,
        prefer_peak: bool = False,
        min_h: float | None = None,
    ) -> tuple[str, str, float]:
        nonlocal template_day_i, template_night_i, template_peak_i
        ras = rules_as(day_index)
        mh = min_h if min_h is not None else min_hours_for(day_index, kind, rules_as=ras)
        if kind == "day":
            start, end = DAY_TEMPLATES[template_day_i % len(DAY_TEMPLATES)]
            template_day_i += 1
        elif prefer_peak and ras in PEAK_NIGHT_DAYS:
            start, end = NIGHT_PEAK_TEMPLATES[template_peak_i % len(NIGHT_PEAK_TEMPLATES)]
            template_peak_i += 1
        else:
            start, end = NIGHT_TEMPLATES[template_night_i % len(NIGHT_TEMPLATES)]
            template_night_i += 1
        return clamp_shift_window(kind, start, end, min_hours=mh)

    def rider_day_shifts(rider: dict[str, Any], day_index: int) -> list[Shift]:
        return [s for s in rider["shifts"] if s.day_index == day_index]

    def slot_count(day_index: int, kind: str) -> int:
        return sum(
            1 for r in riders for s in r["shifts"] if s.day_index == day_index and s.kind == kind
        )

    def can_assign(rider: dict[str, Any], day_index: int, start: str, end: str) -> bool:
        existing = rider_day_shifts(rider, day_index)
        if len(existing) >= 2:
            return False
        for s in existing:
            if _overlaps(start, end, s.start, s.end):
                return False
        return True

    def assign_one(
        day_index: int,
        kind: str,
        *,
        allow_low_on_weekday: bool = False,
        only_low: bool = False,
        only_regular: bool = False,
        force_min_cover: bool = False,
        prefer_short: bool = True,
    ) -> bool:
        """Asigna un turno. force_min_cover permite superar un poco el objetivo."""
        ras = rules_as(day_index)
        min_h = min_hours_for(day_index, kind, rules_as=ras)
        peak_night = kind == "night" and ras in PEAK_NIGHT_DAYS
        focus_day = is_weekend_focus(day_index, kind, rules_as=ras)

        def sort_key(r: dict[str, Any]) -> tuple:
            rem = r["hours_target"] - r["hours_assigned"]
            low = is_low_hours(r)
            banned = 1 if (low and not focus_day and not allow_low_on_weekday and not force_min_cover) else 0
            if focus_day:
                low_rank = 0 if low else 1
            else:
                low_rank = 1 if low else 0
            return (
                banned,
                low_rank,
                0 if rem >= min_h else 1,
                -rem,
                r["hours_contract"] if force_min_cover else -r["hours_contract"],
                len(rider_day_shifts(r, day_index)),
                r["id"],
            )

        candidates = sorted(riders, key=sort_key)
        loc = pick_locale()

        # En V/S/D (y festivo=domingo) noche: mezclar turnos pico 1h
        use_peak = peak_night and (
            prefer_short
            or slot_count(day_index, kind) >= min_slots[day_index][kind]
            or template_peak_i % 2 == 0
        )
        start, end, hours = pick_template(day_index, kind, prefer_peak=use_peak, min_h=min_h)
        if prefer_short and not use_peak:
            hours = min(hours, 2.0)
            end = _minutes_to_hm(_hm_to_minutes(start) + int(round(hours * 60)))
            start, end, hours = clamp_shift_window(kind, start, end, min_hours=min_h)
        elif prefer_short and use_peak:
            hours = min(hours, 1.25)
            end = _minutes_to_hm(_hm_to_minutes(start) + int(round(max(hours, min_h) * 60)))
            start, end, hours = clamp_shift_window(kind, start, end, min_hours=min_h)

        for rider in candidates:
            if only_low and not is_low_hours(rider):
                continue
            if only_regular and is_low_hours(rider):
                continue
            if (
                is_low_hours(rider)
                and not focus_day
                and not allow_low_on_weekday
                and not force_min_cover
            ):
                continue

            remaining = round(rider["hours_target"] - rider["hours_assigned"], 2)
            # Fuera de cobertura forzada: permitir desde min_h (1h en pico finde noche)
            if not force_min_cover and remaining < min_h - 0.05:
                continue

            use_start, use_end, use_hours = start, end, hours
            if remaining < hours:
                if remaining >= min_h:
                    use_hours = remaining
                elif force_min_cover:
                    use_hours = min_h
                elif peak_night and remaining >= MIN_SHIFT_HOURS_PEAK:
                    use_hours = MIN_SHIFT_HOURS_PEAK
                else:
                    continue
                # En pico noche, anclar a franja tipo 22:15–23:15 si cabe
                if peak_night and use_hours <= 1.25:
                    use_start, use_end = "22:15", "23:15"
                    if use_hours < 1.0:
                        use_end = _minutes_to_hm(
                            _hm_to_minutes(use_start) + int(round(use_hours * 60))
                        )
                    use_start, use_end, use_hours = clamp_shift_window(
                        kind, use_start, use_end, min_hours=min_h
                    )
                else:
                    use_end = _minutes_to_hm(
                        _hm_to_minutes(start) + int(round(use_hours * 60))
                    )
                    use_start, use_end, use_hours = clamp_shift_window(
                        kind, start, use_end, min_hours=min_h
                    )

            if not can_assign(rider, day_index, use_start, use_end):
                continue

            shift = Shift(
                day_index=day_index,
                locale=loc["name"],
                color=loc.get("color", "#00FF00"),
                text=loc.get("text", "#000000"),
                start=use_start,
                end=use_end,
                hours=use_hours,
                kind=kind,
            )
            rider["shifts"].append(shift)
            rider["hours_assigned"] = round(rider["hours_assigned"] + use_hours, 2)
            day_assigned[day_index] = round(day_assigned[day_index] + use_hours, 2)
            return True
        return False

    def fill_until(
        day_index: int,
        kind: str,
        need: int,
        *,
        only_low: bool = False,
        only_regular: bool = False,
        allow_low_on_weekday: bool = False,
        force_min_cover: bool = False,
    ) -> None:
        guard = 0
        while slot_count(day_index, kind) < need and guard < 80:
            guard += 1
            ok = assign_one(
                day_index,
                kind,
                only_low=only_low,
                only_regular=only_regular,
                allow_low_on_weekday=allow_low_on_weekday,
                force_min_cover=force_min_cover,
            )
            if not ok:
                break

    # Orden de cobertura por peso efectivo (festivo = domingo)
    PEAK_DAY_ORDER = tuple(
        sorted(range(7), key=lambda i: (-need_weight[i], 0 if rules_as(i) == SUNDAY_INDEX else 1, i))
    )

    # --- 1) Pocos horas primero en focos V-noche / S / D / festivo ---
    low_seed: list[tuple[int, str]] = []
    for day_index in range(7):
        ras = rules_as(day_index)
        if ras == 4:
            low_seed.append((day_index, "night"))
        elif ras in (5, 6):
            low_seed.extend([(day_index, "day"), (day_index, "night")])
    if rules_as(3) == 3:
        low_seed.append((3, "night"))
    for day_index, kind in low_seed:
        need = min_slots[day_index][kind]
        fill_until(day_index, kind, need, only_low=True)

    # --- 2) Rellenar mínimos con regulares (pico primero) ---
    for day_index in PEAK_DAY_ORDER:
        for kind in ("night", "day"):
            need = min_slots[day_index][kind]
            fill_until(day_index, kind, need, only_regular=True)

    # --- 3) Completar mínimos restantes: permitir low + forzar cobertura ---
    for day_index in PEAK_DAY_ORDER:
        for kind in ("night", "day"):
            need = min_slots[day_index][kind]
            if slot_count(day_index, kind) >= need:
                continue
            fill_until(
                day_index,
                kind,
                need,
                allow_low_on_weekday=True,
                force_min_cover=True,
            )

    def slot_max(day_index: int, kind: str) -> int:
        return max_slots[day_index][kind]

    def can_expand(day_index: int, kind: str) -> bool:
        """Solo ampliar si aún no se alcanzó el máximo DIA/NOCHE de ese día."""
        return slot_count(day_index, kind) < slot_max(day_index, kind)

    def fill_ratio(day_index: int, kind: str) -> float:
        """0 = en el mínimo, 1 = en el máximo. Para equilibrar ampliación."""
        have = slot_count(day_index, kind)
        lo = min_slots[day_index][kind]
        hi = max_slots[day_index][kind]
        if hi <= lo:
            return 1.0 if have >= hi else 0.0
        return max(0.0, min(1.0, (have - lo) / (hi - lo)))

    def expand_candidates() -> list[tuple[int, str]]:
        """Franjas con hueco: prioriza días de más necesidad (J→D→L / festivo) y noche."""
        cands: list[tuple[float, int, int, int, str]] = []
        for day_index in range(7):
            for kind in ("night", "day"):
                if not can_expand(day_index, kind):
                    continue
                need = -need_weight.get(day_index, 0)
                kind_bias = 0 if kind == "night" else 1
                cands.append((fill_ratio(day_index, kind), need, kind_bias, day_index, kind))
        cands.sort()
        return [(d, k) for _, _, _, d, k in cands]

    def try_expand_balanced(*, only_low: bool = False, only_regular: bool = False) -> bool:
        # En ampliación: turnos normales (no acortar), para acercar objetivo con la capacidad abierta
        for day_index, kind in expand_candidates():
            ras = rules_as(day_index)
            focus = is_weekend_focus(day_index, kind, rules_as=ras)
            # Festivo (=domingo) no es "weekday" a efectos de low-hours
            weekday_like = ras in WEEKDAY_INDEXES and not days[day_index]["is_holiday"]
            allow_low = weekday_like or focus
            if only_low:
                if not (focus or weekday_like):
                    continue
                if assign_one(
                    day_index,
                    kind,
                    only_low=True,
                    allow_low_on_weekday=weekday_like,
                    prefer_short=False,
                ):
                    return True
            elif only_regular:
                if assign_one(day_index, kind, only_regular=True, prefer_short=False):
                    return True
            else:
                if assign_one(
                    day_index,
                    kind,
                    allow_low_on_weekday=allow_low,
                    prefer_short=False,
                ):
                    return True
        return False

    # --- 4) Ampliar dentro de max DIA/NOCHE, equilibrando franjas ---
    guard = 0
    while guard < 1200:
        guard += 1
        pending = [r for r in riders if r["hours_assigned"] + 0.05 < r["hours_target"]]
        if not pending:
            break
        if try_expand_balanced(only_low=True):
            continue
        if try_expand_balanced(only_regular=True):
            continue
        if try_expand_balanced():
            continue
        break

    # --- 5) Estirar turnos existentes si aún falta objetivo (p.ej. contratos 30h) ---
    def try_stretch_shifts() -> bool:
        changed = False
        pending = sorted(
            (r for r in riders if r["hours_assigned"] + 0.05 < r["hours_target"]),
            key=lambda r: -(r["hours_target"] - r["hours_assigned"]),
        )
        for rider in pending:
            remaining = round(rider["hours_target"] - rider["hours_assigned"], 2)
            if remaining < 0.25:
                continue
            for shift in sorted(rider["shifts"], key=lambda s: (s.hours, s.day_index)):
                if remaining < 0.25:
                    break
                start_m = _hm_to_minutes(shift.start)
                end_m = _hm_to_minutes(shift.end)
                hard_end = LATEST_DAY_END_MIN if shift.kind == "day" else LATEST_NIGHT_END_MIN
                room = hard_end - end_m
                if room < 15:
                    continue
                # No solapar con otro turno del mismo día
                other = [s for s in rider["shifts"] if s is not shift and s.day_index == shift.day_index]
                for o in other:
                    o_start = _hm_to_minutes(o.start)
                    if end_m <= o_start and o_start < hard_end:
                        room = min(room, o_start - end_m)
                add_m = min(room, int(round(remaining * 60)))
                add_m = (add_m // 15) * 15
                if add_m < 15:
                    continue
                new_end = _minutes_to_hm(end_m + add_m)
                new_start, new_end, new_hours = clamp_shift_window(
                    shift.kind, shift.start, new_end, min_hours=shift.hours
                )
                delta = round(new_hours - shift.hours, 2)
                if delta < 0.25:
                    continue
                shift.end = new_end
                shift.start = new_start
                shift.hours = new_hours
                rider["hours_assigned"] = round(rider["hours_assigned"] + delta, 2)
                day_assigned[shift.day_index] = round(
                    day_assigned[shift.day_index] + delta, 2
                )
                remaining = round(remaining - delta, 2)
                changed = True
        return changed

    stretch_guard = 0
    while stretch_guard < 40 and try_stretch_shifts():
        stretch_guard += 1

    personas = []
    coverage = []
    mins_ok = True
    maxs_ok = True
    for day_index in range(7):
        d = slot_count(day_index, "day")
        n = slot_count(day_index, "night")
        personas.append({"day": d, "night": n})
        need_d = min_slots[day_index]["day"]
        need_n = min_slots[day_index]["night"]
        max_d = max_slots[day_index]["day"]
        max_n = max_slots[day_index]["night"]
        ok_min = d >= need_d and n >= need_n
        ok_max = d <= max_d and n <= max_n and d <= HARD_CAP_PERSONAS and n <= HARD_CAP_PERSONAS
        if not ok_min:
            mins_ok = False
        if not ok_max:
            maxs_ok = False
        coverage.append(
            {
                "day_have": d,
                "night_have": n,
                "day_need": need_d,
                "night_need": need_n,
                "day_max": max_d,
                "night_max": max_n,
                "is_holiday": bool(days[day_index].get("is_holiday")),
                "holiday_name": days[day_index].get("holiday_name"),
                "rules_as": days[day_index].get("rules_as", day_index),
                "ok": ok_min and ok_max,
            }
        )

    riders_out = []
    for rider in riders:
        shifts_by_day: list[list[dict[str, Any]]] = [[] for _ in range(7)]
        for s in sorted(rider["shifts"], key=lambda x: (x.day_index, x.start)):
            shifts_by_day[s.day_index].append(asdict(s))
        riders_out.append(
            {
                "id": rider["id"],
                "name": rider["name"],
                "display_name": rider["display_name"],
                "hours_contract": rider["hours_contract"],
                "hours_target": rider["hours_target"],
                "hours_assigned": rider["hours_assigned"],
                "hours_assigned_label": format_hours(rider["hours_assigned"]),
                "hours_contract_label": format_hours(rider["hours_contract"]),
                "hours_target_label": format_hours(rider["hours_target"]),
                "condiciones": rider["condiciones"],
                "contract_label": rider["contract_label"],
                "low_hours": is_low_hours(rider),
                "shifts_by_day": shifts_by_day,
            }
        )

    return {
        "year": year,
        "week": week,
        "extra_hours_pct": extra_hours_pct,
        "week_start": week_start.isoformat(),
        "week_end": (week_start + timedelta(days=6)).isoformat(),
        "days": [{**d, "date": d["date"].isoformat()} for d in days],
        "min_slots": {str(k): v for k, v in min_slots.items()},
        "max_slots": {str(k): v for k, v in max_slots.items()},
        "hard_cap_personas": HARD_CAP_PERSONAS,
        "slot_bounds": {
            str(k): {
                "day_min": min_slots[k]["day"],
                "day_max": max_slots[k]["day"],
                "night_min": min_slots[k]["night"],
                "night_max": max_slots[k]["night"],
            }
            for k in range(7)
        },
        "slot_bounds_base": {
            str(k): {
                "day_min": v["day"][0],
                "day_max": v["day"][1],
                "night_min": v["night"][0],
                "night_max": v["night"][1],
            }
            for k, v in SLOT_BOUNDS.items()
        },
        "coverage": coverage,
        "mins_ok": mins_ok,
        "maxs_ok": maxs_ok,
        "totals": {
            "contract_hours": round(sum(r["hours_contract"] for r in riders_out), 2),
            "target_hours": round(sum(r["hours_target"] for r in riders_out), 2),
            "assigned_hours": round(sum(r["hours_assigned"] for r in riders_out), 2),
            "riders": len(riders_out),
        },
        "personas_en_turno": personas,
        "day_assigned_hours": day_assigned,
        "riders": riders_out,
    }
