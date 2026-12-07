import json
from PyQt6.QtWidgets import QMenu
from PyQt6.QtCore import Qt
from menubar.edit_menu import historico
from menubar.edit_menu import visualizacao

# 1. Funções Centrais Unificadas
def executar_acao_show(itens, view_widget):
    if not itens: return
    historico.registrar_undo(view_widget, 'show', itens.copy())
    for item in itens: item.setCheckState(0, Qt.CheckState.Checked)

def executar_acao_hide(itens, view_widget):
    if not itens: return
    historico.registrar_undo(view_widget, 'hide', itens.copy())
    for item in itens: item.setCheckState(0, Qt.CheckState.Unchecked)

def executar_acao_delete(itens, view_widget):
    itens_seguros = []
    for item in itens:
        tem_pai = False
        p = item.parent()
        while p:
            if p in itens: tem_pai = True; break
            p = p.parent()
        if not tem_pai: itens_seguros.append(item)
    if not itens_seguros: return

    arvore = getattr(view_widget, 'arvore_lateral', None)
    fonte_dados = getattr(view_widget, 'registros', getattr(view_widget, 'catalogo', []))
    backup_antigos = [reg.conteudo for reg in fonte_dados]
    dados_delecao = []
    for item in itens_seguros:
        pai = item.parent()
        idx_item = pai.indexOfChild(item) if pai else (arvore.indexOfTopLevelItem(item) if arvore else 0)
        idx_pai = arvore.indexOfTopLevelItem(pai) if (pai and arvore) else -1
        dados_delecao.append({'item': item, 'pai': pai, 'indice': idx_item, 'indice_pai': idx_pai, 'check_state': item.checkState(0)})

    deletar_elementos_em_lote(itens_seguros, view_widget)
    backup_novos = [reg.conteudo for reg in fonte_dados]
    historico.registrar_undo(view_widget, 'delete', {
        'itens': dados_delecao,
        'registros_antigos': backup_antigos,
        'registros_novos': backup_novos
    })

# 2. Menus Globais (Edit > Show / Hide / Delete)
def acao_global_show(window):
    itens, view_widget = obter_itens_e_view_atuais(window)
    executar_acao_show(itens, view_widget)

def acao_global_hide(window):
    itens, view_widget = obter_itens_e_view_atuais(window)
    executar_acao_hide(itens, view_widget)

def acao_global_delete(window):
    itens, view_widget = obter_itens_e_view_atuais(window)
    executar_acao_delete(itens, view_widget)

# 3. Menu de Contexto (Clique Direito)
def configurar_menu_contexto(arvore, view_widget):
    arvore.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    arvore.customContextMenuRequested.connect(lambda pos: exibir_menu_contexto(pos, arvore, view_widget))

def exibir_menu_contexto(posicao, arvore, view_widget):
    item_clicado = arvore.itemAt(posicao)
    if not item_clicado: return
    menu = QMenu(arvore)
    acao_show, acao_hide = menu.addAction("Show"), menu.addAction("Hide")
    menu.addSeparator()
    acao_delete = menu.addAction("Delete")
    if item_clicado.checkState(0) == Qt.CheckState.Checked: acao_show.setEnabled(False)
    else: acao_hide.setEnabled(False)
    acao = menu.exec(arvore.viewport().mapToGlobal(posicao))
    if acao == acao_show: executar_acao_show([item_clicado], view_widget)
    elif acao == acao_hide: executar_acao_hide([item_clicado], view_widget)
    elif acao == acao_delete: executar_acao_delete([item_clicado], view_widget)

# 4. Funções de Apoio e Deleção
def _eh_item_cavidade(item):
    atual = item
    while atual is not None:
        if atual.text(0) == "Cavities": return True
        atual = atual.parent()
    return False

def _atualizar_cache_cavidades(itens_cav, view_widget, arvore):
    for alvo in [arvore, view_widget]:
        cavs = getattr(alvo, 'cavidades_p2rank', None)
        if cavs and isinstance(cavs, list):
            ids_deletar = set()
            for it in itens_cav:
                txt = it.text(0)
                if txt == "Cavities": ids_deletar = None; break
                partes = txt.split()
                if len(partes) > 1 and partes[1].isdigit(): ids_deletar.add(int(partes[1]))
            if ids_deletar is None: alvo.cavidades_p2rank = []
            else: alvo.cavidades_p2rank = [c for c in cavs if c.get('id') not in ids_deletar]

