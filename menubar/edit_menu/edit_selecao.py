from PyQt6.QtWidgets import QAbstractItemView
from PyQt6.QtGui import QAction
from menubar.edit_menu import visualizacao

def _registrar_historico_selecao(view_widget, itens_antigos, aa_antigo):
    from menubar.edit_menu import historico
    arvore = getattr(view_widget, 'arvore_lateral', None)
    itens_novos = list(arvore.selectedItems()) if arvore else []
    aa_novo = getattr(view_widget, 'aminoacido_selecionado', None)
    view_widget._selecao_anterior = itens_novos
    historico.registrar_undo(view_widget, 'selection', {
        'itens_antigos': itens_antigos,
        'itens_novos': itens_novos,
        'aa_antigo': aa_antigo,
        'aa_novo': aa_novo
    })

def atualizar_menu_chains(menu, window):
    menu.clear()
    acao_all = QAction("All Chains", window)
    acao_all.triggered.connect(lambda: selecionar_all_chains(window))
    menu.addAction(acao_all)
    menu.addSeparator()

    if not hasattr(window, 'central_tabs') or window.central_tabs.count() == 0:
        acao_vazia = QAction("(Nenhuma estrutura aberta)", window)
        acao_vazia.setEnabled(False)
        menu.addAction(acao_vazia)
        return

    view_widget = window.central_tabs.currentWidget()
    arvore = getattr(view_widget, 'arvore_lateral', None)
    if not arvore:
        return

    cadeias = set()
    def buscar(no):
        if no.text(0).startswith("Chain "):
            cadeias.add(no.text(0))
        for i in range(no.childCount()):
            buscar(no.child(i))

    for i in range(arvore.topLevelItemCount()):
        buscar(arvore.topLevelItem(i))

    if not cadeias:
        acao_vazia = QAction("(Nenhuma cadeia encontrada)", window)
        acao_vazia.setEnabled(False)
        menu.addAction(acao_vazia)
    else:
        for c in sorted(cadeias):
            acao = QAction(c, window)
            acao.triggered.connect(lambda checked, cad=c: selecionar_item_texto(window, cad))
            menu.addAction(acao)

def selecionar_item_texto(window, texto_alvo):
    view_widget = window.central_tabs.currentWidget()
    arvore = getattr(view_widget, 'arvore_lateral', None)
    if not arvore:
        return

    itens_antigos = arvore.selectedItems()
    aa_antigo = getattr(view_widget, 'aminoacido_selecionado', None)

    arvore.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    arvore.blockSignals(True)
    arvore.clearSelection()
    view_widget.aminoacido_selecionado = None

    def buscar_e_sel(no):
        if no.text(0) == texto_alvo:
            no.setSelected(True)
        for i in range(no.childCount()):
            buscar_e_sel(no.child(i))

    for i in range(arvore.topLevelItemCount()):
        buscar_e_sel(arvore.topLevelItem(i))

    arvore.blockSignals(False)
    visualizacao.atualizar_visual(view_widget)
    _registrar_historico_selecao(view_widget, itens_antigos, aa_antigo)

def selecionar_all_chains(window):
    if not hasattr(window, 'central_tabs') or window.central_tabs.count() == 0:
        return
    view_widget = window.central_tabs.currentWidget()
    arvore = getattr(view_widget, 'arvore_lateral', None)
    if not arvore:
        return

    itens_antigos = arvore.selectedItems()
    aa_antigo = getattr(view_widget, 'aminoacido_selecionado', None)

    arvore.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    arvore.blockSignals(True)
    arvore.clearSelection()
    view_widget.aminoacido_selecionado = None

    def buscar(no):
        if no.text(0).startswith("Chain "):
            no.setSelected(True)
        for i in range(no.childCount()):
            buscar(no.child(i))

    for i in range(arvore.topLevelItemCount()):
        buscar(arvore.topLevelItem(i))

    arvore.blockSignals(False)
    visualizacao.atualizar_visual(view_widget)
    _registrar_historico_selecao(view_widget, itens_antigos, aa_antigo)

def selecionar_all_ligands(window):
    if not hasattr(window, 'central_tabs') or window.central_tabs.count() == 0:
        return
    view_widget = window.central_tabs.currentWidget()
    arvore = getattr(view_widget, 'arvore_lateral', None)
    if not arvore:
        return

    itens_antigos = arvore.selectedItems()
    aa_antigo = getattr(view_widget, 'aminoacido_selecionado', None)

    arvore.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    arvore.blockSignals(True)
    arvore.clearSelection()
    view_widget.aminoacido_selecionado = None

    def buscar(no):
        if no.parent() and no.parent().text(0) in ["Ligands", "Cofactors"]:
            no.setSelected(True)
        for i in range(no.childCount()):
            buscar(no.child(i))

    for i in range(arvore.topLevelItemCount()):
        buscar(arvore.topLevelItem(i))

    arvore.blockSignals(False)
    visualizacao.atualizar_visual(view_widget)
    _registrar_historico_selecao(view_widget, itens_antigos, aa_antigo)

