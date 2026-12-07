import json
import os
import tempfile
from PyQt6.QtWidgets import QMessageBox, QApplication
from PyQt6.QtCore import Qt

from menubar.view_menu.interactions_engine import (
    obter_aba_atual,
    extrair_texto_pdb_da_aba,
    calcular_interacoes
)
from menubar.view_menu.menu_int import InteractionsWebView

def mostrar_interacoes_3d(window):
    """Constrói a cena 3D de interações com 3Dmol.js e histórico visual de câmera."""
    aba = obter_aba_atual(window)
    if not aba:
        return

    texto_pdb, nome_proteina = extrair_texto_pdb_da_aba(aba)
    if not texto_pdb:
        QMessageBox.critical(window, "Error", "No valid molecular structure (PDB/SDF) found in workspace.")
        return

    temp_dir = tempfile.gettempdir()
    caminho_pdb_fisico = os.path.join(temp_dir, f"temp_3d_{nome_proteina}.pdb")

    try:
        with open(caminho_pdb_fisico, 'w', encoding='utf-8') as f:
            f.write(texto_pdb)
    except Exception as e:
        QMessageBox.critical(window, "Error", f"Failed to generate temporary PDB:\n{str(e)}")
        return

    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    QApplication.processEvents()

    try:
        lig_resname, interacoes_unicas = calcular_interacoes(caminho_pdb_fisico)
        if len(interacoes_unicas) == 0:
            QApplication.restoreOverrideCursor()
            QMessageBox.information(window, "Information", "No specific molecular interactions detected.")
            return

        dados_js = json.dumps(interacoes_unicas)
        pdb_data_json = json.dumps(texto_pdb)

    except ValueError as ve:
        QApplication.restoreOverrideCursor()
        QMessageBox.warning(window, "Warning", str(ve))
        return
    except Exception as e:
        QApplication.restoreOverrideCursor()
        QMessageBox.critical(window, "Fatal Error", f"An error occurred:\n{str(e)}")
        return
    finally:
        QApplication.restoreOverrideCursor()
        if os.path.exists(caminho_pdb_fisico):
            try: os.remove(caminho_pdb_fisico)
            except: pass

    html_3d = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            html, body {{
                margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden;
                background-color: #ffffff; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
                -webkit-user-select: none; user-select: none;
            }}
            #viewer {{
                position: absolute; top: 0; left: 0; width: 100%; height: 100%;
                background-color: #ffffff; visibility: hidden;
            }}
            canvas {{ display: block; outline: none; }}
            #tela-carregamento {{
                position: absolute; top: 0; left: 0; right: 0; bottom: 0;
                display: flex; flex-direction: column; align-items: center; justify-content: center;
                background-color: #ffffff; z-index: 9999;
            }}
            .spinner {{
                width: 44px; height: 44px; border: 4px solid #f3f3f3;
                border-top: 4px solid #3781f8; border-radius: 50%;
                animation: spin 0.8s linear infinite; margin-bottom: 12px;
            }}
            @keyframes spin {{ 0% {{ transform: rotate(0deg); }} 100% {{ transform: rotate(360deg); }} }}
            #texto-status {{ color: #333333; font-size: 13px; font-weight: 500; }}

            #legenda-interacoes {{
                position: absolute; bottom: 16px; left: 16px; z-index: 500;
                background: rgba(255, 255, 255, 0.94); border: 1px solid #d0d7de;
                border-radius: 8px; box-shadow: 0 4px 14px rgba(0,0,0,0.12);
                padding: 10px 14px; font-size: 11px; max-height: 48%; overflow-y: auto;
                min-width: 175px;
            }}
            #legenda-interacoes h4 {{
                margin: 0 0 8px 0; font-size: 12px; font-weight: 700; color: #1f2328;
                border-bottom: 1px solid #eaeef2; padding-bottom: 4px;
            }}
            .item-legenda {{ display: flex; align-items: center; margin-bottom: 5px; color: #333333; }}
            .badge-cor {{ width: 13px; height: 13px; border-radius: 3px; margin-right: 8px; flex-shrink: 0; }}
        </style>
    </head>
    <body>
        <div id="tela-carregamento">
            <div class="spinner"></div>
            <div id="texto-status">Constructing 3D geometry...</div>
        </div>

        <div id="legenda-interacoes">
            <h4>Molecular Interactions</h4>
            <div class="item-legenda"><span class="badge-cor" style="background:#00C853;"></span>Conventional H-Bond</div>
            <div class="item-legenda"><span class="badge-cor" style="background:#00E5FF;"></span>Carbon H-Bond </div>
            <div class="item-legenda"><span class="badge-cor" style="background:#FF96CB;"></span>Alkyl</div>
            <div class="item-legenda"><span class="badge-cor" style="background:#EC407A;"></span>Pi-Alkyl</div>
            <div class="item-legenda"><span class="badge-cor" style="background:#BA68C8;"></span>Pi-Sigma</div>
            <div class="item-legenda"><span class="badge-cor" style="background:#8E24AA;"></span>Pi-Pi Stacked</div>
            <div class="item-legenda"><span class="badge-cor" style="background:#6A1B9A;"></span>Pi-Pi T-Shaped</div>
            <div class="item-legenda"><span class="badge-cor" style="background:#FF9800;"></span>Pi-Sulfur</div>
            <div class="item-legenda"><span class="badge-cor" style="background:#606060;"></span>Metal Coord</div>
            <div class="item-legenda"><span class="badge-cor" style="background:#304FFE;"></span>Salt Bridge</div>
            <div class="item-legenda"><span class="badge-cor" style="background:#00BCD4;"></span>Pi-Cation</div>
            <div class="item-legenda"><span class="badge-cor" style="background:#FF0000;"></span>Unfavorable Bump</div>
        </div>

        <div id="viewer"></div>
        <script src="https://3Dmol.org/build/3Dmol-min.js"></script>
        <script>
            window.pilhaUndo = [];
            window.pilhaRedo = [];
            window.ultimoView = null;
            window.viewInicial = null;

            window.addEventListener('contextmenu', function(e) {{
                e.preventDefault();
                e.stopImmediatePropagation();
                document.title = "MOLPAS_CTX:" + e.clientX + ":" + e.clientY + ":" + Date.now();
            }}, true);

            window.addEventListener('mousedown', function(e) {{
                if (e.button === 2) {{
                    e.stopImmediatePropagation();
                }}
            }}, true);

            window.salvarEstadoPosicao = function() {{
                if (!window.viewer) return;
                let v = window.viewer.getView();
                if (!v) return;
                if (window.ultimoView) {{
                    let mudou = false;
                    for (let i = 0; i < v.length; i++) {{
                        if (Math.abs(v[i] - window.ultimoView[i]) > 1e-4) {{ mudou = true; break; }}
                    }}
                    if (!mudou) return;
                    window.pilhaUndo.push(window.ultimoView.slice());
                    window.pilhaRedo = [];
                    if (window.pilhaUndo.length > 30) window.pilhaUndo.shift();
                }}
                window.ultimoView = v.slice();
            }};

            window.desfazerPosicao = function() {{
                if (!window.viewer || window.pilhaUndo.length === 0) return;
                let posAnterior = window.pilhaUndo.pop();
                let posAtual = window.viewer.getView();
                window.pilhaRedo.push(posAtual.slice());
                window.ultimoView = posAnterior.slice();
                window.viewer.setView(posAnterior);
                window.viewer.render();
            }};

            window.refazerPosicao = function() {{
                if (!window.viewer || window.pilhaRedo.length === 0) return;
                let posProxima = window.pilhaRedo.pop();
                let posAtual = window.viewer.getView();
                window.pilhaUndo.push(posAtual.slice());
                window.ultimoView = posProxima.slice();
                window.viewer.setView(posProxima);
                window.viewer.render();
            }};

            window.resetarView = function() {{
                if (!window.viewer) return;
                window.salvarEstadoPosicao();
                if (window.viewInicial) {{
                    window.viewer.setView(window.viewInicial);
                    window.viewer.render();
                }} else {{
                    window.viewer.zoomTo({{within: {{distance: 6.5, sel: {{resn: "{lig_resname}"}}}}}});
                    window.viewer.render();
                }}
                window.ultimoView = window.viewer.getView().slice();
            }};

            window.onload = function() {{
                setTimeout(function() {{
                    window.viewer = $3Dmol.createViewer("viewer", {{
                        backgroundColor: "white",
                        antialias: true,
                        preserveDrawingBuffer: true
                    }});

                    let pdbData = {pdb_data_json};
                    window.viewer.addModel(pdbData, "pdb");

                    let interacoes = {dados_js};
                    let lig_nome = "{lig_resname}";

                    window.viewer.removeAllShapes();
                    window.viewer.removeAllLabels();
                    window.viewer.setStyle({{}}, {{hidden: true}});

                    // Ligante com esquema clássico CPK
                    let ligand_sel = {{resn: lig_nome}};
                    window.viewer.setStyle(ligand_sel, {{stick: {{radius: 0.25}}}});

                    let metais_sel = {{resn: ['ZN', 'MG', 'CA', 'MN', 'FE', 'CU', 'CO', 'NI', 'CD', 'MO']}};
                    window.viewer.addStyle(metais_sel, {{sphere: {{radius: 0.75, color: '#9C27B0'}}}});

                    let m = window.viewer.getModel();
                    interacoes.forEach(int => {{
                        let prot_sel = {{resi: int.resi}};
                        if (int.chain && int.chain.length === 1) {{ prot_sel.chain = int.chain; }}

                        let p1 = {{x: int.p1[0], y: int.p1[1], z: int.p1[2]}};
                        let p2 = {{x: int.p2[0], y: int.p2[1], z: int.p2[2]}};

                        window.viewer.addCylinder({{
                            start: p1, end: p2,
                            radius: 0.045, color: int.cor, fromCap: 1, toCap: 1
                        }});
                        window.viewer.addStyle(prot_sel, {{stick: {{radius: 0.12}}}});

                        let sel_atoms = m.selectedAtoms(prot_sel);
                        sel_atoms.forEach(a => {{
                            if(!a.interacoes_info) a.interacoes_info = [];
                            a.interacoes_info.push(int.tipo + " (" + int.dist.toFixed(2) + " Å)");
                        }});
                    }});

                    window.viewer.setClickable({{}}, true, function(atom, v_ref, event, container) {{
                        window.viewer.removeAllLabels();
                        if (atom.interacoes_info && atom.interacoes_info.length > 0) {{
                            let tipos = [...new Set(atom.interacoes_info)];
                            let txt = atom.resn + " " + atom.resi + "\\n" + tipos.join("\\n");
                            window.viewer.addLabel(txt, {{
                                position: {{x: atom.x, y: atom.y, z: atom.z}},
                                fontColor: 'white', backgroundColor: '#222222',
                                backgroundOpacity: 0.88, fontsize: 12,
                                borderThickness: 1.5, borderColor: '#00C853'
                            }});
                        }}
                        window.viewer.render();
                    }});

                    window.viewer.zoomTo({{within: {{distance: 6.5, sel: ligand_sel}}}});
                    window.viewer.render();

                    window.viewInicial = window.viewer.getView().slice();
                    window.ultimoView = window.viewer.getView().slice();

                    let vElem = document.getElementById('viewer');
                    vElem.addEventListener('mouseup', function() {{ window.salvarEstadoPosicao(); }});
                    vElem.addEventListener('wheel', function() {{ setTimeout(window.salvarEstadoPosicao, 200); }});

                    document.getElementById('tela-carregamento').style.display = 'none';
                    document.getElementById('viewer').style.visibility = 'visible';
                }}, 50);
            }};
        </script>
    </body>
    </html>
    """

    view_interacoes = InteractionsWebView(window, tipo_tela="3D")
    view_interacoes.setHtml(html_3d)
    view_interacoes.tipo_aba = "3D"
    view_interacoes.caminho_arquivo = getattr(aba, 'caminho_arquivo', "Interactions.png")

    indice = window.central_tabs.addTab(view_interacoes, f"Interactions: {nome_proteina}")
    window.central_tabs.setCurrentIndex(indice)
