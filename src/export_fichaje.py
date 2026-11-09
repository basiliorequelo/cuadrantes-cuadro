"""Export Excel de fichaje local (formato Rider N)."""

from __future__ import annotations

import argparse
import re
import zipfile
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font

from .build import OUT, build_cuadrante
from .fichaje_simulate import save_fichaje_json, simulate_fichaje

FICHAJE_OUT = OUT / "fichaje"


def _safe_filename(text: str) -> str:
    cleaned = re.sub(r"[^\w\-]+", "_", text.strip(), flags=re.UNICODE)
    return cleaned.strip("_") or "rider"


def write_rider_xlsx(
    rider: dict[str, Any],
    *,
    generated_at: str,
    path: Path | None = None,
) -> Path:
    """Escribe un xlsx con columnas Dia | Fecha Inicio | Fecha Fin | Horas."""
    wb = Workbook()
    ws = wb.active
    ws.title = "sheet1"

    font = Font(name="Arial", size=11)
    bold = Font(name="Arial", size=11, bold=True)

    rider_id = int(rider["id"])
    ws["A1"] = f"Rider {rider_id}"
    ws["A1"].font = bold

    ws["A3"] = f"Fecha : {generated_at}"
    ws["A3"].font = font

    headers = ("Dia", "Fecha Inicio", "Fecha Fin", "Horas")
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(5, col, header)
        cell.font = bold

    for row_i, session in enumerate(rider.get("sessions") or [], start=6):
        ws.cell(row_i, 1, session["dia"]).font = font
        ws.cell(row_i, 2, session["fecha_inicio"]).font = font
        ws.cell(row_i, 3, session["fecha_fin"]).font = font
        cell_h = ws.cell(row_i, 4, float(session["horas"]))
        cell_h.font = font
        cell_h.number_format = "0.############"

    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 22
    ws.column_dimensions["C"].width = 22
    ws.column_dimensions["D"].width = 14

    FICHAJE_OUT.mkdir(parents=True, exist_ok=True)
    display = _safe_filename(str(rider.get("display_name") or rider.get("name") or rider_id))
    out = path or (FICHAJE_OUT / f"Rider_{rider_id}_{display}.xlsx")
    wb.save(out)
    return out


def render_compare_html(payload: dict[str, Any]) -> str:
    rows = []
    for r in payload.get("riders", []):
        delta = r.get("delta_pct", 0)
        color = "#1e7e34" if abs(delta) <= 8 else "#c0392b"
        rows.append(
            "<tr>"
            f"<td>{r['id']}</td>"
            f"<td>{r.get('display_name') or r.get('name')}</td>"
            f"<td>{r.get('cuadrante_hours', 0):g}</td>"
            f"<td>{r.get('fichaje_hours', 0):g}</td>"
            f"<td style='color:{color};font-weight:700'>{delta:+.2f}%</td>"
            f"<td>{len(r.get('sessions') or [])}</td>"
            "</tr>"
        )
    week = payload.get("week")
    year = payload.get("year")
    gen = payload.get("generated_at", "")
    var = payload.get("variation") or {}
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <title>Fichaje vs cuadrante · S{week} {year}</title>
  <style>
    body {{ font-family: Arial, Helvetica, sans-serif; margin: 24px; background: #f7f9fb; color: #102a43; }}
    h1 {{ font-size: 20px; margin: 0 0 8px; }}
    .meta {{ color: #486581; margin-bottom: 16px; font-size: 13px; }}
    table {{ border-collapse: collapse; width: 100%; max-width: 900px; background: #fff; }}
    th, td {{ border: 1px solid #d9e2ec; padding: 8px 10px; text-align: left; font-size: 13px; }}
    th {{ background: #243b53; color: #fff; }}
    tr:nth-child(even) td {{ background: #f0f4f8; }}
  </style>
</head>
<body>
  <h1>Hoja de fichaje · Semana {week} · {year}</h1>
  <div class="meta">
    Cabecera cron (lunes post-semana): {gen} · Duración ±{var.get('min_pct', 4):g}–{var.get('max_pct', 8):g}%
    · Inicio con jitter · Solo local (no PROD)
  </div>
  <table>
    <thead>
      <tr>
        <th>#</th><th>Rider</th><th>Horas cuadrante</th>
        <th>Horas fichaje</th><th>Δ %</th><th>Sesiones</th>
      </tr>
    </thead>
    <tbody>
      {''.join(rows) or '<tr><td colspan="6">Sin turnos</td></tr>'}
    </tbody>
  </table>
</body>
</html>
"""


def export_fichaje_week(
    year: int,
    week: int,
    extra_hours_pct: float = 0.0,
    *,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if data is None:
        data = build_cuadrante(year, week, extra_hours_pct)
    payload = simulate_fichaje(data)
    json_path = save_fichaje_json(payload)

    xlsx_paths: list[Path] = []
    for rider in payload["riders"]:
        display = _safe_filename(str(rider.get("display_name") or rider["id"]))
        path = FICHAJE_OUT / f"Rider_{rider['id']}_{display}_S{week}_{year}.xlsx"
        xlsx_paths.append(
            write_rider_xlsx(rider, generated_at=payload["generated_at"], path=path)
        )

    compare_path = FICHAJE_OUT / f"comparativa_S{week}_{year}.html"
    FICHAJE_OUT.mkdir(parents=True, exist_ok=True)
    compare_path.write_text(render_compare_html(payload), encoding="utf-8")

    zip_path = FICHAJE_OUT / f"fichajes_S{week}_{year}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in xlsx_paths:
            zf.write(p, arcname=p.name)
        zf.write(compare_path, arcname=compare_path.name)

    return {
        "payload": payload,
        "json": json_path,
        "xlsx": xlsx_paths,
        "compare_html": compare_path,
        "zip": zip_path,
    }


def build_fichaje_zip_bytes(
    year: int, week: int, extra_hours_pct: float = 0.0
) -> tuple[bytes, str, dict[str, Any]]:
    """Genera ZIP en memoria para el endpoint del preview."""
    result = export_fichaje_week(year, week, extra_hours_pct)
    raw = result["zip"].read_bytes()
    filename = result["zip"].name
    return raw, filename, result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Exporta hojas de fichaje locales (formato Rider N)"
    )
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--week", type=int, required=True)
    parser.add_argument("--extra-hours-pct", type=float, default=0.0)
    args = parser.parse_args(argv)

    result = export_fichaje_week(args.year, args.week, args.extra_hours_pct)
    payload = result["payload"]
    print(
        f"Semana {payload['week']}/{payload['year']}: "
        f"{len(payload['riders'])} riders · JSON {result['json']}"
    )
    for p in result["xlsx"]:
        print(f"  xlsx {p}")
    print(f"  comparativa {result['compare_html']}")
    print(f"  zip {result['zip']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
