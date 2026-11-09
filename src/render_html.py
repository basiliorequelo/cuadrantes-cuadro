"""Render HTML de previsualización del cuadrante (calco del referente Excel/PDF)."""

from __future__ import annotations

from html import escape
from typing import Any


# Colores reales del referente (Excel)
COND_COLORS = {
    "COMPLETA": ("#FF0000", "#FFFFFF"),
    "SEMICOMPLETA": ("#00B050", "#FFFFFF"),
    "NOCHES / FS / F": ("#0070C0", "#FFFFFF"),
    "VN /FS / F/": ("#FF00FF", "#FFFFFF"),
}


def short_holiday_label(name: str | None) -> str:
    """Etiqueta corta para cabecera / fila EVENTO, FESTIVO."""
    if not name:
        return ""
    text = str(name).strip()
    replacements = (
        ("Lunes siguiente a ", ""),
        ("Lunes siguiente al día de la ", ""),
        ("Fiesta Nacional de España", "Nacional"),
        ("Día de la Constitución Española", "Constitución"),
        ("Natividad del Señor", "Navidad"),
        ("Epifanía del Señor", "Reyes"),
        ("Asunción de la Virgen", "Asunción"),
        ("Inmaculada Concepción", "Inmaculada"),
        ("Fiesta del Trabajo", "Trabajo"),
        ("Día de Andalucía", "Andalucía"),
        ("Todos los Santos", "Santos"),
        ("Jueves Santo", "J. Santo"),
        ("Viernes Santo", "V. Santo"),
        ("Año Nuevo", "Año Nuevo"),
        ("Festivo local Utrera (San Juan)", "Local Utrera"),
        ("Festivo local Utrera", "Local Utrera"),
    )
    for old, new in replacements:
        text = text.replace(old, new)
    if len(text) > 18:
        text = text[:17] + "…"
    return text

