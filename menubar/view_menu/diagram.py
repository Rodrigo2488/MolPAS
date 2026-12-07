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

def gerar_diagrama_2d(window):
    """Constrói o grafo 2D de interações em rede (vis-network) com histórico completo de nós e câmera."""
    aba = obter_aba_atual(window)
    if not aba: return

    texto_pdb, nome_proteina = extrair_texto_pdb_da_aba(aba)
    if not texto_pdb:
        QMessageBox.warning(window, "Warning", "No valid molecular structure (PDB/SDF) found for 2D diagram.")
        return

    caminho_pdb_fisico = os.path.join(tempfile.gettempdir(), f"temp_diag_{nome_proteina}.pdb")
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

        nodes = [{"id": "LIG", "label": f"Ligand\n({lig_resname})", "shape": "box", "color": "#E3F2FD", "font": {"bold": True, "size": 15}}]
        edges = []
        residuos_vistos = set()
        interacoes_2d_vistas = set()

        for int_obj in interacoes_unicas:
            res_id = f"{int_obj['resn']} {int_obj['resi']}"
            if res_id not in residuos_vistos:
                cor_no = "#FFF3E0" if int_obj['tipo'] == "Metal Coord" else "#E8F5E9"
                nodes.append({
                    "id": res_id, "label": res_id, "shape": "ellipse", "color": cor_no,
                    "font": {"size": 13, "face": "Arial"}
                })
                residuos_vistos.add(res_id)

            par_tipo = (res_id, int_obj['tipo'], round(int_obj['dist'], 1))
            if par_tipo not in interacoes_2d_vistas:
                interacoes_2d_vistas.add(par_tipo)
                edges.append({
                    "from": "LIG", "to": res_id,
                    "label": f"{int_obj['tipo']}\n{int_obj['dist']:.2f} Å",
                    "dashes": True,
                    "width": 2.2 if "Unfavorable" in int_obj['tipo'] or "Conventional" in int_obj['tipo'] else 1.8,
                    "color": {"color": int_obj['cor_2d'], "highlight": int_obj['cor_2d']},
                    "font": {"size": 10, "align": "middle", "background": "rgba(255, 255, 255, 0.90)", "strokeWidth": 0}
                })

        dados_nodes = json.dumps(nodes)
        dados_edges = json.dumps(edges)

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

    html_2d = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <style type="text/css">
            html, body {{
                width: 100%; height: 100%; margin: 0; padding: 0;
                background-color: #ffffff; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
                overflow: hidden;
            }}
            #mynetwork {{ width: 100%; height: 100%; border: none; visibility: hidden; }}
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
            .linha-cor {{ width: 22px; height: 0px; border-top: 2.5px dashed; margin-right: 8px; flex-shrink: 0; }}
        </style>
    </head>
    <body>
        <div id="tela-carregamento">
            <div class="spinner"></div>
            <div id="texto-status">Calculating 2D interaction network...</div>
        </div>

        <div id="legenda-interacoes">
            <h4>Molecular Interactions</h4>
            <div class="item-legenda"><span class="linha-cor" style="border-color:#00C853;"></span>Conventional H-Bond</div>
            <div class="item-legenda"><span class="linha-cor" style="border-color:#00E5FF;"></span>Carbon H-Bond </div>
            <div class="item-legenda"><span class="linha-cor" style="border-color:#FF96CB;"></span>Alkyl</div>
            <div class="item-legenda"><span class="linha-cor" style="border-color:#EC407A;"></span>Pi-Alkyl</div>
            <div class="item-legenda"><span class="linha-cor" style="border-color:#BA68C8;"></span>Pi-Sigma</div>
            <div class="item-legenda"><span class="linha-cor" style="border-color:#8E24AA;"></span>Pi-Pi Stacked</div>
            <div class="item-legenda"><span class="linha-cor" style="border-color:#6A1B9A;"></span>Pi-Pi T-Shaped</div>
            <div class="item-legenda"><span class="linha-cor" style="border-color:#FF9800;"></span>Pi-Sulfur</div>
            <div class="item-legenda"><span class="linha-cor" style="border-color:#606060;"></span>Metal Coord</div>
            <div class="item-legenda"><span class="linha-cor" style="border-color:#304FFE;"></span>Salt Bridge</div>
            <div class="item-legenda"><span class="linha-cor" style="border-color:#00BCD4;"></span>Pi-Cation</div>
            <div class="item-legenda"><span class="linha-cor" style="border-color:#FF0000;"></span>Unfavorable Bump</div>
        </div>

        <div id="mynetwork"></div>
        <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
        <script type="text/javascript">
            window.pilhaUndo = [];
            window.pilhaRedo = [];
            window.ultimoEstado = null;

            window.addEventListener('contextmenu', function(e) {{
                e.preventDefault();
                e.stopImmediatePropagation();
                document.title = "MOLPAS_CTX:" + e.clientX + ":" + e.clientY + ":" + Date.now();
            }}, true);

            function capturarEstadoCompleto() {{
                if (!window.network) return null;
                let v = window.network.getViewPosition();
                let s = window.network.getScale();
                let posNos = window.network.getPositions();
                return {{
                    view: {{ x: v.x, y: v.y, scale: s }},
                    nodes: JSON.parse(JSON.stringify(posNos))
                }};
            }}

            function aplicarEstado(est) {{
                if (!est) return;
                if (est.nodes && window.nodesDataSet) {{
                    let updates = [];
                    for (let id in est.nodes) {{
                        updates.push({{ id: id, x: est.nodes[id].x, y: est.nodes[id].y }});
                    }}
                    window.nodesDataSet.update(updates);
                }}
                if (est.view && window.network) {{
                    window.network.moveTo({{
                        position: {{ x: est.view.x, y: est.view.y }},
                        scale: est.view.scale,
                        animation: false
                    }});
                }}
            }}

            window.salvarEstadoPosicao = function() {{
                let atual = capturarEstadoCompleto();
                if (!atual) return;
                if (!window.ultimoEstado) {{
                    window.ultimoEstado = atual;
                    return;
                }}
                let mudou = false;
                if (Math.abs(atual.view.x - window.ultimoEstado.view.x) > 1 ||
                    Math.abs(atual.view.y - window.ultimoEstado.view.y) > 1 ||
                    Math.abs(atual.view.scale - window.ultimoEstado.view.scale) > 0.01) {{
                    mudou = true;
                }}
                if (!mudou && atual.nodes && window.ultimoEstado.nodes) {{
                    for (let id in atual.nodes) {{
                        let p1 = atual.nodes[id], p0 = window.ultimoEstado.nodes[id];
                        if (p0 && (Math.abs(p1.x - p0.x) > 1 || Math.abs(p1.y - p0.y) > 1)) {{
                            mudou = true;
                            break;
                        }}
                    }}
                }}
                if (!mudou) return;
                window.pilhaUndo.push(window.ultimoEstado);
                window.pilhaRedo = [];
                if (window.pilhaUndo.length > 30) window.pilhaUndo.shift();
                window.ultimoEstado = atual;
            }};

            window.desfazerPosicao = function() {{
                if (window.pilhaUndo.length === 0) return;
                let ant = window.pilhaUndo.pop();
                let atual = capturarEstadoCompleto();
                if (atual) window.pilhaRedo.push(atual);
                window.ultimoEstado = ant;
                aplicarEstado(ant);
            }};

            window.refazerPosicao = function() {{
                if (window.pilhaRedo.length === 0) return;
                let prox = window.pilhaRedo.pop();
                let atual = capturarEstadoCompleto();
                if (atual) window.pilhaUndo.push(atual);
                window.ultimoEstado = prox;
                aplicarEstado(prox);
            }};

            window.onload = function() {{
                setTimeout(function() {{
                    window.nodesDataSet = new vis.DataSet({dados_nodes});
                    window.edgesDataSet = new vis.DataSet({dados_edges});
                    var container = document.getElementById('mynetwork');
                    var data = {{ nodes: window.nodesDataSet, edges: window.edgesDataSet }};
                    var options = {{
                        nodes: {{ borderWidth: 2, shadow: true, font: {{ color: '#111827', face: 'Arial', size: 13 }} }},
                        edges: {{ width: 2, smooth: {{ type: 'continuous' }} }},
                        physics: {{ barnesHut: {{ gravitationalConstant: -3200, centralGravity: 0.12, springLength: 160 }} }},
                        interaction: {{ dragNodes: true, zoomView: true, dragView: true }}
                    }};
                    window.network = new vis.Network(container, data, options);

                    function fixarEstabilizacao() {{
                        document.getElementById('tela-carregamento').style.display = 'none';
                        document.getElementById('mynetwork').style.visibility = 'visible';
                        window.network.setOptions({{ physics: false }});
                        if (!window.ultimoEstado) {{
                            window.ultimoEstado = capturarEstadoCompleto();
                        }}
                    }}

                    window.network.once("stabilizationIterationsDone", fixarEstabilizacao);
                    setTimeout(fixarEstabilizacao, 1000);

                    window.network.on("dragEnd", function() {{ window.salvarEstadoPosicao(); }});
                    let timerZoom;
                    window.network.on("zoom", function() {{
                        clearTimeout(timerZoom);
                        timerZoom = setTimeout(window.salvarEstadoPosicao, 200);
                    }});
                }}, 50);
            }};
        </script>
    </body>
    </html>
    """

    view_2d = InteractionsWebView(window, tipo_tela="Diagram")
    view_2d.setHtml(html_2d)
    view_2d.tipo_aba = "Diagram"
    view_2d.caminho_arquivo = getattr(aba, 'caminho_arquivo', "Diagram.png")

    indice = window.central_tabs.addTab(view_2d, f"Diagram: {nome_proteina}")
    window.central_tabs.setCurrentIndex(indice)
