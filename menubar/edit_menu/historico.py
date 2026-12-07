import json
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from menubar.edit_menu import visualizacao

def obter_janela(view_widget=None, window=None):
    if window and hasattr(window, 'central_tabs'):
        return window
    if view_widget:
        w = getattr(view_widget, 'window', None)
        if callable(w):
            win = w()
            if hasattr(win, 'central_tabs'):
                return win
    for w in QApplication.topLevelWidgets():
        if hasattr(w, 'central_tabs'):
            return w
    return None

def atualizar_acoes_menu(window):
    if not window:
        return
    pode_undo = bool(getattr(window, 'pilha_undo', None))
    pode_redo = bool(getattr(window, 'pilha_redo', None))
    if hasattr(window, 'acao_undo'):
        window.acao_undo.setEnabled(pode_undo)
    if hasattr(window, 'acao_redo'):
        window.acao_redo.setEnabled(pode_redo)

def registrar_undo(view_widget, tipo, dados):
    win = obter_janela(view_widget)
    if not win:
        return
    if not hasattr(win, 'pilha_undo'):
        win.pilha_undo, win.pilha_redo = [], []
    win.pilha_undo.append({'tipo': tipo, 'view_widget': view_widget, 'dados': dados})
    if len(win.pilha_undo) > 50:
        desc = win.pilha_undo.pop(0)
        if desc.get('tipo') == 'close_tab':
            w = desc.get('dados', {}).get('widget')
            if w:
                w.deleteLater()
    win.pilha_redo.clear()
    atualizar_acoes_menu(win)

def registrar_fechamento_aba(window, widget, titulo, icone, indice):
    if not hasattr(window, 'pilha_undo'):
        window.pilha_undo, window.pilha_redo = [], []
    dados = {'widget': widget, 'titulo': titulo, 'icone': icone, 'indice': indice}
    window.pilha_undo.append({'tipo': 'close_tab', 'view_widget': widget, 'dados': dados})
    if len(window.pilha_undo) > 50:
        desc = window.pilha_undo.pop(0)
        if desc.get('tipo') == 'close_tab':
            w = desc.get('dados', {}).get('widget')
            if w:
                w.deleteLater()
    window.pilha_redo.clear()
    atualizar_acoes_menu(window)

def executar_undo(window):
    win = obter_janela(window=window)
    if not win or not getattr(win, 'pilha_undo', None):
        return
    comando = win.pilha_undo.pop()
    win.pilha_redo.append(comando)
    _aplicar_reversao(win, comando, direcao='undo')
    atualizar_acoes_menu(win)

def executar_redo(window):
    win = obter_janela(window=window)
    if not win or not getattr(win, 'pilha_redo', None):
        return
    comando = win.pilha_redo.pop()
    win.pilha_undo.append(comando)
    _aplicar_reversao(win, comando, direcao='redo')
    atualizar_acoes_menu(win)

