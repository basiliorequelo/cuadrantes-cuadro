"""Export Excel de pedidos por rider (resumen + detalle diario)."""

from __future__ import annotations

import argparse
import re
import zipfile
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font, PatternFill

from .build import DATA, OUT, build_cuadrante
from .fichaje_simulate import simulate_fichaje
from .pedidos_simulate import (
    DEFAULT_MEDIA,
    DEFAULT_OSCILACION_PCT,
    allocate_pedidos,
    save_pedidos_json,
)

PEDIDOS_OUT = OUT / "pedidos"
LOGO_PATH = DATA / "brand" / "logo_go_delivery_light.png"

# Paleta GO delivery (verde neón del logo)
GO_GREEN = "00FF00"
GO_GREEN_SOFT = "E8FFE8"
GO_GREEN_MID = "B8FFB8"
GO_INK = "111111"
GO_MUTED = "1A1A1A"


def _safe_filename(text: str) -> str:
    import unicodedata

    normalized = unicodedata.normalize("NFKD", text.strip())
    ascii_text = "".join(c for c in normalized if not unicodedata.combining(c))
    cleaned = re.sub(r"[^\w\-]+", "_", ascii_text, flags=re.ASCII)
    return cleaned.strip("_") or "rider"


def _add_logo(ws) -> bool:
    """Inserta el logo GO en A1. Devuelve True si se embebió."""
    if not LOGO_PATH.exists():
        return False
    # Espacio reservado para el logo (compatible Excel / Numbers)
    ws.merge_cells("A1:B3")
    for r in (1, 2, 3):
        ws.row_dimensions[r].height = 22
    try:
        img = XLImage(str(LOGO_PATH.resolve()))
        img.width = 200
        img.height = 64
        ws.add_image(img, "A1")
        return True
    except Exception:
        return False


def write_pedidos_xlsx(
    rider: dict[str, Any],
    *,
    generated_at: str,
    path: Path | None = None,
) -> Path:
    """Informe por rider: logo GO + resumen global + detalle diario."""
    wb = Workbook()
    ws = wb.active
    ws.title = "pedidos"

    font = Font(name="Arial", size=11, color=GO_INK)
    bold = Font(name="Arial", size=11, bold=True, color=GO_INK)
    title = Font(name="Arial", size=14, bold=True, color=GO_INK)
    brand = Font(name="Arial", size=16, bold=True, color="00AA00")
    brand_sub = Font(name="Arial", size=11, bold=True, color="0A7A0A")
    section = Font(name="Arial", size=11, bold=True, color="0A7A0A")
    header_fill = PatternFill("solid", fgColor="111111")
    header_font = Font(name="Arial", size=11, bold=True, color=GO_GREEN)
    day_fill = PatternFill("solid", fgColor=GO_GREEN_SOFT)
    day_font = Font(name="Arial", size=11, bold=True, color=GO_INK)
    accent_fill = PatternFill("solid", fgColor=GO_GREEN_MID)

    has_logo = _add_logo(ws)

    display = str(rider.get("display_name") or rider.get("name") or rider["id"])
    total_pedidos = int(rider.get("pedidos") or 0)
    horas = float(rider.get("horas_servicio") or rider.get("fichaje_hours") or 0)
    media = float(rider.get("media_pedidos_hora") or rider.get("pedidos_por_hora") or 0)

    # Cabecera de marca siempre visible (aunque el visor no pinte la imagen)
    ws["C1"] = "GO delivery"
    ws["C1"].font = brand
    ws["C2"] = "Informe de pedidos"
    ws["C2"].font = brand_sub
    ws["C3"] = display
    ws["C3"].font = title
    if not has_logo:
        ws["A1"] = "GO"
        ws["A1"].font = Font(name="Arial", size=28, bold=True, color=GO_GREEN)

    ws["A5"] = f"Total pedidos del rango: {total_pedidos}"
    ws["A5"].font = bold
    ws["A5"].fill = accent_fill
    ws["A6"] = f"Horas de servicio: {horas:g}"
    ws["A6"].font = font
    ws["A7"] = f"Media pedidos/hora: {media:.2f}"
    ws["A7"].font = font
    ws["A8"] = f"Fecha : {generated_at}"
    ws["A8"].font = font

    row = 10
    days = rider.get("days") or []
    if not days and rider.get("orders"):
        from .pedidos_simulate import group_orders_by_day

        days = group_orders_by_day(rider.get("orders") or [], rider.get("sessions") or [])

    for day_block in days:
        for col, value in enumerate(
            (
                f"Día {day_block['dia']}",
                f"Pedidos: {day_block['pedidos']}",
                f"Horas servicio: {day_block['horas_servicio']:g}",
                f"Media ped/h: {day_block['media_pedidos_hora']:.2f}",
            ),
            start=1,
        ):
            cell = ws.cell(row, col, value)
            cell.font = day_font
            cell.fill = day_fill
        row += 1

        ws.cell(row, 1, "Detalles del servicio").font = section
        row += 1

        headers = ("Hora de día", "Hora de entrega", "Tiempo de reparto")
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row, col, header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="left")
        row += 1

        for order in day_block.get("orders") or []:
            ws.cell(row, 1, order.get("hora_dia") or order.get("fecha_pedido")).font = font
            ws.cell(row, 2, order.get("hora_entrega") or "").font = font
            ws.cell(row, 3, order.get("tiempo_reparto") or "").font = font
            row += 1

        row += 1

    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 28

    PEDIDOS_OUT.mkdir(parents=True, exist_ok=True)
    safe = _safe_filename(display)
    out = path or (PEDIDOS_OUT / f"Pedidos_{safe}.xlsx")
    wb.save(out)
    return out


