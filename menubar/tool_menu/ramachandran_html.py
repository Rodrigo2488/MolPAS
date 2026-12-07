import json
from typing import List
from menubar.tool_menu.ramachandran_calc import ResiduoRamachandran

# Gera o documento HTML5 com Canvas interativo para o grafico de Ramachandran
def gerar_html_ramachandran(residuos: List[ResiduoRamachandran], titulo_proteina: str = "") -> str:
    pontos = [{
        "chain": r.chain, "resn": r.resn, "resi": r.resi,
        "phi": r.phi, "psi": r.psi, "cat": r.categoria,
        "reg": r.regiao, "tipo": r.tipo_res
    } for r in residuos]
    pontos_json = json.dumps(pontos)

    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden !important; background-color: #ffffff; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; display: flex; flex-direction: column; }}
::-webkit-scrollbar {{ display: none !important; width: 0 !important; height: 0 !important; }}
#toolbar {{ display: flex; align-items: center; justify-content: space-between; padding: 8px 16px; background-color: #f8fafc; border-bottom: 1px solid #e2e8f0; font-size: 12px; color: #475569; }}
.btn-group {{ display: flex; gap: 6px; align-items: center; }}
.btn-tb {{ background: #ffffff; border: 1px solid #cbd5e1; border-radius: 4px; padding: 4px 8px; font-size: 11px; font-weight: 600; color: #334155; cursor: pointer; transition: all 0.15s; }}
.btn-tb:hover {{ background: #f1f5f9; border-color: #94a3b8; }}
.legend {{ display: flex; gap: 14px; align-items: center; font-size: 11px; }}
.leg-item {{ display: flex; align-items: center; gap: 5px; }}
.dot {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; }}
.dot-fav {{ background-color: #1e5aab; }}
.dot-allw {{ background-color: #0d7a53; }}
.dot-out {{ background-color: #d9383a; transform: rotate(45deg); border-radius: 1px; }}
#canvas-container {{ position: relative; flex: 1; min-height: 0; width: 100%; height: 100%; background: #ffffff; overflow: hidden; }}
canvas {{ position: absolute; left: 0; top: 0; width: 100%; height: 100%; display: block; }}
#tooltip {{ position: absolute; display: none; background: rgba(15, 23, 42, 0.92); color: #ffffff; padding: 6px 10px; border-radius: 5px; font-size: 11px; line-height: 1.4; pointer-events: none; z-index: 100; box-shadow: 0 4px 12px rgba(0,0,0,0.18); font-family: monospace; }}
</style></head>
<body>
<div id="toolbar">
    <div class="legend">
        <span class="leg-item"><span class="dot dot-fav"></span> Favoured (Core)</span>
        <span class="leg-item"><span class="dot dot-allw"></span> Allowed</span>
        <span class="leg-item"><span class="dot dot-out"></span> Outlier</span>
    </div>
    <div class="btn-group">
        <button class="btn-tb" onclick="resetZoom()">1:1 Reset</button>
        <button class="btn-tb" onclick="zoom(1.2)">+ Zoom</button>
        <button class="btn-tb" onclick="zoom(0.8)">- Zoom</button>
        <button class="btn-tb" id="btn-toggle-contornos" onclick="toggleContornos()">Contours: ON</button>
    </div>
</div>
<div id="canvas-container">
    <canvas id="plot"></canvas>
    <div id="tooltip"></div>
</div>
<script>
const dados = {pontos_json};
let filtroCadeia = "ALL", filtroTipo = "ALL", residuoSelecionado = null, exibirContornos = true;
const canvas = document.getElementById('plot'), ctx = canvas.getContext('2d'), container = document.getElementById('canvas-container'), tooltip = document.getElementById('tooltip');
let scale = 1.0, panX = 0, panY = 0, isDragging = false, startX, startY;

function resize() {{
    const dpr = window.devicePixelRatio || 1;
    canvas.width = container.clientWidth * dpr;
    canvas.height = container.clientHeight * dpr;
    ctx.scale(dpr, dpr);
    desenhar();
}}
window.addEventListener('resize', resize);

function getPlotGeom() {{
    const w = container.clientWidth, h = container.clientHeight;
    const padTop = 20, padBottom = 50, padLeft = 55, padRight = 25;
    const availW = Math.max(100, w - padLeft - padRight);
    const availH = Math.max(100, h - padTop - padBottom);
    const plotSize = Math.min(availW, availH);
    const plotX = padLeft + (availW - plotSize) / 2;
    const plotY = padTop + (availH - plotSize) / 2;
    return {{ w, h, plotX, plotY, plotSize }};
}}

function toCanvasX(deg, plotX, plotSize) {{ return plotX + ((deg + 180) / 360) * plotSize; }}
function toCanvasY(deg, plotY, plotSize) {{ return plotY + ((180 - deg) / 360) * plotSize; }}

function desenharRetGraus(phiMin, psiMin, phiMax, psiMax, plotX, plotY, plotSize) {{
    let x1 = toCanvasX(phiMin, plotX, plotSize), y1 = toCanvasY(psiMax, plotY, plotSize);
    let x2 = toCanvasX(phiMax, plotX, plotSize), y2 = toCanvasY(psiMin, plotY, plotSize);
    ctx.rect(x1, y1, x2 - x1, y2 - y1);
}}

function desenhar() {{
    const {{ w, h, plotX, plotY, plotSize }} = getPlotGeom();
    ctx.clearRect(0, 0, w, h);
    ctx.save();
    ctx.translate(w / 2 + panX, h / 2 + panY);
    ctx.scale(scale, scale);
    ctx.translate(-w / 2, -h / 2);

    ctx.fillStyle = "#ffffff";
    ctx.fillRect(plotX, plotY, plotSize, plotSize);

    if (exibirContornos) {{
        ctx.fillStyle = "rgba(241, 245, 249, 0.75)";
        ctx.beginPath();
        desenharRetGraus(-180, 50, -30, 180, plotX, plotY, plotSize);
        desenharRetGraus(-180, -180, -30, -150, plotX, plotY, plotSize);
        desenharRetGraus(-140, -90, -20, 10, plotX, plotY, plotSize);
        desenharRetGraus(20, -10, 115, 95, plotX, plotY, plotSize);
        ctx.fill();

        ctx.fillStyle = "rgba(219, 234, 254, 0.85)";
        ctx.beginPath();
        desenharRetGraus(-180, 75, -45, 180, plotX, plotY, plotSize);
        desenharRetGraus(-180, -180, -45, -165, plotX, plotY, plotSize);
        ctx.fill();

        ctx.fillStyle = "rgba(199, 210, 254, 0.85)";
        ctx.beginPath();
        desenharRetGraus(-100, -70, -35, -15, plotX, plotY, plotSize);
        ctx.fill();

        ctx.fillStyle = "rgba(226, 232, 240, 0.85)";
        ctx.beginPath();
        desenharRetGraus(35, 15, 90, 75, plotX, plotY, plotSize);
        ctx.fill();
    }}

    ctx.strokeStyle = "#e2e8f0";
    ctx.lineWidth = 1;
    for (let deg of [-120, -60, 60, 120]) {{
        let x = toCanvasX(deg, plotX, plotSize), y = toCanvasY(deg, plotY, plotSize);
        ctx.beginPath(); ctx.moveTo(x, plotY); ctx.lineTo(x, plotY + plotSize); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(plotX, y); ctx.lineTo(plotX + plotSize, y); ctx.stroke();
    }}

    ctx.strokeStyle = "#94a3b8";
    ctx.lineWidth = 1.2;
    let x0 = toCanvasX(0, plotX, plotSize), y0 = toCanvasY(0, plotY, plotSize);
    ctx.beginPath(); ctx.moveTo(x0, plotY); ctx.lineTo(x0, plotY + plotSize); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(plotX, y0); ctx.lineTo(plotX + plotSize, y0); ctx.stroke();

    ctx.strokeStyle = "#cbd5e1";
    ctx.lineWidth = 1.5;
    ctx.strokeRect(plotX, plotY, plotSize, plotSize);

    ctx.fillStyle = "#64748b";
    ctx.font = "10px monospace";
    for (let deg = -180; deg <= 180; deg += 60) {{
        let x = toCanvasX(deg, plotX, plotSize);
        ctx.textAlign = "center"; ctx.fillText(deg + "°", x, plotY + plotSize + 15);
        let y = toCanvasY(deg, plotY, plotSize);
        ctx.textAlign = "right"; ctx.fillText(deg + "°", plotX - 8, y + 3);
    }}

    ctx.font = "bold 12px sans-serif";
    ctx.fillStyle = "#334155";
    ctx.textAlign = "center";
    ctx.fillText("Phi (φ) Degrees", plotX + plotSize / 2, plotY + plotSize + 34);
    ctx.save();
    ctx.translate(plotX - 35, plotY + plotSize / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText("Psi (ψ) Degrees", 0, 0);
    ctx.restore();

    for (let p of dados) {{
        if (filtroCadeia !== "ALL" && p.chain !== filtroCadeia) continue;
        if (filtroTipo !== "ALL" && p.tipo !== filtroTipo) continue;
        let px = toCanvasX(p.phi, plotX, plotSize), py = toCanvasY(p.psi, plotY, plotSize);
        let ehSel = residuoSelecionado && (residuoSelecionado.chain === p.chain && residuoSelecionado.resi === p.resi);

        if (p.cat === 'Outlier') {{
            ctx.fillStyle = "#d9383a"; ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 1;
            ctx.beginPath(); let s = ehSel ? 7 : 4.5;
            ctx.rect(px - s, py - s, s * 2, s * 2);
            ctx.fill(); ctx.stroke();
        }} else if (p.cat === 'Allowed') {{
            ctx.fillStyle = "#0d7a53";
            ctx.beginPath(); ctx.arc(px, py, ehSel ? 5.5 : 3.5, 0, Math.PI * 2); ctx.fill();
        }} else {{
            ctx.fillStyle = "rgba(30, 90, 171, 0.82)";
            ctx.beginPath(); ctx.arc(px, py, ehSel ? 5.5 : 3, 0, Math.PI * 2); ctx.fill();
        }}
        if (ehSel) {{
            ctx.fillStyle = "rgba(37, 99, 235, 0.22)";
            ctx.beginPath(); ctx.arc(px, py, 13, 0, Math.PI * 2); ctx.fill();
            ctx.strokeStyle = "#1e5aab"; ctx.lineWidth = 2.5;
            ctx.beginPath(); ctx.arc(px, py, 8, 0, Math.PI * 2); ctx.stroke();
        }}
    }}
    ctx.restore();
}}

function zoom(factor) {{ scale *= factor; desenhar(); }}
function resetZoom() {{ scale = 1.0; panX = 0; panY = 0; desenhar(); }}
function toggleContornos() {{
    exibirContornos = !exibirContornos;
    document.getElementById('btn-toggle-contornos').innerText = "Contours: " + (exibirContornos ? "ON" : "OFF");
    desenhar();
}}
function aplicarFiltro(chain, tipo) {{ filtroCadeia = chain; filtroTipo = tipo; desenhar(); }}
function selecionarResiduo(chain, resi) {{ residuoSelecionado = (chain && resi !== null) ? {{chain: chain, resi: resi}} : null; desenhar(); }}

canvas.addEventListener('mousemove', (e) => {{
    const rect = canvas.getBoundingClientRect(), mx = e.clientX - rect.left, my = e.clientY - rect.top;
    const {{ w, h, plotX, plotY, plotSize }} = getPlotGeom();
    let enc = null, minDist = 10;
    for (let p of dados) {{
        if (filtroCadeia !== "ALL" && p.chain !== filtroCadeia) continue;
        if (filtroTipo !== "ALL" && p.tipo !== filtroTipo) continue;
        let px = toCanvasX(p.phi, plotX, plotSize), py = toCanvasY(p.psi, plotY, plotSize);
        let sx = (px - w/2) * scale + w/2 + panX, sy = (py - h/2) * scale + h/2 + panY;
        let d = Math.hypot(mx - sx, my - sy);
        if (d < minDist) {{ minDist = d; enc = p; }}
    }}
    if (enc) {{
        tooltip.style.display = "block";
        tooltip.style.left = Math.min(w - 180, mx + 15) + "px";
        tooltip.style.top = Math.max(10, my - 35) + "px";
        tooltip.innerHTML = `<strong>${{enc.resn}} ${{enc.resi}} (${{enc.chain}})</strong><br/>φ: ${{enc.phi}}° | ψ: ${{enc.psi}}°<br/>${{enc.reg}} [${{enc.cat}}]`;
    }} else {{
        tooltip.style.display = "none";
    }}
}});

canvas.addEventListener('click', (e) => {{
    const rect = canvas.getBoundingClientRect(), mx = e.clientX - rect.left, my = e.clientY - rect.top;
    const {{ w, h, plotX, plotY, plotSize }} = getPlotGeom();
    for (let p of dados) {{
        if (filtroCadeia !== "ALL" && p.chain !== filtroCadeia) continue;
        if (filtroTipo !== "ALL" && p.tipo !== filtroTipo) continue;
        let px = toCanvasX(p.phi, plotX, plotSize), py = toCanvasY(p.psi, plotY, plotSize);
        let sx = (px - w/2) * scale + w/2 + panX, sy = (py - h/2) * scale + h/2 + panY;
        if (Math.hypot(mx - sx, my - sy) < 10) {{
            selecionarResiduo(p.chain, p.resi);
            document.title = "MOLPAS_RAMA_SEL:" + p.chain + ":" + p.resi;
            break;
        }}
    }}
}});

canvas.addEventListener('mousedown', (e) => {{
    if (e.button === 0) {{ isDragging = true; startX = e.clientX - panX; startY = e.clientY - panY; }}
}});
window.addEventListener('mouseup', () => {{ isDragging = false; }});
window.addEventListener('mousemove', (e) => {{
    if (isDragging) {{ panX = e.clientX - startX; panY = e.clientY - startY; desenhar(); }}
}});
canvas.addEventListener('wheel', (e) => {{ e.preventDefault(); zoom(e.deltaY < 0 ? 1.1 : 0.9); }});

function exportarPNG() {{ return canvas.toDataURL("image/png"); }}
setTimeout(resize, 50);
</script>
</body></html>"""
    return html