def _aplicar_reversao(window, comando, direcao='undo'):
    tipo = comando.get('tipo')
    dados = comando.get('dados')
    view_widget = comando.get('view_widget')

    if tipo == 'close_tab':
        if direcao == 'undo':
            window.restaurar_aba_fechada(dados['widget'], dados['titulo'], dados.get('icone'), dados['indice'])
        else:
            window.fechar_aba_especifica(dados['widget'])
        return

    if view_widget and hasattr(window, 'central_tabs'):
        idx = window.central_tabs.indexOf(view_widget)
        if idx >= 0 and window.central_tabs.currentIndex() != idx:
            window.central_tabs.setCurrentIndex(idx)

    arvore = getattr(view_widget, 'arvore_lateral', None)

    # 1. Superfícies
    if tipo == 'surface':
        from menubar.view_menu import surfaces
        alvo_sup = dados['anterior'] if direcao == 'undo' else dados['novo']
        if alvo_sup is None:
            surfaces.limpar_superficies(window, registrar=False)
        elif alvo_sup == 'molecular':
            surfaces.gerar_superficie_molecular(window, registrar=False)
        elif alvo_sup == 'hydrophobic':
            surfaces.gerar_superficie_hidrofobica(window, registrar=False)
        elif alvo_sup == 'electrostatic':
            surfaces.gerar_superficie_eletrostatica(window, registrar=False)

    # 2. Cores
    elif tipo == 'color':
        from menubar.view_menu import color
        alvo = dados['alvo']
        cor = dados['anterior'] if direcao == 'undo' else dados['novo']
        if alvo == 'protein':
            color.aplicar_cor_proteina(window, cor, registrar=False)
        elif alvo == 'ligand':
            color.aplicar_cor_ligante(window, cor, registrar=False)
        elif alvo == 'background':
            color.aplicar_cor_fundo(window, cor, registrar=False)

    # 3. Estrutura
    elif tipo == 'structure':
        from menubar.view_menu import structure
        alvo = dados['alvo']
        estilo = dados['anterior'] if direcao == 'undo' else dados['novo']
        if alvo == 'protein':
            structure.mudar_estilo_proteina(window, estilo, registrar=False)
        elif alvo == 'ligand':
            structure.mudar_estilo_ligante(window, estilo, registrar=False)

    # 4. Seleção
    elif tipo == 'selection':
        if arvore and view_widget:
            view_widget._bloquear_registro_selecao = True
            itens = dados['itens_antigos'] if direcao == 'undo' else dados['itens_novos']
            aa = dados['aa_antigo'] if direcao == 'undo' else dados['aa_novo']
            arvore.blockSignals(True)
            arvore.clearSelection()
            for it in itens:
                it.setSelected(True)
            view_widget.aminoacido_selecionado = aa
            arvore.blockSignals(False)
            view_widget._selecao_anterior = list(arvore.selectedItems())
            view_widget._bloquear_registro_selecao = False
            visualizacao.atualizar_visual(view_widget)

    # 5. Visibilidade de caixinhas
    elif tipo == 'visibility':
        if arvore:
            estados = dados['estados_antigos'] if direcao == 'undo' else dados['estados_novos']
            arvore.blockSignals(True)
            pares = estados if isinstance(estados, list) else estados.items()
            for it, est in pares:
                it.setCheckState(0, est)
            arvore.blockSignals(False)
            visualizacao.atualizar_visual(view_widget)

    # 6. Show / Hide legados
    elif tipo == 'show':
        est = Qt.CheckState.Unchecked if direcao == 'undo' else Qt.CheckState.Checked
        if arvore:
            arvore.blockSignals(True)
            for it in dados:
                it.setCheckState(0, est)
            arvore.blockSignals(False)
            visualizacao.atualizar_visual(view_widget)

    elif tipo == 'hide':
        est = Qt.CheckState.Checked if direcao == 'undo' else Qt.CheckState.Unchecked
        if arvore:
            arvore.blockSignals(True)
            for it in dados:
                it.setCheckState(0, est)
            arvore.blockSignals(False)
            visualizacao.atualizar_visual(view_widget)

    # 7. Deleção
    elif tipo == 'delete':
        fonte_dados = getattr(view_widget, 'registros', getattr(view_widget, 'catalogo', []))
        if direcao == 'undo':
            for i, conteudo_antigo in enumerate(dados['registros_antigos']):
                fonte_dados[i].conteudo = conteudo_antigo
            if arvore:
                arvore.blockSignals(True)
                for info in dados['itens']:
                    pai = info['pai']
                    if pai:
                        if pai.treeWidget() is None:
                            arvore.insertTopLevelItem(info['indice_pai'], pai)
                        pai.insertChild(info['indice'], info['item'])
                    else:
                        arvore.insertTopLevelItem(info['indice'], info['item'])
                    info['item'].setCheckState(0, info['check_state'])
                arvore.blockSignals(False)
        else:
            for i, conteudo_novo in enumerate(dados['registros_novos']):
                fonte_dados[i].conteudo = conteudo_novo
            if arvore:
                arvore.blockSignals(True)
                for info in dados['itens']:
                    item = info['item']
                    pai = item.parent()
                    if pai:
                        pai.removeChild(item)
                    else:
                        idx = arvore.indexOfTopLevelItem(item)
                        if idx >= 0:
                            arvore.takeTopLevelItem(idx)
                arvore.blockSignals(False)

        _reconstruir_cena_completa(view_widget)
        visualizacao.atualizar_visual(view_widget)

def _reconstruir_cena_completa(view_widget):
    from viewer.view import _enriquecer_hidroxilas
    comandos = ["if(typeof viewer !== 'undefined') {", "viewer.clear();"]
    fonte_dados = getattr(view_widget, 'registros', getattr(view_widget, 'catalogo', []))
    for idx_m, reg in enumerate(fonte_dados):
        if reg.conteudo.strip():
            conteudo_render = reg.conteudo
            if reg.formato in ['pdb', 'pdbqt']:
                linhas_l = [l for l in conteudo_render.splitlines() if not (reg.formato == 'pdb' and l.startswith("ATOM") and l[12:16].strip().startswith("H"))]
                conteudo_render = _enriquecer_hidroxilas("\n".join(linhas_l))
            texto_seguro = json.dumps(conteudo_render)
            formato = "pdb" if reg.formato in ["pdb", "pdbqt"] else ("sdf" if reg.formato == "mol" else reg.formato)
            m_id = getattr(reg, 'id', idx_m)
            comandos.append(f"var m = viewer.addModel({texto_seguro}, '{formato}'); if(m) m.molpas_id = {m_id};")
    comandos.append("}")
    view_widget.page().runJavaScript("\n".join(comandos))