def _processar_textos_pdb_em_lote(itens, view_widget, model_index):
    fonte_dados = getattr(view_widget, 'registros', getattr(view_widget, 'catalogo', []))
    linhas_originais = fonte_dados[model_index].conteudo.splitlines()
    deletar_todas_prot = False
    deletar_todas_aguas = False
    deletar_todos_lig = False
    cadeias_alvo = set()
    seriais_alvo = set()
    residuos_especificos = set()
    residuos_sem_cadeia = set()

    for item in itens:
        t = item.text(0).strip()
        if t in ["Proteins", "Receptors"]: deletar_todas_prot = True
        elif t == "Waters": deletar_todas_aguas = True
        elif t in ["Ligands", "Cofactors"]: deletar_todos_lig = True
        elif t.startswith("Chain "):
            c_nome = t.split(" ")[1].strip()
            if c_nome: cadeias_alvo.add(c_nome)
        elif t.startswith("Atom "):
            s_at = t.split("(")[1].replace(")", "").strip()
            if s_at: seriais_alvo.add(s_at)

        d = item.data(0, Qt.ItemDataRole.UserRole)
        if isinstance(d, dict):
            if 'serial' in d:
                seriais_alvo.add(str(d['serial']).strip())
            cad = str(d.get('chain', '')).strip()
            resi = d.get('resi')
            resn = str(d.get('resn', '')).strip().upper()
            if resi is not None:
                r_str = str(resi).strip()
                if cad:
                    residuos_especificos.add((cad, r_str))
                    if resn: residuos_especificos.add((cad, r_str, resn))
                else:
                    residuos_sem_cadeia.add(r_str)
        elif ":" in t:
            partes = t.split()
            seg = partes[1] if len(partes) > 1 else partes[0]
            if ":" in seg:
                c_id, r_str = seg.split(":", 1)
                if c_id.strip(): residuos_especificos.add((c_id.strip(), r_str.strip()))
                else: residuos_sem_cadeia.add(r_str.strip())

    linhas_limpas = []
    seriais_deletados = set(seriais_alvo)
    for linha in linhas_originais:
        deletar = False
        if linha.startswith(("ATOM", "HETATM")):
            serial = linha[6:11].strip()
            resn = linha[17:20].strip().upper()
            chain = linha[21].strip()
            resi = linha[22:26].strip()
            is_water = resn in ["HOH", "WAT"]

            if serial in seriais_alvo:
                deletar = True
            elif is_water and deletar_todas_aguas:
                deletar = True
            elif not is_water and linha.startswith("ATOM") and (deletar_todas_prot or (chain and chain in cadeias_alvo)):
                deletar = True
            elif not is_water and linha.startswith("HETATM") and deletar_todos_lig:
                deletar = True
            elif chain and ((chain, resi) in residuos_especificos or (chain, resi, resn) in residuos_especificos):
                deletar = True
            elif not chain and resi in residuos_sem_cadeia:
                deletar = True

            if deletar and serial:
                seriais_deletados.add(serial)
        elif linha.startswith("CONECT"):
            partes_c = [linha[i:i+5].strip() for i in range(6, len(linha), 5)]
            if any(p in seriais_deletados for p in partes_c if p):
                deletar = True

        if not deletar:
            linhas_limpas.append(linha)

    fonte_dados[model_index].conteudo = "\n".join(linhas_limpas) + "\n"

def deletar_elementos_em_lote(itens, view_widget):
    arvore = itens[0].treeWidget() if itens else getattr(view_widget, 'arvore_lateral', None)
    if arvore: arvore.blockSignals(True)

    try:
        itens_moleculares = [it for it in itens if not _eh_item_cavidade(it)]
        fonte_dados = getattr(view_widget, 'registros', getattr(view_widget, 'catalogo', []))

        if itens_moleculares:
            itens_por_modelo = {}
            for item in itens_moleculares:
                dado = item.data(0, Qt.ItemDataRole.UserRole)
                m = dado.get('model', 0) if isinstance(dado, dict) else (dado if isinstance(dado, int) else 0)
                itens_por_modelo.setdefault(m, []).append(item)

            for model_index, lista_itens in itens_por_modelo.items():
                try: formato = fonte_dados[model_index].formato
                except IndexError: formato = 'pdb'

                if formato in ['pdb', 'pdbqt', 'cif', 'mmcif']:
                    _processar_textos_pdb_em_lote(lista_itens, view_widget, model_index)
                else:
                    if 0 <= model_index < len(fonte_dados):
                        fonte_dados[model_index].conteudo = ""

            # Recriação atômica e limpa dos modelos no visualizador sem corromper átomos
            from viewer.view import _enriquecer_hidroxilas
            comandos_recarregar = ["if(typeof viewer !== 'undefined') {", "viewer.clear();"]
            for idx_m, reg in enumerate(fonte_dados):
                if reg.conteudo.strip():
                    conteudo_render = reg.conteudo
                    if reg.formato in ['pdb', 'pdbqt']:
                        linhas_l = [l for l in conteudo_render.splitlines() if not (reg.formato == 'pdb' and l.startswith("ATOM") and l[12:16].strip().startswith("H"))]
                        conteudo_render = _enriquecer_hidroxilas("\n".join(linhas_l))
                    txt_seg = json.dumps(conteudo_render)
                    fmt = "pdb" if reg.formato in ["pdb", "pdbqt"] else ("sdf" if reg.formato == "mol" else reg.formato)
                    m_id = getattr(reg, 'id', idx_m)
                    comandos_recarregar.append(f"var nm = viewer.addModel({txt_seg}, '{fmt}'); if(nm) nm.molpas_id = {m_id};")
            comandos_recarregar.append("}")
            if hasattr(view_widget, 'page'):
                view_widget.page().runJavaScript("\n".join(comandos_recarregar))

        itens_cav = [it for it in itens if _eh_item_cavidade(it)]
        if itens_cav:
            _atualizar_cache_cavidades(itens_cav, view_widget, arvore)

        for item in itens:
            item.setSelected(False)
            pai = item.parent()
            if pai:
                pai.removeChild(item)
                if pai.childCount() == 0:
                    t_arv = pai.treeWidget() or arvore
                    if t_arv:
                        idx = t_arv.indexOfTopLevelItem(pai)
                        if idx >= 0: t_arv.takeTopLevelItem(idx)
            elif arvore:
                idx = arvore.indexOfTopLevelItem(item)
                if idx >= 0: arvore.takeTopLevelItem(idx)

        view_widget._selecao_anterior = []
        view_widget.aminoacido_selecionado = None
    finally:
        if arvore:
            arvore.clearSelection()
            arvore.blockSignals(False)

    visualizacao._executar_atualizacao(view_widget)

# 5. Função Auxiliar
def obter_itens_e_view_atuais(window):
    if not hasattr(window, 'central_tabs') or window.central_tabs.count() == 0:
        return [], None
    view_widget = window.central_tabs.currentWidget()
    arvore = getattr(view_widget, 'arvore_lateral', None)
    if not arvore:
        return [], None
    return arvore.selectedItems(), view_widget