import json
from PyQt6.QtCore import Qt, QTimer

METAIS_IONS = {"ZN", "MG", "CA", "FE", "FE2", "MN", "CU", "CU1", "NA", "K", "NI", "CO", "CD", "HG", "PT", "AU", "AG", "PB", "AL", "CL", "BR", "F", "IOD"}
OH_RES = {"OH", "OHE", "HO"}

# Retorna o dicionario de estilo JS para a proteina baseado nas escolhas ativas da aba
def _obter_estilo_proteina(view_widget, esta_selecionado=False):
    if esta_selecionado:
        return "{cartoon: {color: '#002fff'}}"

    estilo = getattr(view_widget, 'estilo_ativo_proteina', 'cartoon')
    cor = getattr(view_widget, 'cor_ativa_proteina', 'original')
    eh_orig = (cor == 'original')

    if estilo == 'cartoon':
        c = 'spectrum' if eh_orig else cor
        return f"{{cartoon: {{color: '{c}'}}}}"
    elif estilo == 'stick':
        return "{stick: {}}" if eh_orig else f"{{stick: {{color: '{cor}'}}}}"
    elif estilo == 'sphere':
        return "{sphere: {}}" if eh_orig else f"{{sphere: {{color: '{cor}'}}}}"
    elif estilo == 'ball_and_stick':
        if eh_orig:
            return "{stick: {radius: 0.15}, sphere: {radius: 0.4}}"
        return f"{{stick: {{radius: 0.15, color: '{cor}'}}, sphere: {{radius: 0.4, color: '{cor}'}}}}"
    elif estilo == 'line':
        return "{line: {}}" if eh_orig else f"{{line: {{color: '{cor}'}}}}"
    return "{cartoon: {color: 'spectrum'}}"

# Retorna o dicionario de estilo JS para ligantes baseado nas escolhas ativas da aba
def _obter_estilo_ligante(view_widget, resn="", esta_selecionado=False):
    if esta_selecionado:
        if resn in METAIS_IONS:
            return "{sphere: {color: '#002fff', radius: 0.7}}"
        elif resn in OH_RES:
            return "{stick: {color: '#002fff', radius: 0.28}, sphere: {color: '#002fff', radius: 0.38}}"
        return "{stick: {color: '#002fff', radius: 0.28}}"

    if resn in METAIS_IONS:
        return "{sphere: {colorscheme: 'Jmol', radius: 0.65}}"
    if resn in OH_RES:
        return "{stick: {colorscheme: 'Jmol', radius: 0.22}, sphere: {colorscheme: 'Jmol', radius: 0.35}}"

    estilo = getattr(view_widget, 'estilo_ativo_ligante', 'stick')
    cor = getattr(view_widget, 'cor_ativa_ligante', 'original')
    eh_orig = (cor == 'original')

    if estilo == 'stick':
        if eh_orig:
            return "{stick: {colorscheme: 'Jmol', radius: 0.22}}"
        return f"{{stick: {{color: '{cor}', radius: 0.22}}}}"
    elif estilo == 'sphere':
        if eh_orig:
            return "{sphere: {colorscheme: 'Jmol'}}"
        return f"{{sphere: {{color: '{cor}'}}}}"
    elif estilo == 'ball_and_stick':
        if eh_orig:
            return "{stick: {radius: 0.15, colorscheme: 'Jmol'}, sphere: {radius: 0.35, colorscheme: 'Jmol'}}"
        return f"{{stick: {{radius: 0.15, color: '{cor}'}}, sphere: {{radius: 0.35, color: '{cor}'}}}}"
    return "{stick: {colorscheme: 'Jmol', radius: 0.22}}"

# Monta comandos JS do Build Complex preservando metais, hidroxilas e cofatores
def js_estilo_complexo(view_widget):
    est_prot = _obter_estilo_proteina(view_widget)
    est_lig = _obter_estilo_ligante(view_widget)
    metais_js = json.dumps(sorted(METAIS_IONS))
    oh_js = json.dumps(sorted(OH_RES))
    cmds = ["(() => { try { if (typeof viewer !== 'undefined' && viewer) { viewer.setStyle({}, {});"]
    if getattr(view_widget, "proteina_atual", None):
        cmds.append(f"viewer.setStyle({{model: 0, hetflag: false}}, {est_prot});")
        cmds.append("viewer.setStyle({model: 0, hetflag: true}, {stick: {colorscheme: 'Jmol', radius: 0.22}});")
        cmds.append(f"viewer.setStyle({{model: 0, resn: {metais_js}}}, {{sphere: {{colorscheme: 'Jmol', radius: 0.65}}}});")
        cmds.append(f"viewer.setStyle({{model: 0, resn: {oh_js}}}, {{stick: {{colorscheme: 'Jmol', radius: 0.22}}, sphere: {{colorscheme: 'Jmol', radius: 0.35}}}});")
        cmds.append("viewer.setStyle({model: 0, resn: ['HOH', 'WAT']}, {sphere: {color: 'deepskyblue', radius: 0.2}});")
        if len(getattr(view_widget, "registros", [])) > 1:
            cmds.append(f"viewer.setStyle({{model: 1}}, {est_lig});")
    elif len(getattr(view_widget, "registros", [])) > 0:
        cmds.append(f"viewer.setStyle({{model: 0}}, {est_lig});")
    cmds.append("viewer.render(); } return true; } catch(e) { return false; } })()")
    return "\n".join(cmds)

