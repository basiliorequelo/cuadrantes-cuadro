"""Previsualización interactiva del cuadrante con incremento en vivo."""

from __future__ import annotations

import argparse
import json
import os
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .build import build_cuadrante, export_cuadrante
from .export_fichaje import build_fichaje_zip_bytes, export_fichaje_week
from .export_pedidos import build_pedidos_zip_bytes
from .pdf_export import export_pdf
from .pedidos_simulate import DEFAULT_MEDIA, DEFAULT_OSCILACION_PCT
from .render_html import CUADRANTE_CSS, render_cuadrante_body


def interactive_page(year: int, week: int, extra_hours_pct: float) -> str:
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Preview Cuadrante · Semana {week} · {year}</title>
  <style>
{CUADRANTE_CSS}
    :root {{
      --panel: #102a43;
      --accent: #27ae60;
      --warn: #f39c12;
    }}
    /* Override del CSS de cuadrante en la shell del preview */
    body {{
      margin: 0;
      padding: 0;
      font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
      background: linear-gradient(160deg, #e8eef2 0%, #f7f9fb 40%, #dde7ef 100%);
    }}
    .controls {{
      position: sticky;
      top: 0;
      z-index: 50;
      background: var(--panel);
      color: #fff;
      padding: 12px 16px;
      display: flex;
      flex-wrap: wrap;
      gap: 14px 20px;
      align-items: center;
      box-shadow: 0 4px 18px rgba(0,0,0,.25);
    }}
    .controls h2 {{
      margin: 0;
      font-size: 15px;
      letter-spacing: .03em;
      white-space: nowrap;
    }}
    .ctrl {{
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 13px;
    }}
    .ctrl label {{ opacity: .9; }}
    .ctrl input[type="range"] {{
      width: min(280px, 42vw);
      accent-color: var(--accent);
    }}
    .ctrl input[type="number"],
    .ctrl input[type="date"],
    .ctrl select {{
      padding: 4px 6px;
      border: 1px solid #486581;
      border-radius: 4px;
      background: #243b53;
      color: #fff;
      font-weight: 700;
    }}
    .ctrl input[type="number"] {{ width: 70px; }}
    .ctrl input.nav-year {{ width: 72px; }}
    .ctrl input.nav-week {{ width: 56px; }}
    .ctrl input.media-num {{ width: 64px; }}
    .ctrl input.total-num {{ width: 80px; }}
    .ctrl input[type="date"] {{ width: 140px; color-scheme: dark; }}
    .pct-value {{
      min-width: 52px;
      font-weight: 800;
      font-size: 18px;
      color: #9aefc3;
    }}
    .btn {{
      border: 0;
      border-radius: 6px;
      padding: 8px 14px;
      font-weight: 700;
      cursor: pointer;
      font-size: 13px;
    }}
    .btn-gen {{ background: var(--accent); color: #fff; }}
    .btn-gen:disabled {{ opacity: .55; cursor: wait; }}
    .btn-pdf {{ background: #c0392b; color: #fff; }}
    .btn-pdf:disabled {{ opacity: .55; cursor: wait; }}
    .btn-fichaje {{ background: #0c6b58; color: #fff; }}
    .btn-fichaje:disabled {{ opacity: .55; cursor: wait; }}
    .btn-pedidos {{ background: #6b5b3e; color: #fff; }}
    .btn-pedidos:disabled {{ opacity: .55; cursor: wait; }}
    .btn-mute {{ background: #486581; color: #fff; }}
    .btn-nav {{ background: #334e68; color: #fff; min-width: 36px; padding: 8px 10px; }}
    .week-range {{
      font-size: 12px;
      font-weight: 700;
      color: #9fb3c8;
      min-width: 170px;
    }}
    .status {{
      font-size: 12px;
      opacity: .9;
      margin-left: auto;
    }}
    .status.ok {{ color: #9aefc3; }}
    .status.err {{ color: #ffbdbd; }}
    .status.busy {{ color: var(--warn); }}
    #board {{ padding: 12px 16px 24px; }}
    #board .wrap {{ margin: 0 auto; }}
    .hint {{
      font-size: 11px;
      opacity: .75;
      width: 100%;
    }}
  </style>
</head>
<body>
  <div class="controls no-print">
    <h2 id="title">PREVIEW · SEMANA {week} · {year}</h2>
    <div class="ctrl">
      <button class="btn btn-nav" id="btnPrev" type="button" title="Semana anterior">◀</button>
      <label for="navYear">Año</label>
      <input id="navYear" class="nav-year" type="number" min="2020" max="2035" step="1" value="{year}" />
      <label for="navWeek">Semana</label>
      <input id="navWeek" class="nav-week" type="number" min="1" max="53" step="1" value="{week}" />
      <button class="btn btn-nav" id="btnNext" type="button" title="Semana siguiente">▶</button>
    </div>
    <div class="ctrl">
      <label for="navDate">Fecha</label>
      <input id="navDate" type="date" />
      <span class="week-range" id="weekRange">—</span>
    </div>
    <div class="ctrl">
      <label for="pct">Ampliar horas</label>
      <input id="pct" type="range" min="0" max="100" step="1" value="{extra_hours_pct:g}" />
      <input id="pctNum" type="number" min="0" max="100" step="1" value="{extra_hours_pct:g}" />
      <span class="pct-value" id="pctLabel">+{extra_hours_pct:g}%</span>
    </div>
    <div class="ctrl">
      <label for="media">Media ped/h</label>
      <input id="media" class="media-num" type="number" min="0.1" max="20" step="0.1" value="{DEFAULT_MEDIA:g}" />
    </div>
    <div class="ctrl">
      <label for="totalPed">Pedidos semana</label>
      <input id="totalPed" type="range" min="0" max="2000" step="1" value="0" />
      <input id="totalPedNum" class="total-num" type="number" min="0" max="5000" step="1" value="0" />
    </div>
    <div class="ctrl">
      <label for="osc">Oscilación ±%</label>
      <input id="osc" type="range" min="0" max="40" step="1" value="{DEFAULT_OSCILACION_PCT:g}" />
      <input id="oscNum" type="number" min="0" max="40" step="1" value="{DEFAULT_OSCILACION_PCT:g}" />
      <span class="pct-value" id="oscLabel">±{DEFAULT_OSCILACION_PCT:g}%</span>
    </div>
    <button class="btn btn-gen" id="btnGenerate" type="button">Generar HTML/JSON</button>
    <button class="btn btn-pdf" id="btnPdf" type="button">Descargar PDF</button>
    <button class="btn btn-fichaje" id="btnFichaje" type="button">Descargar fichajes</button>
    <button class="btn btn-pedidos" id="btnPedidos" type="button">Descargar pedidos</button>
    <button class="btn btn-mute" id="btnReload" type="button">Recalcular</button>
    <div class="status" id="status">Listo</div>
    <div class="hint">
      Navega por año/semana o elige una fecha: se regenera con los trabajadores de alta en esa semana.
      PDF: solo riders con turnos, sin call ni columnas NO IMPRIMIR.
      Fichajes: Excel por rider con ±4–8% y llegada variable — solo local, no PROD.
      Pedidos: media y total ligados a horas de firma; oscilación reparte peso entre riders.
    </div>
  </div>
  <div id="board">Cargando…</div>
  <script>
    const pctRange = document.getElementById('pct');
    const pctNum = document.getElementById('pctNum');
    const pctLabel = document.getElementById('pctLabel');
    const mediaEl = document.getElementById('media');
    const totalPed = document.getElementById('totalPed');
    const totalPedNum = document.getElementById('totalPedNum');
    const osc = document.getElementById('osc');
    const oscNum = document.getElementById('oscNum');
    const oscLabel = document.getElementById('oscLabel');
    const statusEl = document.getElementById('status');
    const board = document.getElementById('board');
    const titleEl = document.getElementById('title');
    const navYear = document.getElementById('navYear');
    const navWeek = document.getElementById('navWeek');
    const navDate = document.getElementById('navDate');
    const weekRange = document.getElementById('weekRange');
    const btnGenerate = document.getElementById('btnGenerate');
    const btnPdf = document.getElementById('btnPdf');
    const btnFichaje = document.getElementById('btnFichaje');
    const btnPedidos = document.getElementById('btnPedidos');
    const btnReload = document.getElementById('btnReload');
    const btnPrev = document.getElementById('btnPrev');
    const btnNext = document.getElementById('btnNext');
    let timer = null;
    let currentYear = {year};
    let currentWeek = {week};
    let currentPct = Number(pctRange.value) || 0;
    let currentMedia = Number(mediaEl.value) || {DEFAULT_MEDIA:g};
    let currentTotal = 0;
    let currentOsc = Number(osc.value) || {DEFAULT_OSCILACION_PCT:g};
    let lastFichajeHours = 0;
    let syncingPedidos = false;
    let busy = false;
    let syncingDate = false;

    function setStatus(text, kind) {{
      statusEl.textContent = text;
      statusEl.className = 'status' + (kind ? ' ' + kind : '');
    }}

    function isoWeekParts(d) {{
      // Copia ligera de ISO week
      const date = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
      const dayNum = date.getUTCDay() || 7;
      date.setUTCDate(date.getUTCDate() + 4 - dayNum);
      const yearStart = new Date(Date.UTC(date.getUTCFullYear(), 0, 1));
      const weekNo = Math.ceil((((date - yearStart) / 86400000) + 1) / 7);
      return {{ year: date.getUTCFullYear(), week: weekNo }};
    }}

    function mondayOfIsoWeek(year, week) {{
      const simple = new Date(Date.UTC(year, 0, 1 + (week - 1) * 7));
      const dow = simple.getUTCDay() || 7;
      const monday = new Date(simple);
      monday.setUTCDate(simple.getUTCDate() - dow + 1);
      // Ajuste fino: usar fromisocalendar equivalente
      const jan4 = new Date(Date.UTC(year, 0, 4));
      const jan4Dow = jan4.getUTCDay() || 7;
      const week1Monday = new Date(jan4);
      week1Monday.setUTCDate(jan4.getUTCDate() - jan4Dow + 1);
      const result = new Date(week1Monday);
      result.setUTCDate(week1Monday.getUTCDate() + (week - 1) * 7);
      return result;
    }}

    function fmtISO(d) {{
      const y = d.getUTCFullYear();
      const m = String(d.getUTCMonth() + 1).padStart(2, '0');
      const day = String(d.getUTCDate()).padStart(2, '0');
      return y + '-' + m + '-' + day;
    }}

    function syncNavUI() {{
      navYear.value = String(currentYear);
      navWeek.value = String(currentWeek);
      titleEl.textContent = 'PREVIEW · SEMANA ' + currentWeek + ' · ' + currentYear;
      const mon = mondayOfIsoWeek(currentYear, currentWeek);
      const sun = new Date(mon);
      sun.setUTCDate(mon.getUTCDate() + 6);
      syncingDate = true;
      navDate.value = fmtISO(mon);
      syncingDate = false;
      weekRange.textContent = fmtISO(mon) + ' → ' + fmtISO(sun);
      const qs = new URLSearchParams({{ year: String(currentYear), week: String(currentWeek) }});
      history.replaceState(null, '', '/?' + qs.toString());
    }}

    function syncPctLabel(v) {{
      currentPct = Number(v) || 0;
      pctRange.value = String(currentPct);
      pctNum.value = String(currentPct);
      pctLabel.textContent = '+' + currentPct + '%';
    }}

    function syncOscLabel(v) {{
      currentOsc = Number(v) || 0;
      osc.value = String(currentOsc);
      oscNum.value = String(currentOsc);
      oscLabel.textContent = '±' + currentOsc + '%';
    }}

    function applyTotalFromMedia() {{
      if (!lastFichajeHours) return;
      syncingPedidos = true;
      currentTotal = Math.max(0, Math.round(currentMedia * lastFichajeHours));
      const max = Math.max(2000, currentTotal);
      totalPed.max = String(max);
      totalPed.value = String(currentTotal);
      totalPedNum.value = String(currentTotal);
      syncingPedidos = false;
    }}

    function applyMediaFromTotal() {{
      if (!lastFichajeHours) {{
        currentMedia = Number(mediaEl.value) || 0;
        return;
      }}
      syncingPedidos = true;
      currentMedia = currentTotal / lastFichajeHours;
      mediaEl.value = String(Math.round(currentMedia * 100) / 100);
      syncingPedidos = false;
    }}

    async function loadCuadrante() {{
      if (busy) return;
      busy = true;
      setStatus('Recalculando semana ' + currentWeek + '…', 'busy');
      try {{
        const res = await fetch(
          '/api/cuadrante?year=' + currentYear +
          '&week=' + currentWeek +
          '&extra_hours_pct=' + encodeURIComponent(currentPct)
        );
        const payload = await res.json();
        if (!res.ok) throw new Error(payload.error || 'Error al calcular');
        board.innerHTML = payload.html;
        const t = payload.data.totals;
        const boundsOk = payload.data.mins_ok && (payload.data.maxs_ok !== false);
        const mins = boundsOk ? 'Rangos OK' : 'Fuera de min/máx';
        lastFichajeHours = Number(t.assigned_hours) || 0;
        applyTotalFromMedia();
        setStatus(
          mins + ' · ' + t.riders + ' riders · Contrato ' + t.contract_hours +
          'h · Objetivo ' + t.target_hours + 'h · Asignadas ' + t.assigned_hours +
          'h · Pedidos ~' + currentTotal,
          boundsOk ? 'ok' : 'err'
        );
        // sincronizar rango real del backend
        if (payload.data.week_start && payload.data.week_end) {{
          weekRange.textContent = payload.data.week_start + ' → ' + payload.data.week_end;
          syncingDate = true;
          navDate.value = payload.data.week_start;
          syncingDate = false;
        }}
      }} catch (err) {{
        board.innerHTML = '<div style="padding:24px;color:#c0392b;font-weight:700;">' +
          String(err.message || err) + '</div>';
        setStatus(String(err.message || err), 'err');
      }} finally {{
        busy = false;
      }}
    }}

    function goToWeek(year, week) {{
      let y = Number(year);
      let w = Number(week);
      if (!y || !w) return;
      // normalizar overflow de semanas
      if (w < 1) {{ y -= 1; w = 52; }}
      if (w > 53) {{ y += 1; w = 1; }}
      currentYear = y;
      currentWeek = w;
      syncNavUI();
      loadCuadrante();
    }}

    function schedulePctLoad(v) {{
      syncPctLabel(v);
      clearTimeout(timer);
      timer = setTimeout(() => loadCuadrante(), 180);
    }}

    pctRange.addEventListener('input', (e) => schedulePctLoad(e.target.value));
    pctNum.addEventListener('change', (e) => schedulePctLoad(e.target.value));
    pctNum.addEventListener('keydown', (e) => {{
      if (e.key === 'Enter') schedulePctLoad(e.target.value);
    }});

    mediaEl.addEventListener('change', () => {{
      if (syncingPedidos) return;
      currentMedia = Math.max(0, Number(mediaEl.value) || 0);
      applyTotalFromMedia();
    }});
    totalPed.addEventListener('input', (e) => {{
      if (syncingPedidos) return;
      currentTotal = Math.max(0, Number(e.target.value) || 0);
      totalPedNum.value = String(currentTotal);
      applyMediaFromTotal();
    }});
    totalPedNum.addEventListener('change', (e) => {{
      if (syncingPedidos) return;
      currentTotal = Math.max(0, Number(e.target.value) || 0);
      totalPed.value = String(Math.min(Number(totalPed.max), currentTotal));
      applyMediaFromTotal();
    }});
    osc.addEventListener('input', (e) => syncOscLabel(e.target.value));
    oscNum.addEventListener('change', (e) => syncOscLabel(e.target.value));

    navYear.addEventListener('change', () => goToWeek(navYear.value, navWeek.value));
    navWeek.addEventListener('change', () => goToWeek(navYear.value, navWeek.value));
    navYear.addEventListener('keydown', (e) => {{
      if (e.key === 'Enter') goToWeek(navYear.value, navWeek.value);
    }});
    navWeek.addEventListener('keydown', (e) => {{
      if (e.key === 'Enter') goToWeek(navYear.value, navWeek.value);
    }});
    btnPrev.addEventListener('click', () => goToWeek(currentYear, currentWeek - 1));
    btnNext.addEventListener('click', () => goToWeek(currentYear, currentWeek + 1));
    btnReload.addEventListener('click', () => loadCuadrante());

    navDate.addEventListener('change', () => {{
      if (syncingDate || !navDate.value) return;
      const parts = navDate.value.split('-').map(Number);
      const d = new Date(parts[0], parts[1] - 1, parts[2]);
      const iso = isoWeekParts(d);
      goToWeek(iso.year, iso.week);
    }});

    btnGenerate.addEventListener('click', async () => {{
      btnGenerate.disabled = true;
      setStatus('Generando ficheros…', 'busy');
      try {{
        const res = await fetch('/api/generate', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{
            year: currentYear,
            week: currentWeek,
            extra_hours_pct: currentPct
          }}),
        }});
        const payload = await res.json();
        if (!res.ok) throw new Error(payload.error || 'No se pudo generar');
        setStatus('Guardado: ' + payload.html + ' · ' + payload.json, 'ok');
      }} catch (err) {{
        setStatus(String(err.message || err), 'err');
      }} finally {{
        btnGenerate.disabled = false;
      }}
    }});

    async function downloadZip(url, fallbackName, btn, busyMsg) {{
      btn.disabled = true;
      setStatus(busyMsg, 'busy');
      try {{
        const res = await fetch(url);
        if (!res.ok) {{
          let msg = 'Error en descarga';
          try {{
            const err = await res.json();
            msg = err.error || msg;
          }} catch (_) {{}}
          throw new Error(msg);
        }}
        const blob = await res.blob();
        const disp = res.headers.get('Content-Disposition') || '';
        const match = /filename="?([^"]+)"?/.exec(disp);
        const filename = match ? match[1] : fallbackName;
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(a.href);
        setStatus('Descargado: ' + filename, 'ok');
      }} catch (err) {{
        setStatus(String(err.message || err), 'err');
      }} finally {{
        btn.disabled = false;
      }}
    }}

    btnPdf.addEventListener('click', () => {{
      const url = '/api/pdf?year=' + currentYear +
        '&week=' + currentWeek +
        '&extra_hours_pct=' + encodeURIComponent(currentPct);
      downloadZip(url, 'semana_' + currentWeek + '_' + currentYear + '.pdf', btnPdf, 'Generando PDF…');
    }});

    btnFichaje.addEventListener('click', () => {{
      const url = '/api/fichaje?year=' + currentYear +
        '&week=' + currentWeek +
        '&extra_hours_pct=' + encodeURIComponent(currentPct);
      downloadZip(url, 'fichajes_S' + currentWeek + '_' + currentYear + '.zip', btnFichaje, 'Generando fichajes…');
    }});

    btnPedidos.addEventListener('click', () => {{
      const url = '/api/pedidos?year=' + currentYear +
        '&week=' + currentWeek +
        '&extra_hours_pct=' + encodeURIComponent(currentPct) +
        '&media=' + encodeURIComponent(currentMedia) +
        '&total=' + encodeURIComponent(currentTotal) +
        '&oscilacion_pct=' + encodeURIComponent(currentOsc);
      downloadZip(url, 'pedidos_S' + currentWeek + '_' + currentYear + '.zip', btnPedidos, 'Generando pedidos…');
    }});

    syncNavUI();
    loadCuadrante();
  </script>
</body>
</html>
"""


class PreviewHandler(BaseHTTPRequestHandler):
    year: int = 2026
    week: int = 40
    extra_hours_pct: float = 0.0

    def log_message(self, fmt: str, *args) -> None:  # quieter
        print(f"[preview] {args[0]}")

    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(code, raw, "application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            qs = parse_qs(parsed.query)
            year = self.year
            week = self.week
            pct = self.extra_hours_pct
            try:
                if "year" in qs:
                    year = int(qs["year"][0])
                if "week" in qs:
                    week = int(qs["week"][0])
                if "extra_hours_pct" in qs:
                    pct = float(qs["extra_hours_pct"][0])
            except ValueError:
                pass
            html = interactive_page(year, week, pct)
            self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
            return

        if parsed.path == "/api/cuadrante":
            qs = parse_qs(parsed.query)
            try:
                year = int(qs.get("year", [self.year])[0])
                week = int(qs.get("week", [self.week])[0])
                pct = float(qs.get("extra_hours_pct", [self.extra_hours_pct])[0])
                data = build_cuadrante(year, week, pct)
                fragment = render_cuadrante_body(data)
                self._send_json(200, {"data": data, "html": fragment})
            except Exception as exc:  # noqa: BLE001
                self._send_json(400, {"error": str(exc)})
            return

        if parsed.path == "/api/pdf":
            qs = parse_qs(parsed.query)
            try:
                year = int(qs.get("year", [self.year])[0])
                week = int(qs.get("week", [self.week])[0])
                pct = float(qs.get("extra_hours_pct", [self.extra_hours_pct])[0])
                data = build_cuadrante(year, week, pct)
                pdf_path = export_pdf(data)
                raw = pdf_path.read_bytes()
                filename = pdf_path.name
                self.send_response(200)
                self.send_header("Content-Type", "application/pdf")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header(
                    "Content-Disposition",
                    f'attachment; filename="{filename}"',
                )
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(raw)
            except Exception as exc:  # noqa: BLE001
                self._send_json(400, {"error": str(exc)})
            return

        if parsed.path == "/api/fichaje":
            qs = parse_qs(parsed.query)
            try:
                year = int(qs.get("year", [self.year])[0])
                week = int(qs.get("week", [self.week])[0])
                pct = float(qs.get("extra_hours_pct", [self.extra_hours_pct])[0])
                raw, filename, _result = build_fichaje_zip_bytes(year, week, pct)
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header(
                    "Content-Disposition",
                    f'attachment; filename="{filename}"',
                )
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(raw)
            except Exception as exc:  # noqa: BLE001
                self._send_json(400, {"error": str(exc)})
            return

        if parsed.path == "/api/fichaje-compare":
            qs = parse_qs(parsed.query)
            try:
                year = int(qs.get("year", [self.year])[0])
                week = int(qs.get("week", [self.week])[0])
                pct = float(qs.get("extra_hours_pct", [self.extra_hours_pct])[0])
                result = export_fichaje_week(year, week, pct)
                html = result["compare_html"].read_text(encoding="utf-8")
                self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
            except Exception as exc:  # noqa: BLE001
                self._send_json(400, {"error": str(exc)})
            return

        if parsed.path == "/api/pedidos":
            qs = parse_qs(parsed.query)
            try:
                year = int(qs.get("year", [self.year])[0])
                week = int(qs.get("week", [self.week])[0])
                pct = float(qs.get("extra_hours_pct", [self.extra_hours_pct])[0])
                media = float(qs.get("media", [DEFAULT_MEDIA])[0])
                osc = float(qs.get("oscilacion_pct", [DEFAULT_OSCILACION_PCT])[0])
                total_raw = qs.get("total", [None])[0]
                total = int(total_raw) if total_raw not in (None, "") else None
                raw, filename, _result = build_pedidos_zip_bytes(
                    year,
                    week,
                    pct,
                    media=media if total is None else None,
                    total_pedidos=total,
                    oscilacion_pct=osc,
                )
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header(
                    "Content-Disposition",
                    f'attachment; filename="{filename}"',
                )
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(raw)
            except Exception as exc:  # noqa: BLE001
                self._send_json(400, {"error": str(exc)})
            return

        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/api/generate":
            self._send_json(404, {"error": "Not found"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
            year = int(payload.get("year", self.year))
            week = int(payload.get("week", self.week))
            pct = float(payload.get("extra_hours_pct", 0))
            data = build_cuadrante(year, week, pct)
            html_path, json_path = export_cuadrante(data)
            self._send_json(
                200,
                {
                    "ok": True,
                    "html": str(html_path),
                    "json": str(json_path),
                    "totals": data["totals"],
                    "extra_hours_pct": pct,
                },
            )
        except Exception as exc:  # noqa: BLE001
            self._send_json(400, {"error": str(exc)})


def main(argv: list[str] | None = None) -> int:
    # Render/Railway inyectan PORT; en cloud escuchamos en 0.0.0.0
    default_host = os.environ.get("HOST", "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1")
    default_port = int(os.environ.get("PORT", "8765"))
    on_cloud = bool(os.environ.get("PORT") or os.environ.get("RENDER") or os.environ.get("RAILWAY_ENVIRONMENT"))

    parser = argparse.ArgumentParser(description="Preview interactivo del cuadrante")
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--week", type=int, default=40)
    parser.add_argument("--extra-hours-pct", type=float, default=0.0)
    parser.add_argument("--host", default=default_host)
    parser.add_argument("--port", type=int, default=default_port)
    parser.add_argument("--no-open", action="store_true", default=on_cloud)
    parser.add_argument("--open", dest="no_open", action="store_false")
    args = parser.parse_args(argv)

    PreviewHandler.year = args.year
    PreviewHandler.week = args.week
    PreviewHandler.extra_hours_pct = args.extra_hours_pct

    server = ThreadingHTTPServer((args.host, args.port), PreviewHandler)
    url = f"http://{args.host}:{args.port}/?week={args.week}&year={args.year}"
    print(f"Preview interactivo: {url}")
    print("Slider horas · Media/pedidos · Fichajes · Pedidos · Ctrl+C para salir")
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nPreview cerrado.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
