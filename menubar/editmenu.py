from PyQt6.QtCore import Qt
from PyQt6.QtGui import (QAction, QKeySequence)
from menubar.edit_menu import (edit_estrutura, edit_selecao, historico)

def configurar_menu_edit(window, menu_bar):
    edit_menu = menu_bar.addMenu("Edit")
    # Ao clicar em "Undo" (desfazer)
    acao_undo = QAction("Undo", window)
    acao_undo.setShortcut(QKeySequence("Ctrl+Z"))
    acao_undo.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
    acao_undo.triggered.connect(lambda: historico.executar_undo(window))
    edit_menu.addAction(acao_undo)
    window.addAction(acao_undo)
    window.acao_undo = acao_undo
    # Ao clicar em "Redo" (refazer)
    acao_redo = QAction("Redo", window)
    acao_redo.setShortcut(QKeySequence("Ctrl+Y"))
    acao_redo.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
    acao_redo.triggered.connect(lambda: historico.executar_redo(window))
    edit_menu.addAction(acao_redo)
    window.addAction(acao_redo)
    window.acao_redo = acao_redo
    historico.atualizar_acoes_menu(window)
    # Ao clicar em "Select"
    edit_menu.addSeparator() # Adiciona uma linha divisória
    select_submenu = edit_menu.addMenu("Select")
    # 1. Submenu "Chains"
    chains_submenu = select_submenu.addMenu("Chains")
    chains_submenu.aboutToShow.connect(
        lambda: edit_selecao.atualizar_menu_chains(chains_submenu, window)
    )
    # 2. Submenu "Nonstandard Residues"
    nonstandard_submenu = select_submenu.addMenu("Nonstandard Residues")
    # Conecta o submenu à função que vai criá-lo em tempo real
    nonstandard_submenu.aboutToShow.connect(
        lambda: edit_selecao.atualizar_menu_nonstandard(nonstandard_submenu, window)
    )
    # 3. Submenu "Amino Acid Residues"
    amino_submenu = select_submenu.addMenu("Amino Acid Residues")
    # Lista dos 20 aminoácidos padrão
    amino_acids = [
        "ALA", "ARG", "ASN", "ASP", "CYS", "GLN", "GLU", "GLY", "HIS", "ILE",
        "LEU", "LYS", "MET", "PHE", "PRO", "SER", "THR", "TRP", "TYR", "VAL"
    ]
    for aa in amino_acids:
        acao_aa = QAction(aa, window)
        acao_aa.triggered.connect(lambda checked, a=aa: edit_selecao.selecionar_aminoacido(window, a))
        amino_submenu.addAction(acao_aa)

    # Ao clicar em "Invert Selection"
    edit_menu.addSeparator() # Adiciona uma linha divisória
    acao_invert_selection = QAction("Invert Selection", window)
    acao_invert_selection.triggered.connect(lambda: edit_selecao.inverter_selecao(window))
    edit_menu.addAction(acao_invert_selection)
    # Ao clicar em "Select All"
    acao_select_all = QAction("Select All", window)
    acao_select_all.setShortcut("Ctrl+A")
    acao_select_all.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
    acao_select_all.triggered.connect(lambda: edit_selecao.selecionar_tudo(window))
    edit_menu.addAction(acao_select_all)
    # Ao clicar em "Clear Selection"
    acao_clear = QAction("Clear Selection", window)
    acao_clear.triggered.connect(lambda: edit_selecao.limpar_selecao(window))
    edit_menu.addAction(acao_clear)
    # Ao clicar em "Show"
    edit_menu.addSeparator() # Adiciona uma linha divisória
    acao_show = QAction("Show", window)
    acao_show.triggered.connect(lambda: edit_estrutura.acao_global_show(window))
    edit_menu.addAction(acao_show)
    # Ao clicar em "Hide"
    acao_hide = QAction("Hide", window)
    acao_hide.triggered.connect(lambda: edit_estrutura.acao_global_hide(window))
    edit_menu.addAction(acao_hide)
    # Ao clicar em "Delete"
    acao_delete = QAction("Delete", window)
    acao_delete.setShortcut(QKeySequence(Qt.Key.Key_Delete)) 
    acao_delete.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
    acao_delete.triggered.connect(lambda: edit_estrutura.acao_global_delete(window))
    edit_menu.addAction(acao_delete)
    window.addAction(acao_delete)

# Verifica se existe o sistema de abas e se há pelo menos uma aberta
    def verificar_abas_abertas():
        tem_visualizador_valido = False
        tem_algo_selecionado = False
        tem_item_visivel = False 
        tem_item_oculto = False
        
        if hasattr(window, 'central_tabs') and window.central_tabs.count() > 0:
            aba_atual = window.central_tabs.currentWidget()
            
            # Verifica se a aba atual é de fato um visualizador (tem a página web do 3Dmol)
            if hasattr(aba_atual, 'page'):
                tem_visualizador_valido = True

                # Checa o estado da árvore lateral
                arvore = getattr(aba_atual, 'arvore_lateral', None)
                if arvore:
                    itens_selecionados = arvore.selectedItems()
                    num_selecionados = len(itens_selecionados)
                    
                    if num_selecionados > 0:
                        tem_algo_selecionado = True

                        # Varre os itens selecionados para ver o estado das caixinhas
                        for item in itens_selecionados:
                            if item.checkState(0) == Qt.CheckState.Checked:
                                tem_item_visivel = True
                            elif item.checkState(0) == Qt.CheckState.Unchecked:
                                tem_item_oculto = True

                            if tem_item_visivel and tem_item_oculto:
                                break

        # ==========================================================
        # BOTÕES DINÂMICOS (Ficam cinzas para dar feedback visual)
        # ==========================================================
        historico.atualizar_acoes_menu(window)
        select_submenu.setEnabled(tem_visualizador_valido)
        acao_clear.setEnabled(tem_visualizador_valido and tem_algo_selecionado)
        acao_delete.setEnabled(tem_visualizador_valido and tem_algo_selecionado)
        acao_show.setEnabled(tem_visualizador_valido and tem_item_oculto)
        acao_hide.setEnabled(tem_visualizador_valido and tem_item_visivel)
        
    edit_menu.aboutToShow.connect(verificar_abas_abertas)

    # Retorna o menu criado para o home.py
    return edit_menu