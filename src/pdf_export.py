"""Exportación PDF del cuadrante (Chrome/Chromium headless)."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from copy import deepcopy
from pathlib import Path
from typing import Any

from .build import OUT, output_stem
from .render_html import CUADRANTE_CSS, render_cuadrante_body

# Candidatos: macOS local + Chromium en Linux/Docker (Railway)
_CHROME_CANDIDATES = (
    os.environ.get("CHROME_PATH"),
    os.environ.get("CHROMIUM_PATH"),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    shutil.which("chromium"),
    shutil.which("chromium-browser"),
    shutil.which("google-chrome"),
    shutil.which("google-chrome-stable"),
)


def find_chrome() -> Path:
    for candidate in _CHROME_CANDIDATES:
        if not candidate:
            continue
        path = Path(candidate)
        if path.exists() and path.is_file():
            return path
    raise RuntimeError(
        "No se encontró Google Chrome/Chromium para generar el PDF. "
        "En cloud instala chromium o define CHROME_PATH."
    )


def filter_riders_for_export(data: dict[str, Any]) -> dict[str, Any]:
    """Solo riders con turnos/horas; excluye huecos y call (ya filtrados aguas arriba)."""
    out = deepcopy(data)
    riders = [
        r
        for r in out.get("riders", [])
        if float(r.get("hours_assigned") or 0) > 0.05
        or any(any(day) for day in r.get("shifts_by_day", []))
    ]
    # renumerar rider #
    for i, r in enumerate(riders, start=1):
        r["id"] = i
    out["riders"] = riders
    if "totals" in out:
        out["totals"] = {
            **out["totals"],
            "riders": len(riders),
            "assigned_hours": round(sum(float(r["hours_assigned"]) for r in riders), 2),
            "contract_hours": round(sum(float(r["hours_contract"]) for r in riders), 2),
            "target_hours": round(sum(float(r["hours_target"]) for r in riders), 2),
        }
    return out


def render_pdf_html(data: dict[str, Any]) -> str:
    """HTML limpio para PDF: 1 hoja A4 apaisada, sin incremento ni NO IMPRIMIR."""
    filtered = filter_riders_for_export(data)
    body = render_cuadrante_body(filtered, for_pdf=True)
    week = filtered["week"]
    year = filtered["year"]
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <title>Cuadrante Semana {week} · {year}</title>
  <style>
{CUADRANTE_CSS}
  @page {{
    size: A4 landscape;
    margin: 3mm;
  }}
  html, body {{
    background: #fff !important;
    padding: 0 !important;
    margin: 0 !important;
    overflow: hidden !important;
  }}
  /* Encajar todo en 1 hoja A4 apaisada */
  .wrap {{
    border: 0 !important;
    max-width: none !important;
    width: 100% !important;
    box-shadow: none !important;
    zoom: 0.72;
  }}
  @media print {{
    .wrap {{ zoom: 0.72; }}
  }}
  .note, .summary, .legend, .no-print, .no-print-tag {{
    display: none !important;
  }}
  .banner {{
    padding: 3px 6px !important;
  }}
  .banner h1 {{
    font-size: 16px !important;
  }}
  .banner .meta {{
    font-size: 9px !important;
  }}
  table.cuadrante {{
    font-size: 7px !important;
  }}
  table.cuadrante th,
  table.cuadrante td {{
    padding: 1px 2px !important;
  }}
  .name {{ font-size: 7.5px !important; }}
  .cc {{ font-size: 6.5px !important; }}
  .cond {{ font-size: 6.5px !important; padding: 2px !important; }}
  .shift {{ padding: 1px 2px !important; margin: 0 !important; }}
  .shift .locale, .shift .hours {{ font-size: 6.5px !important; }}
  .day-cell {{ min-height: 0 !important; }}
  .dow {{ font-size: 8px !important; }}
  .dom {{ font-size: 7px !important; }}
  thead .label-meta {{ font-size: 7px !important; }}
  </style>
</head>
<body>
{body}
</body>
</html>
"""


def export_pdf(data: dict[str, Any], output_dir: Path | None = None) -> Path:
    chrome = find_chrome()

    out_dir = output_dir or OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = output_stem(data["week"], data["year"], float(data.get("extra_hours_pct") or 0))
    pdf_path = out_dir / f"{stem}.pdf"

    html = render_pdf_html(data)
    with tempfile.TemporaryDirectory(prefix="cuadrante_pdf_") as tmp:
        tmp_path = Path(tmp)
        html_path = tmp_path / "cuadrante.html"
        html_path.write_text(html, encoding="utf-8")
        # Chrome escribe en path absoluto
        tmp_pdf = tmp_path / "out.pdf"
        cmd = [
            str(chrome),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--no-pdf-header-footer",
            f"--print-to-pdf={tmp_pdf}",
            "--print-to-pdf-no-header",
            html_path.resolve().as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        if proc.returncode != 0 or not tmp_pdf.exists():
            raise RuntimeError(
                "Chrome/Chromium no pudo generar el PDF: "
                + (proc.stderr or proc.stdout or f"code={proc.returncode}")
            )
        shutil.copyfile(tmp_pdf, pdf_path)

    return pdf_path