def render_compare_html(payload: dict[str, Any]) -> str:
    rows = []
    for r in payload.get("riders", []):
        rows.append(
            "<tr>"
            f"<td>{r['id']}</td>"
            f"<td>{r.get('display_name') or r.get('name')}</td>"
            f"<td>{r.get('horas_servicio', r.get('fichaje_hours', 0)):g}</td>"
            f"<td>{r.get('pedidos', 0)}</td>"
            f"<td>{r.get('media_pedidos_hora', r.get('pedidos_por_hora', 0)):.2f}</td>"
            f"<td>{r.get('weight_factor', 1):.3f}</td>"
            "</tr>"
        )
    week = payload.get("week")
    year = payload.get("year")
    gen = payload.get("generated_at", "")
    logo = ""
    if LOGO_PATH.exists():
        # Comparativa local: ruta relativa no aplica en HTML suelto; embeber no hace falta
        logo = '<div class="brand">GO delivery</div>'
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <title>Pedidos vs fichaje · S{week} {year}</title>
  <style>
    body {{ font-family: Arial, Helvetica, sans-serif; margin: 24px; background: #f4fff4; color: #111; }}
    .brand {{ color: #00aa00; font-weight: 900; letter-spacing: .04em; margin-bottom: 6px; }}
    h1 {{ font-size: 20px; margin: 0 0 8px; color: #111; }}
    .meta {{ color: #1a1a1a; margin-bottom: 16px; font-size: 13px; font-weight: 600; }}
    table {{ border-collapse: collapse; width: 100%; max-width: 960px; background: #fff; }}
    th, td {{ border: 1px solid #b8ffb8; padding: 8px 10px; text-align: left; font-size: 13px; color: #111; }}
    th {{ background: #111; color: #00ff00; }}
    tr:nth-child(even) td {{ background: #e8ffe8; }}
  </style>
</head>
<body>
  {logo}
  <h1>Pedidos · Semana {week} · {year}</h1>
  <div class="meta">
    Generado: {gen} · Media {payload.get('media', 0):g} ped/h ·
    Total {payload.get('total_pedidos', 0)} · Oscilación ±{payload.get('oscilacion_pct', 0):g}% ·
    Horas firma {payload.get('total_fichaje_hours', 0):g}
  </div>
  <table>
    <thead>
      <tr>
        <th>#</th><th>Nombre</th><th>Horas servicio</th>
        <th>Pedidos</th><th>Media ped/h</th><th>Factor</th>
      </tr>
    </thead>
    <tbody>
      {''.join(rows) or '<tr><td colspan="6">Sin pedidos</td></tr>'}
    </tbody>
  </table>
</body>
</html>
"""


def export_pedidos_week(
    year: int,
    week: int,
    extra_hours_pct: float = 0.0,
    *,
    media: float | None = None,
    total_pedidos: int | None = None,
    oscilacion_pct: float = DEFAULT_OSCILACION_PCT,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if data is None:
        data = build_cuadrante(year, week, extra_hours_pct)
    fichaje = simulate_fichaje(data)
    payload = allocate_pedidos(
        fichaje,
        media=media,
        total_pedidos=total_pedidos,
        oscilacion_pct=oscilacion_pct,
    )
    json_path = save_pedidos_json(payload)

    xlsx_paths: list[Path] = []
    for rider in payload["riders"]:
        if not rider.get("orders"):
            continue
        display = _safe_filename(str(rider.get("display_name") or rider["id"]))
        path = PEDIDOS_OUT / f"Pedidos_{display}_S{week}_{year}.xlsx"
        xlsx_paths.append(
            write_pedidos_xlsx(rider, generated_at=payload["generated_at"], path=path)
        )

    compare_path = PEDIDOS_OUT / f"comparativa_pedidos_S{week}_{year}.html"
    PEDIDOS_OUT.mkdir(parents=True, exist_ok=True)
    compare_path.write_text(render_compare_html(payload), encoding="utf-8")

    zip_path = PEDIDOS_OUT / f"pedidos_S{week}_{year}.zip"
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


def build_pedidos_zip_bytes(
    year: int,
    week: int,
    extra_hours_pct: float = 0.0,
    *,
    media: float | None = None,
    total_pedidos: int | None = None,
    oscilacion_pct: float = DEFAULT_OSCILACION_PCT,
) -> tuple[bytes, str, dict[str, Any]]:
    result = export_pedidos_week(
        year,
        week,
        extra_hours_pct,
        media=media,
        total_pedidos=total_pedidos,
        oscilacion_pct=oscilacion_pct,
    )
    raw = result["zip"].read_bytes()
    return raw, result["zip"].name, result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Exporta Excel de pedidos (Utrera)")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--week", type=int, required=True)
    parser.add_argument("--extra-hours-pct", type=float, default=0.0)
    parser.add_argument("--media", type=float, default=DEFAULT_MEDIA)
    parser.add_argument("--total", type=int, default=None)
    parser.add_argument("--oscilacion", type=float, default=DEFAULT_OSCILACION_PCT)
    args = parser.parse_args(argv)
    result = export_pedidos_week(
        args.year,
        args.week,
        args.extra_hours_pct,
        media=None if args.total is not None else args.media,
        total_pedidos=args.total,
        oscilacion_pct=args.oscilacion,
    )
    payload = result["payload"]
    print(
        f"Pedidos S{args.week}/{args.year}: {payload['total_pedidos']} · "
        f"media {payload['media']:g} · ZIP {result['zip']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