def alternar_visibilidade(item, view_widget):
    atualizar_visual(view_widget)

def atualizar_visual(view_widget):
    if not hasattr(view_widget, '_timer_atualizar_visual'):
        timer = QTimer(view_widget)
        timer.setSingleShot(True)
        timer.setInterval(15)
        timer.timeout.connect(lambda: _executar_atualizacao(view_widget))
        view_widget._timer_atualizar_visual = timer
    view_widget._timer_atualizar_visual.start()

def _executar_atualizacao(view_widget):
    if hasattr(view_widget, 'aplicar_estilos_visuais'):
        view_widget.aplicar_estilos_visuais()
        return

    arvore = getattr(view_widget, 'arvore_lateral', None)
    if not arvore:
        return

    comandos_js = ["viewer.removeAllSurfaces();", "viewer.setStyle({}, {});"]
    aa_global = getattr(view_widget, 'aminoacido_selecionado', None)
    itens_selecionados = arvore.selectedItems()

    for i in range(arvore.topLevelItemCount()):
        top_item = arvore.topLevelItem(i)
        titulo = top_item.text(0)

        if top_item.checkState(0) == Qt.CheckState.Unchecked:
            continue

        # 1. Proteínas / Receptores
        if titulo in ["Proteins", "Receptors"]:
            for c in range(top_item.childCount()):
                chain_no = top_item.child(c)
                if chain_no.checkState(0) != Qt.CheckState.Unchecked:
                    dado = chain_no.data(0, Qt.ItemDataRole.UserRole)
                    if isinstance(dado, dict):
                        m = dado.get('model', 0)
                        cad = dado.get('chain')
                        seletor = f"{{model: findMolpasId({m}), hetflag: false, chain: '{cad}'}}" if cad else f"{{model: findMolpasId({m}), hetflag: false}}"
                    else:
                        seletor = "{hetflag: false}"

                    esta_sel = (chain_no in itens_selecionados or top_item in itens_selecionados)
                    estilo_js = _obter_estilo_proteina(view_widget, esta_selecionado=esta_sel)
                    comandos_js.append(f"viewer.addStyle({seletor}, {estilo_js});")

        # 2. Ligantes / Cofatores
        elif titulo in ["Ligands", "Cofactors"]:
            for c in range(top_item.childCount()):
                lig_no = top_item.child(c)
                if lig_no.checkState(0) != Qt.CheckState.Unchecked:
                    dado = lig_no.data(0, Qt.ItemDataRole.UserRole)
                    resn = ""
                    if isinstance(dado, dict):
                        m = dado.get('model', 0)
                        resn = str(dado.get('resn', '')).upper()
                        partes_sel = [f"model: findMolpasId({m})"]
                        if dado.get('hetflag', False): partes_sel.append("hetflag: true")
                        if dado.get('chain'): partes_sel.append(f"chain: '{dado['chain']}'")
                        if dado.get('resn'): partes_sel.append(f"resn: '{dado['resn']}'")
                        if 'resi' in dado: partes_sel.append(f"resi: {dado['resi']}")
                        seletor = "{" + ", ".join(partes_sel) + "}"
                    elif isinstance(dado, int):
                        seletor = f"{{model: findMolpasId({dado})}}"
                    else:
                        seletor = "{hetflag: true}"

                    esta_sel = (lig_no in itens_selecionados or top_item in itens_selecionados)
                    estilo_js = _obter_estilo_ligante(view_widget, resn=resn, esta_selecionado=esta_sel)
                    comandos_js.append(f"viewer.addStyle({seletor}, {estilo_js});")

        # 3. Águas
        elif titulo == "Waters":
            dado_wat = top_item.data(0, Qt.ItemDataRole.UserRole)
            m = dado_wat.get('model', 0) if isinstance(dado_wat, dict) else 0
            seletor = f"{{model: findMolpasId({m}), resn: ['HOH', 'WAT']}}"
            if top_item in itens_selecionados:
                comandos_js.append(f"viewer.addStyle({seletor}, {{sphere: {{radius: 0.25, color: '#002fff'}}}});")
            else:
                comandos_js.append(f"viewer.addStyle({seletor}, {{sphere: {{radius: 0.2, color: 'deepskyblue'}}}});")

        # 4. Cavidades (Pockets)
        elif titulo == "Cavities":
            cores_cav = ['cyan', 'magenta', 'yellow', 'lime', 'hotpink']
            for c in range(top_item.childCount()):
                cav_no = top_item.child(c)
                esta_sel = (cav_no in itens_selecionados or (top_item in itens_selecionados and cav_no.checkState(0) != Qt.CheckState.Unchecked))
                if cav_no.checkState(0) != Qt.CheckState.Unchecked or esta_sel:
                    dado = cav_no.data(0, Qt.ItemDataRole.UserRole)
                    if dado:
                        sel_json = json.dumps(dado)
                        if esta_sel:
                            comandos_js.append(f"var _ats = viewer.selectedAtoms({sel_json}); if (_ats && _ats.length > 0) {{ viewer.addSurface($3Dmol.SurfaceType.VDW, {{opacity: 0.85, color: '#002fff'}}, {sel_json}); viewer.addStyle({sel_json}, {{cartoon: {{color: '#002fff'}}, stick: {{color: '#002fff', radius: 0.28}}}}); }}")
                        else:
                            cor_c = cores_cav[c % len(cores_cav)]
                            comandos_js.append(f"var _ats = viewer.selectedAtoms({sel_json}); if (_ats && _ats.length > 0) {{ viewer.addSurface($3Dmol.SurfaceType.VDW, {{opacity: 0.65, color: '{cor_c}'}}, {sel_json}); }}")

    # 5. Destaque dos itens filhos selecionados na árvore (resíduos e átomos)
    for sel_item in itens_selecionados:
        if sel_item.checkState(0) == Qt.CheckState.Unchecked:
            continue
        pai = sel_item.parent()
        if pai is None or pai.text(0) in ["Proteins", "Receptors", "Ligands", "Cofactors", "Waters", "Cavities"]:
            continue

        dado_sel = sel_item.data(0, Qt.ItemDataRole.UserRole)
        if not dado_sel:
            continue

        # A) Se for átomo individual (tem serial ou index)
        if isinstance(dado_sel, dict) and ('serial' in dado_sel or 'index' in dado_sel):
            m = dado_sel.get('model', 0)
            at_resn = str(dado_sel.get('resn', '')).upper()
            raio_at = 0.75 if at_resn in METAIS_IONS else 0.35
            if 'serial' in dado_sel:
                seletor_atomo = f"{{model: findMolpasId({m}), serial: {dado_sel['serial']}}}"
            else:
                seletor_atomo = f"{{model: findMolpasId({m}), index: {dado_sel['index']}}}"
            comandos_js.append(f"viewer.addStyle({seletor_atomo}, {{sphere: {{radius: {raio_at}, color: '#002fff'}}}});")

        # B) Se for resíduo de aminoácido da proteína
        elif isinstance(dado_sel, dict) and not dado_sel.get('hetflag', True) and 'resi' in dado_sel:
            m = dado_sel.get('model', 0)
            cad = dado_sel.get('chain')
            resi = dado_sel.get('resi')
            if cad:
                sel_res = f"{{model: findMolpasId({m}), hetflag: false, chain: '{cad}', resi: {resi}}}"
            else:
                sel_res = f"{{model: findMolpasId({m}), hetflag: false, resi: {resi}}}"
            comandos_js.append(f"viewer.addStyle({sel_res}, {{stick: {{color: '#002fff', radius: 0.28}}, cartoon: {{color: '#002fff'}}}});")

    if aa_global:
        comandos_js.append(f"viewer.addStyle({{resn: '{aa_global}', hetflag: false}}, {{cartoon: {{color: '#002fff'}}}});")

    if comandos_js:
        bloco_comando = (
            "(() => {\n"
            "try {\n"
            "    if (typeof viewer !== 'undefined' && viewer) {\n"
            "        function findMolpasId(alvo_id) {\n"
            "            if (!viewer || !viewer.models) return alvo_id;\n"
            "            let modelo_encontrado = viewer.models.find(m => m && m.molpas_id === alvo_id);\n"
            "            return modelo_encontrado ? modelo_encontrado.getID() : alvo_id;\n"
            "        }\n"
            + "\n".join(comandos_js) + 
            "\n        viewer.render();\n"
            "    }\n"
            "    return true;\n"
            "} catch(e) { return false; }\n"
            "})()"
        )
        def _cb_vis(res): pass
        view_widget.page().runJavaScript(bloco_comando, _cb_vis)
