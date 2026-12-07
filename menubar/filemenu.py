from PyQt6.QtCore import QTimer
from menubar.file_menu import save_image
from menubar.file_menu.open_file import open_file
from menubar.file_menu.open_pdb import online_pdb
from viewer.view import Molecule3DViewer
from menubar.file_menu.save import executar_save, executar_save_as
from menubar.file_menu.recentes import atualizar_menu_recentes, adicionar_recente
from menubar.edit_menu.visualizacao import atualizar_visual


def configurar_menu_file(window, menu_bar):
    filemenu = menu_bar.addMenu("File")
    def abrir_arquivo():
        moleculas, destino = open_file(window)
        if moleculas:
            aba_atual = window.central_tabs.currentWidget() if (hasattr(window, 'central_tabs') and window.central_tabs.count() > 0) else None
            if destino == 'current' and isinstance(aba_atual, Molecule3DViewer):
                arvore = getattr(aba_atual, 'arvore_lateral', None)
                if arvore: arvore.blockSignals(True)
                aba_atual.inserir_moleculas(moleculas)
                if arvore: arvore.blockSignals(False)
            else:
                if len(moleculas) == 1:
                    nome_aba = moleculas[0].nome
                elif all(getattr(m, 'categoria', '') == 'Ligands' for m in moleculas):
                    nome_aba = f"Library ({len(moleculas)})"
                else:
                    nome_aba = f"Complex ({len(moleculas)})"
                aba_3d = Molecule3DViewer(moleculas)
                window.protein_view(nome_aba, aba_3d)
            for mol in moleculas:
                adicionar_recente(window, mol.caminho)

    def acao_abrir_pdb():
        online_pdb(window)

    def acao_inserir_arquivo():
        aba_atual = window.central_tabs.currentWidget() if (hasattr(window, 'central_tabs') and window.central_tabs.count() > 0) else None
        qtd_existente = len(aba_atual.arvore_lateral.registros) if (isinstance(aba_atual, Molecule3DViewer) and hasattr(aba_atual, 'arvore_lateral') and hasattr(aba_atual.arvore_lateral, 'registros')) else 0
        novas_moleculas, destino = open_file(window, "Insert Molecular Structure(s)", start_id=qtd_existente, destino_padrao="current")
        if novas_moleculas:
            if destino == 'current' and isinstance(aba_atual, Molecule3DViewer):
                arvore = getattr(aba_atual, 'arvore_lateral', None)
                if arvore: arvore.blockSignals(True)
                aba_atual.inserir_moleculas(novas_moleculas)
                if arvore: arvore.blockSignals(False)
            else:
                nome_aba = novas_moleculas[0].nome if len(novas_moleculas) == 1 else (f"Library ({len(novas_moleculas)})" if all(getattr(m, 'categoria', '') == 'Ligands' for m in novas_moleculas) else f"Complex ({len(novas_moleculas)})")
                aba_3d = Molecule3DViewer(novas_moleculas)
                window.protein_view(nome_aba, aba_3d)
            for mol in novas_moleculas:
                adicionar_recente(window, mol.caminho)
    
    # Ao clicar em "Open"
    action_open = filemenu.addAction("Open...")
    action_open.setShortcut("Ctrl+O")
    action_open.triggered.connect(lambda checked=False: abrir_arquivo())
    
    # Ao clicar em "Open PDB"
    action_open_pdb = filemenu.addAction("Open PDB...")
    action_open_pdb.triggered.connect(lambda checked=False: acao_abrir_pdb())
    filemenu.addSeparator()
    
    # Ao clicar em "Insert From"
    action_insert_from = filemenu.addAction("Insert From")
    action_insert_from.triggered.connect(lambda checked=False: acao_inserir_arquivo())
    filemenu.addSeparator() 

    def roteador_salvar(como_novo=False):
        aba_atual = window.central_tabs.currentWidget()
        
        # Se for a aba do Complexo, usamos a nossa lógica especial PDB!
        if aba_atual.__class__.__name__ == "BuildComplexTab":
            from PyQt6.QtWidgets import QFileDialog, QMessageBox
            from menubar.file_menu.save import exportar_complexo_pdb
            
            caminho, _ = QFileDialog.getSaveFileName(window, "Save Complex As PDB", "", "PDB Files (*.pdb)")
            if caminho:
                try:
                    exportar_complexo_pdb(aba_atual, caminho)
                    QMessageBox.information(window, "Success", f"Complex successfully saved at:\n{caminho}")
                except Exception as e:
                    QMessageBox.critical(window, "Error", f"Failed to save complex:\n{str(e)}")
        else:
            # Se for o Workspace normal, segue a vida normal
            if como_novo:
                executar_save_as(window)
            else:
                executar_save(window)
    
    # Ao clicar em "Save"
    action_save = filemenu.addAction("Save")
    action_save.setShortcut("Ctrl+S")
    action_save.triggered.connect(lambda checked=False: roteador_salvar(como_novo=False))
    
    # Ao clicar em "Save As"
    action_save_as = filemenu.addAction("Save As...")
    action_save_as.triggered.connect(lambda checked=False: roteador_salvar(como_novo=True))

    # Ao clicar em "Save Image..."
    action_save_image = filemenu.addAction("Save Image...")
    action_save_image.triggered.connect(lambda checked=False: save_image.abrir_dialogo_salvar(window))
    
    # LÓGICA DE ATIVAÇÃO DOS BOTÕES
    def verificar_abas_abertas():
        tem_visualizador_valido = False
        tem_qualquer_aba = False
        
        if hasattr(window, 'central_tabs') and window.central_tabs.count() > 0:
            tem_qualquer_aba = True
            aba_atual = window.central_tabs.currentWidget()
            if hasattr(aba_atual, 'page') or hasattr(aba_atual, 'viewer'):
                tem_visualizador_valido = True
                
        action_insert_from.setEnabled(tem_visualizador_valido)
        action_save.setEnabled(tem_visualizador_valido)
        action_save_as.setEnabled(tem_visualizador_valido)
        action_save_image.setEnabled(tem_visualizador_valido)
        action_close.setEnabled(tem_qualquer_aba)
        
    filemenu.aboutToShow.connect(verificar_abas_abertas)
    filemenu.addSeparator() 
    
    # Ao clicar em "Recent files"
    window.recent_menu = filemenu.addMenu("Recent Files")
    atualizar_menu_recentes(window)
    window.recent_menu.aboutToShow.connect(lambda: atualizar_menu_recentes(window))
    filemenu.addSeparator()
    
    # Ao clicar em "Close"
    action_close = filemenu.addAction("Close")
    action_close.setShortcut("Ctrl+W")
    action_close.triggered.connect(
    lambda checked=False: window._close_tab(window.central_tabs.currentIndex())
    )
    
    # Ao clicar em "Exit"
    action_exit = filemenu.addAction("Exit")
    action_exit.setShortcut("Alt+F4")
    action_exit.triggered.connect(window.close)

    return filemenu