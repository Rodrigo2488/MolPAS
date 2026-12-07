import os, math, tempfile
import numpy as np
from PyQt6.QtWidgets import QMessageBox, QApplication
from PyQt6.QtCore import Qt

from menubar.view_menu.interactions_parser import obter_aba_atual, extrair_texto_pdb_da_aba
from menubar.view_menu.interactions_engine import calcular_interacoes
from menubar.view_menu.menu_int import InteractionsWebView

def gerar_mapa_2d(window):
    """Gera o mapa 2D vetorial de interações ligante-receptor com histórico de posição."""
    aba = obter_aba_atual(window)
    if not aba: return

    texto_pdb, nome_proteina = extrair_texto_pdb_da_aba(aba)
    if not texto_pdb:
        QMessageBox.warning(window, "Warning", "No valid molecular structure found in workspace.")
        return

    caminho_pdb = os.path.join(tempfile.gettempdir(), f"temp_map2d_{nome_proteina}.pdb")
    try:
        with open(caminho_pdb, 'w', encoding='utf-8') as f: f.write(texto_pdb)
    except Exception as e:
        QMessageBox.critical(window, "Error", f"Failed to generate temporary PDB:\n{str(e)}")
        return

    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    QApplication.processEvents()
    try:
        lig_resname, interacoes_unicas = calcular_interacoes(caminho_pdb)
        if len(interacoes_unicas) == 0:
            QApplication.restoreOverrideCursor()
            QMessageBox.information(window, "Information", "No specific molecular interactions detected.")
            return
        svg_conteudo = _construir_svg_interacoes_2d(aba, texto_pdb, lig_resname, interacoes_unicas)
    except ValueError as ve:
        QApplication.restoreOverrideCursor()
        QMessageBox.warning(window, "Warning", str(ve))
        return
    except Exception as e:
        QApplication.restoreOverrideCursor()
        QMessageBox.critical(window, "Fatal Error", f"Failed to generate 2D Map:\n{str(e)}")
        return
    finally:
        QApplication.restoreOverrideCursor()
        if os.path.exists(caminho_pdb):
            try: os.remove(caminho_pdb)
            except: pass

    itens_legenda = [
        ("#00C853", "Conventional H-Bond"), ("#00E5FF", "Carbon H-Bond"),
        ("#FF96CB", "Alkyl"), ("#EC407A", "Pi-Alkyl"), ("#BA68C8", "Pi-Sigma"),
        ("#8E24AA", "Pi-Pi Stacked"), ("#6A1B9A", "Pi-Pi T-Shaped"), ("#FF9800", "Pi-Sulfur"),
        ("#606060", "Metal Coord"), ("#304FFE", "Salt Bridge"),
        ("#00BCD4", "Pi-Cation"), ("#FF0000", "Unfavorable Bump")
    ]
    html_legenda_itens = "".join([f'<div class="item-legenda"><span class="badge-cor" style="background:{c};"></span>{n}</div>' for c, n in itens_legenda])

    html_mapa = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
        html, body {{ margin:0; padding:0; width:100%; height:100%; overflow:hidden; background-color:#ffffff; font-family:-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif; }}
        #viewport {{ width:100%; height:100%; display:flex; align-items:center; justify-content:center; cursor:grab; overflow:hidden; }}
        #viewport:active {{ cursor:grabbing; }}
        #svg-container {{ transform-origin:center center; transition:transform 0.05s ease-out; }}
        #legenda-interacoes {{ position:absolute; bottom:16px; left:16px; z-index:500; background:rgba(255,255,255,0.94); border:1px solid #d0d7de; border-radius:8px; box-shadow:0 4px 14px rgba(0,0,0,0.12); padding:10px 14px; font-size:11px; max-height:48%; overflow-y:auto; min-width:175px; }}
        #legenda-interacoes h4 {{ margin:0 0 8px 0; font-size:12px; font-weight:700; color:#1f2328; border-bottom:1px solid #eaeef2; padding-bottom:4px; }}
        .item-legenda {{ display:flex; align-items:center; margin-bottom:5px; color:#333333; }}
        .badge-cor {{ width:13px; height:13px; border-radius:3px; margin-right:8px; flex-shrink:0; }}
    </style></head><body>
        <div id="legenda-interacoes"><h4>Molecular Interactions</h4>{html_legenda_itens}</div>
        <div id="viewport"><div id="svg-container">{svg_conteudo}</div></div>
        <script>
            let escala = 1.0, posX = 0, posY = 0, arrastando = false, inicioX = 0, inicioY = 0;
            const container = document.getElementById('svg-container'), viewport = document.getElementById('viewport');
            window.pilhaUndo = []; window.pilhaRedo = []; window.ultimoEstado = [0, 0, 1.0];

            window.addEventListener('contextmenu', function(e) {{
                e.preventDefault();
                e.stopImmediatePropagation();
                document.title = "MOLPAS_CTX:" + e.clientX + ":" + e.clientY + ":" + Date.now();
            }}, true);

            function atualizarTransform() {{ container.style.transform = `translate(${{posX}}px, ${{posY}}px) scale(${{escala}})`; }}
            window.salvarEstadoPosicao = function() {{
                let mudou = (Math.abs(posX - window.ultimoEstado[0]) > 0.5 || Math.abs(posY - window.ultimoEstado[1]) > 0.5 || Math.abs(escala - window.ultimoEstado[2]) > 0.005);
                if (!mudou) return;
                window.pilhaUndo.push([...window.ultimoEstado]); window.pilhaRedo = [];
                if (window.pilhaUndo.length > 30) window.pilhaUndo.shift();
                window.ultimoEstado = [posX, posY, escala];
            }};
            window.desfazerPosicao = function() {{
                if (window.pilhaUndo.length === 0) return;
                let ant = window.pilhaUndo.pop(); window.pilhaRedo.push([...window.ultimoEstado]);
                posX = ant[0]; posY = ant[1]; escala = ant[2]; window.ultimoEstado = [posX, posY, escala];
                atualizarTransform();
            }};
            window.refazerPosicao = function() {{
                if (window.pilhaRedo.length === 0) return;
                let prox = window.pilhaRedo.pop(); window.pilhaUndo.push([...window.ultimoEstado]);
                posX = prox[0]; posY = prox[1]; escala = prox[2]; window.ultimoEstado = [posX, posY, escala];
                atualizarTransform();
            }};
            function resetZoom() {{ window.salvarEstadoPosicao(); escala = 1.0; posX = 0; posY = 0; atualizarTransform(); window.salvarEstadoPosicao(); }}

            let timerZoom;
            viewport.addEventListener('wheel', (e) => {{
                e.preventDefault();
                escala = Math.max(0.3, Math.min(4.0, escala * (e.deltaY < 0 ? 1.15 : 0.85)));
                atualizarTransform();
                clearTimeout(timerZoom); timerZoom = setTimeout(window.salvarEstadoPosicao, 200);
            }});
            viewport.addEventListener('mousedown', (e) => {{
                if (e.button === 2 || e.target.closest('#legenda-interacoes')) return;
                arrastando = true; inicioX = e.clientX - posX; inicioY = e.clientY - posY;
            }});
            window.addEventListener('mousemove', (e) => {{
                if (!arrastando) return;
                posX = e.clientX - inicioX; posY = e.clientY - inicioY; atualizarTransform();
            }});
            window.addEventListener('mouseup', () => {{ if (arrastando) {{ arrastando = false; window.salvarEstadoPosicao(); }} }});
        </script>
    </body></html>"""

    view_mapa = InteractionsWebView(window, tipo_tela="2DMap")
    view_mapa.setHtml(html_mapa)
    view_mapa.caminho_arquivo = getattr(aba, 'caminho_arquivo', "InteractionMap2D.png")
    indice = window.central_tabs.addTab(view_mapa, f"2D Map: {nome_proteina}")
    window.central_tabs.setCurrentIndex(indice)

def _construir_svg_interacoes_2d(aba, texto_pdb, lig_resname, interacoes):
    """Constrói o desenho SVG vetorial com ordens de ligação e aromaticidade calculadas."""
    from rdkit import Chem
    from rdkit.Chem import AllChem, Draw, rdDetermineBonds

    mol = None
    registros = getattr(aba, 'registros', getattr(getattr(aba, 'arvore_lateral', None), 'registros', []))
    for reg in registros:
        fmt = getattr(reg, 'formato', '').lower()
        if fmt in ['sdf', 'mol']:
            mol = Chem.MolFromMolBlock(reg.conteudo, removeHs=False)
            if mol: break
        elif fmt == 'mol2':
            mol = Chem.MolFromMol2Block(reg.conteudo, removeHs=False)
            if mol: break

    if mol is None:
        linhas_lig = [l for l in texto_pdb.splitlines() if (l.startswith("HETATM") or l.startswith("ATOM")) and l[17:20].strip() == lig_resname]
        if not linhas_lig: linhas_lig = [l for l in texto_pdb.splitlines() if l.startswith("HETATM")]
        mol = Chem.MolFromPDBBlock("\n".join(linhas_lig), removeHs=False)
        if mol is None: mol = Chem.MolFromPDBBlock("\n".join(linhas_lig), sanitize=False, removeHs=False)
        if mol is not None:
            try: rdDetermineBonds.DetermineBonds(mol, charge=0)
            except Exception: pass

    if mol is None:
        return "<svg width='600' height='600'><text x='50' y='50'>Could not parse 2D ligand structure.</text></svg>"

    mol_2d = Chem.RemoveHs(mol)
    try: Chem.Kekulize(mol_2d, clearAromaticFlags=True)
    except Exception: pass
    AllChem.Compute2DCoords(mol_2d)

    largura, altura = 850, 750
    larg_mol, alt_mol = 460, 380
    drawer = Draw.rdMolDraw2D.MolDraw2DSVG(larg_mol, alt_mol)
    opts = drawer.drawOptions()
    opts.clearBackground = False; opts.bondLineWidth = 2.4; opts.prepareMolsBeforeDrawing = True
    Draw.rdMolDraw2D.PrepareAndDrawMolecule(drawer, mol_2d)
    drawer.FinishDrawing()
    svg_ligante = drawer.GetDrawingText()

    offset_x, offset_y = (largura - larg_mol) / 2, (altura - alt_mol) / 2
    coords_2d = [drawer.GetDrawCoords(i) for i in range(mol_2d.GetNumAtoms())]
    cm_x, cm_y = np.mean([pt.x for pt in coords_2d]) + offset_x, np.mean([pt.y for pt in coords_2d]) + offset_y

    residuos_map = {}
    for inter in interacoes:
        chain = inter.get('chain', 'A') or 'A'
        res_key = f"{inter['resn']} {chain}:{inter['resi']}"
        if res_key not in residuos_map:
            residuos_map[res_key] = {
                "resn": inter['resn'], "resi": inter['resi'], "chain": chain,
                "interacoes": [], "p1": inter['p1'], "cor": inter.get('cor_2d', '#00C853')
            }
        residuos_map[res_key]["interacoes"].append(inter)

    c3d = mol.GetConformer().GetPositions() if mol.GetNumConformers() > 0 else np.zeros((mol_2d.GetNumAtoms(), 3))
    posicoes_res = {}
    for res_key, info in residuos_map.items():
        p1_3d = np.array(info['p1'])
        idx_at = int(np.argmin(np.linalg.norm(c3d - p1_3d, axis=1))) if len(c3d) > 0 else 0
        idx_at = min(idx_at, len(coords_2d) - 1)
        at_x, at_y = coords_2d[idx_at].x + offset_x, coords_2d[idx_at].y + offset_y
        vx, vy = at_x - cm_x, at_y - cm_y
        norma = math.sqrt(vx * vx + vy * vy) or 1.0
        posicoes_res[res_key] = {"rx": at_x + (vx/norma)*78.0, "ry": at_y + (vy/norma)*78.0, "at_x": at_x, "at_y": at_y, "cor": info["cor"]}

    chaves = list(posicoes_res.keys())
    for _ in range(25):
        ajustou = False
        for i in range(len(chaves)):
            for j in range(i + 1, len(chaves)):
                p1, p2 = posicoes_res[chaves[i]], posicoes_res[chaves[j]]
                dx, dy = p2["rx"] - p1["rx"], p2["ry"] - p1["ry"]
                dist = math.sqrt(dx * dx + dy * dy)
                if dist < 54.0:
                    ajustou = True; sobrep = (54.0 - dist) / 2.0
                    nx, ny = (dx / dist if dist > 1e-3 else 1.0), (dy / dist if dist > 1e-3 else 0.0)
                    p1["rx"] -= nx * sobrep; p1["ry"] -= ny * sobrep
                    p2["rx"] += nx * sobrep; p2["ry"] += ny * sobrep
        if not ajustou: break

    svg_linhas, svg_residuos = [], []
    for res_key, info in residuos_map.items():
        pos = posicoes_res[res_key]
        rx, ry, cor_base = pos["rx"], pos["ry"], pos["cor"]
        svg_linhas.append(f'<line x1="{pos["at_x"]:.1f}" y1="{pos["at_y"]:.1f}" x2="{rx:.1f}" y2="{ry:.1f}" stroke="{cor_base}" stroke-width="2.2" stroke-dasharray="4,4" opacity="0.9" />')
        svg_residuos.append(
            f'<g transform="translate({rx:.1f},{ry:.1f})">'
            f'<circle r="27" fill="{cor_base}" fill-opacity="0.14" />'
            f'<circle r="21" fill="{cor_base}" fill-opacity="0.78" stroke="#ffffff" stroke-width="1.8" />'
            f'<text text-anchor="middle" dy="-3" font-size="11" font-weight="700" fill="#000000" font-family="Arial, sans-serif">{info["resn"]}</text>'
            f'<text text-anchor="middle" dy="11" font-size="9.5" font-weight="700" fill="#000000" font-family="Arial, sans-serif">{info["chain"]}:{info["resi"]}</text>'
            f'</g>'
        )

    return f"""<svg width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}" xmlns="http://www.w3.org/2000/svg">
        <g id="conexoes-interacao">{ "".join(svg_linhas) }</g>
        <g id="ligante-central" transform="translate({offset_x:.1f},{offset_y:.1f})">{svg_ligante}</g>
        <g id="residuos-receptor">{ "".join(svg_residuos) }</g>
    </svg>"""