CUADRANTE_CSS = """
:root {
  --lime: #00FF00;
  --lime-dim: #00D900;
  --yellow: #FFFF00;
  --red: #FF0000;
  --blue: #0070C0;
  --magenta: #FF00FF;
  --orange: #FF9900;
  --orange-soft: #FF8B00;
  --grey: #F3F3F3;
  --grey-mid: #D9D9D9;
  --ink: #000000;
  --line: #000000;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: Arial, Helvetica, sans-serif;
  background: #cfcfcf;
  color: var(--ink);
  padding: 12px;
}
.wrap {
  max-width: 1600px;
  margin: 0 auto;
  background: #fff;
  border: 2px solid #000;
}
.banner {
  background: var(--lime);
  color: #000;
  padding: 6px 10px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  border-bottom: 2px solid #000;
}
.banner h1 {
  margin: 0;
  font-size: 28px;
  font-weight: 900;
  letter-spacing: .06em;
  text-transform: uppercase;
}
.banner .meta {
  font-size: 11px;
  font-weight: 700;
  text-align: right;
  line-height: 1.35;
}
.note {
  background: var(--yellow);
  border-bottom: 1px solid #000;
  padding: 6px 10px;
  font-size: 11px;
  font-weight: 600;
}
table.cuadrante {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  font-size: 10px;
}
table.cuadrante th,
table.cuadrante td {
  border: 1px solid #000;
  vertical-align: middle;
  padding: 2px 3px;
}
/* Filas meta estilo referente */
thead tr.row-evento th.label-meta { background: var(--lime); color: #000; }
thead tr.row-clima th.label-meta { background: #5B9BD5; color: #fff; }
thead tr.row-personas th.label-meta { background: var(--orange-soft); color: #000; }
thead .label-meta {
  text-align: left;
  font-weight: 800;
  font-size: 9px;
  text-transform: uppercase;
  letter-spacing: .02em;
}
thead .meta-cell {
  text-align: center;
  font-weight: 800;
  background: #fff;
}
thead .weather { background: #fff; font-size: 13px; }
thead .festivo-cell {
  background: #FFF2CC;
  color: #7F6000;
  font-size: 8px;
  font-weight: 800;
  line-height: 1.15;
  padding: 3px 2px;
  text-transform: none;
}
thead .personas { background: #fff; }
thead .personas .p-day { color: #000; }
thead .personas .p-night { color: #C00000; }
thead tr.days th {
  background: var(--grey-mid);
  text-align: center;
  font-weight: 800;
  text-transform: uppercase;
}
thead tr.days th.holiday-day {
  background: #FCE4D6;
}
thead tr.days th.holiday-day .fest-tag {
  display: block;
  margin-top: 2px;
  font-size: 7px;
  font-weight: 800;
  color: #C65911;
  letter-spacing: 0;
  text-transform: none;
}
thead tr.days th.name-h { background: var(--lime); }
thead tr.days th.num-h { background: var(--yellow); }
thead tr.days th.cond-h { background: #fff; }
thead tr.days th.hours-h {
  background: var(--red);
  color: #fff;
  font-size: 8px;
}
.dow { font-weight: 900; font-size: 10px; }
.dom { font-size: 9px; font-weight: 700; }
.name-cell {
  width: 118px;
  background: var(--lime);
  vertical-align: top !important;
}
.name {
  font-weight: 900;
  font-size: 10px;
  text-transform: uppercase;
  line-height: 1.15;
}
.cc {
  display: inline-block;
  margin-top: 2px;
  background: var(--yellow);
  border: 1px solid #000;
  padding: 0 3px;
  font-size: 8px;
  font-weight: 800;
}
.num-cell {
  width: 26px;
  text-align: center;
  font-weight: 900;
  background: var(--yellow);
  font-size: 11px;
}
.cond-cell {
  width: 104px;
  background: #fff;
  text-align: center;
}
.cond {
  display: block;
  padding: 4px 3px;
  font-size: 8px;
  font-weight: 900;
  line-height: 1.15;
  text-transform: uppercase;
  border: 1px solid #000;
}
.day-cell {
  min-height: 38px;
  background: #fff;
  vertical-align: top !important;
  padding: 1px !important;
}
.day-cell.empty { background: #fff; }
.shift {
  border: 1px solid #000;
  padding: 2px 3px;
  margin: 1px;
  text-align: center;
  line-height: 1.15;
}
.shift .locale {
  font-weight: 900;
  font-size: 8px;
  text-transform: uppercase;
}
.shift .hours {
  font-size: 8px;
  font-weight: 700;
}
.hours-side {
  width: 64px;
  text-align: center;
  background: var(--lime);
  font-weight: 900;
  font-size: 10px;
  vertical-align: middle !important;
}
.hours-side .ini { background: transparent; }
.hours-side .assigned {
  margin-top: 2px;
  background: #fff;
  border: 1px solid #000;
  display: inline-block;
  min-width: 42px;
  padding: 1px 2px;
}
.summary {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0;
  border-top: 2px solid #000;
  font-size: 11px;
  font-weight: 700;
}
.summary > div {
  border-right: 1px solid #000;
  padding: 8px 10px;
  background: var(--grey);
}
.summary > div:last-child { border-right: 0; }
.summary strong {
  display: block;
  font-size: 16px;
  margin-top: 2px;
  font-weight: 900;
}
.legend {
  padding: 6px 10px;
  font-size: 10px;
  font-weight: 600;
  border-top: 1px solid #000;
  background: #fff;
}
.no-print-tag {
  background: var(--red);
  color: #fff;
  font-weight: 900;
  font-size: 8px;
  padding: 2px 4px;
  display: inline-block;
}
@media print {
  body { background: #fff; padding: 0; }
  .wrap { border: 0; }
  .no-print { display: none !important; }
  .note { display: none; }
}
"""


def _shift_cell(shifts: list[dict[str, Any]]) -> str:
    if not shifts:
        return '<td class="day-cell empty"></td>'
    blocks = []
    for s in shifts:
        bg = escape(s.get("color") or "#00FF00")
        fg = escape(s.get("text") or "#000000")
        blocks.append(
            f'<div class="shift" style="background:{bg};color:{fg}">'
            f'<div class="locale">{escape(s["locale"])}</div>'
            f'<div class="hours">{escape(s["start"])} - {escape(s["end"])}</div>'
            f"</div>"
        )
    return f'<td class="day-cell">{"".join(blocks)}</td>'