def atualizar_menu_nonstandard(menu, window):
    menu.clear()
    acao_all = QAction("All Ligands", window)
    acao_all.triggered.connect(lambda: selecionar_all_ligands(window))
    menu.addAction(acao_all)
    menu.addSeparator()

    if not hasattr(window, 'central_tabs') or window.central_tabs.count() == 0:
        acao_vazia = QAction("(Nenhuma estrutura aberta)", window)
        acao_vazia.setEnabled(False)
        menu.addAction(acao_vazia)
        return

    view_widget = window.central_tabs.currentWidget()
    arvore = getattr(view_widget, 'arvore_lateral', None)
    if not arvore:
        return

    ligantes = set()
    def buscar(no):
        if no.parent() and no.parent().text(0) in ["Ligands", "Cofactors"]:
            ligantes.add(no.text(0))
        for i in range(no.childCount()):
            buscar(no.child(i))

    for i in range(arvore.topLevelItemCount()):
        buscar(arvore.topLevelItem(i))

    if not ligantes:
        acao_vazia = QAction("(Nenhum ligante encontrado)", window)
        acao_vazia.setEnabled(False)
        menu.addAction(acao_vazia)
    else:
        for lig in sorted(ligantes):
            acao = QAction(lig, window)
            acao.triggered.connect(lambda checked, l=lig: selecionar_item_texto(window, l))
            menu.addAction(acao)

def selecionar_aminoacido(window, nome_aa):
    if not hasattr(window, 'central_tabs') or window.central_tabs.count() == 0:
        return
    view_widget = window.central_tabs.currentWidget()
    arvore = getattr(view_widget, 'arvore_lateral', None)

    itens_antigos = arvore.selectedItems() if arvore else []
    aa_antigo = getattr(view_widget, 'aminoacido_selecionado', None)

    if arvore:
        arvore.clearSelection()
    view_widget.aminoacido_selecionado = nome_aa
    visualizacao.atualizar_visual(view_widget)
    _registrar_historico_selecao(view_widget, itens_antigos, aa_antigo)

def inverter_selecao(window):
    if not hasattr(window, 'central_tabs') or window.central_tabs.count() == 0:
        return
    view_widget = window.central_tabs.currentWidget()
    arvore = getattr(view_widget, 'arvore_lateral', None)
    if not arvore:
        return

    itens_antigos = arvore.selectedItems()
    aa_antigo = getattr(view_widget, 'aminoacido_selecionado', None)

    arvore.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    view_widget.aminoacido_selecionado = None

    def estava_ativo(no):
        atual = no
        while atual is not None:
            if atual.isSelected():
                return True
            atual = atual.parent()
        return False

    nos_para_sel = []
    def mapear(no):
        texto = no.text(0)
        e_bloco = texto.startswith("Chain ") or (no.parent() and no.parent().text(0) in ["Ligands", "Cofactors"]) or (texto == "Water")
        if e_bloco:
            if not estava_ativo(no):
                nos_para_sel.append(no)
            return
        for i in range(no.childCount()):
            mapear(no.child(i))

    for i in range(arvore.topLevelItemCount()):
        mapear(arvore.topLevelItem(i))

    arvore.blockSignals(True)
    arvore.clearSelection()
    for no in nos_para_sel:
        no.setSelected(True)
    arvore.blockSignals(False)
    visualizacao.atualizar_visual(view_widget)
    _registrar_historico_selecao(view_widget, itens_antigos, aa_antigo)

def selecionar_tudo(window):
    if not hasattr(window, 'central_tabs') or window.central_tabs.count() == 0:
        return
    view_widget = window.central_tabs.currentWidget()
    arvore = getattr(view_widget, 'arvore_lateral', None)
    if not arvore:
        return

    itens_antigos = arvore.selectedItems()
    aa_antigo = getattr(view_widget, 'aminoacido_selecionado', None)

    arvore.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    view_widget.aminoacido_selecionado = None
    arvore.blockSignals(True)
    arvore.selectAll()
    arvore.blockSignals(False)
    visualizacao.atualizar_visual(view_widget)
    _registrar_historico_selecao(view_widget, itens_antigos, aa_antigo)

def limpar_selecao(window):
    if not hasattr(window, 'central_tabs') or window.central_tabs.count() == 0:
        return
    view_widget = window.central_tabs.currentWidget()
    arvore = getattr(view_widget, 'arvore_lateral', None)
    if not arvore:
        return

    itens_antigos = arvore.selectedItems()
    aa_antigo = getattr(view_widget, 'aminoacido_selecionado', None)

    view_widget.aminoacido_selecionado = None
    arvore.blockSignals(True)
    arvore.clearSelection()
    arvore.blockSignals(False)
    visualizacao.atualizar_visual(view_widget)
    _registrar_historico_selecao(view_widget, itens_antigos, aa_antigo)