def render_cuadrante_body(data: dict[str, Any], *, for_pdf: bool = False) -> str:
    """Fragmento HTML del cuadrante (sin <html>), para preview embebido o PDF."""
    week = data["week"]
    year = data["year"]
    pct = data["extra_hours_pct"]
    days = data["days"]
    personas = data["personas_en_turno"]
    riders = data["riders"]
    totals = data["totals"]

    day_headers_parts = []
    festivo_cells = []
    for d in days:
        is_hol = bool(d.get("is_holiday"))
        label = short_holiday_label(d.get("holiday_name"))
        fest_tag = (
            f'<span class="fest-tag">FESTIVO</span>' if is_hol else ""
        )
        day_headers_parts.append(
            f'<th class="{"holiday-day" if is_hol else ""}">'
            f'<div class="dow">{escape(d["name"])}</div>'
            f'<div class="dom">{escape(d["label"])}</div>'
            f"{fest_tag}</th>"
        )
        if is_hol and label:
            festivo_cells.append(
                f'<td class="meta-cell festivo-cell">{escape(label)}</td>'
            )
        else:
            festivo_cells.append('<td class="meta-cell"></td>')
    day_headers = "".join(day_headers_parts)
    festivo_row = "".join(festivo_cells)
    weather = "".join('<td class="meta-cell weather">☀</td>' for _ in days)
    personas_row = "".join(
        f'<td class="meta-cell personas">'
        f'<span class="p-day">{p["day"]}</span> / '
        f'<span class="p-night">{p["night"]}</span></td>'
        for p in personas
    )

    hours_head = "" if for_pdf else '<th class="no-print hours-h">NO IMPRIMIR</th>'
    hours_head_blank = "" if for_pdf else '<th class="no-print"></th>'
    hours_head_days = (
        "" if for_pdf else '<th class="no-print hours-h">INI / ASIG</th>'
    )

    body_rows = []
    for rider in riders:
        bg, fg = COND_COLORS.get(rider["condiciones"], ("#000", "#fff"))
        day_cells = "".join(_shift_cell(rider["shifts_by_day"][i]) for i in range(7))
        hours_cell = ""
        if not for_pdf:
            hours_cell = f"""
              <td class="hours-side no-print">
                <div class="ini">{escape(rider["hours_contract_label"])}</div>
                <div class="assigned">{escape(rider["hours_assigned_label"])}</div>
              </td>
            """
        body_rows.append(
            f"""
            <tr>
              <td class="name-cell">
                <div class="name">{escape(rider["display_name"])}</div>
                <div class="cc">{escape(rider["contract_label"])}</div>
              </td>
              <td class="num-cell">{rider["id"]}</td>
              <td class="cond-cell"><span class="cond" style="background:{bg};color:{fg}">{escape(rider["condiciones"])}</span></td>
              {day_cells}
              {hours_cell}
            </tr>
            """
        )

    pct_label = f"+{pct:g}%" if pct else "0% (sin incremento)"
    note_block = ""
    summary_block = ""
    incremento_line = ""
    if not for_pdf:
        incremento_line = f"<div>Incremento horas: {escape(pct_label)}</div>"
        note_block = f"""
    <div class="note no-print">
      Rangos DIA/NOCHE: L–X 1–2 / 2–4 · J 1–3 / 4–6 · V 2–3 / 5–8 · S 3–6 / 7–12 · D 6–14 / 6–14.
      Festivos Utrera (nacional/AN/local) = reglas de domingo.
      Estilo calco referente · V/S/D noche pueden ser 1h (22:15–23:15).
      Cobertura: {"OK" if data.get("mins_ok") and data.get("maxs_ok", True) else "Revisa incremento (mín/máx)"}.
    </div>"""
        summary_block = f"""
    <div class="summary no-print">
      <div>Riders<strong>{totals["riders"]}</strong></div>
      <div>Horas contrato<strong>{totals["contract_hours"]:g} h</strong></div>
      <div>Horas objetivo<strong>{totals["target_hours"]:g} h</strong></div>
      <div>Horas asignadas<strong>{totals["assigned_hours"]:g} h</strong></div>
    </div>
    <div class="legend no-print">
      TOP INNOVA · calco visual del referente SEMANA 40 · sin call center.
    </div>"""

    meta_tag = "" if for_pdf else '<div><span class="no-print-tag no-print">NO IMPRIMIR</span></div>'

    return f"""
  <div class="wrap">
    <div class="banner">
      <h1>SEMANA {week}</h1>
      <div class="meta">
        {meta_tag}
        <div>{escape(data["week_start"])} → {escape(data["week_end"])} · {year}</div>
        {incremento_line}
      </div>
    </div>
    {note_block}
    <table class="cuadrante">
      <thead>
        <tr class="row-evento">
          <th class="label-meta" colspan="3">EVENTO, FESTIVO</th>
          {festivo_row}
          {hours_head}
        </tr>
        <tr class="row-clima">
          <th class="label-meta" colspan="3">PREVISION CLIMATOLOGICA</th>
          {weather}
          {hours_head_blank}
        </tr>
        <tr class="row-personas">
          <th class="label-meta" colspan="3">PERSONAS EN TURNO</th>
          {personas_row}
          {hours_head_blank}
        </tr>
        <tr class="days">
          <th class="name-h">NOMBRE</th>
          <th class="num-h">RIDER</th>
          <th class="cond-h">PREFERENCIA</th>
          {day_headers}
          {hours_head_days}
        </tr>
      </thead>
      <tbody>
        {''.join(body_rows)}
      </tbody>
    </table>
    {summary_block}
  </div>
"""


def render_cuadrante_html(data: dict[str, Any]) -> str:
    week = data["week"]
    year = data["year"]
    body = render_cuadrante_body(data)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Cuadrante Semana {week} · {year}</title>
  <style>{CUADRANTE_CSS}</style>
</head>
<body>
{body}
</body>
</html>
"""
