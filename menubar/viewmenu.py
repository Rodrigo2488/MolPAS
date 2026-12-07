from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMenu
from PyQt6.QtGui import (QAction, QKeySequence)
from menubar.view_menu import (spinmovie, structure, surfaces, diagram, color, interactions, ligand_diagram_2d)

def alternar_fullscreen(window):
    aba_atual = None
    if hasattr(window, 'central_tabs') and window.central_tabs.count() > 0:
        aba_atual = window.central_tabs.currentWidget()

    if window.isFullScreen():
        window.showNormal() 
        window.menuBar().setVisible(True)
        
        if hasattr(window, 'central_tabs'):
            window.central_tabs.tabBar().setVisible(True)
            
        if aba_atual and hasattr(aba_atual, 'arvore_lateral'):
            aba_atual.arvore_lateral.setVisible(True)
    else:
        window.showFullScreen()
        window.menuBar().setVisible(False)
        
        if hasattr(window, 'central_tabs'):
            window.central_tabs.tabBar().setVisible(False)

def configurar_menu_view(window, barra_menus):
    view_menu = barra_menus.addMenu("View")
    
    # Ao clicar em "Full Screen"
    acao_fullscreen = QAction("Full Screen", window)
    acao_fullscreen.setShortcut(QKeySequence(Qt.Key.Key_F11))
    acao_fullscreen.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
    acao_fullscreen.triggered.connect(lambda: alternar_fullscreen(window))
    view_menu.addAction(acao_fullscreen)
    window.addAction(acao_fullscreen)
    
    # ESC invisível
    acao_esc = QAction(window)
    acao_esc.setShortcut("Esc")
    acao_esc.triggered.connect(lambda: alternar_fullscreen(window) if window.isFullScreen() else None)
    window.addAction(acao_esc)
    
    # Ao clicar em "Spin Movie"
    acao_spin = QAction("Spin Movie...", window)
    acao_spin.triggered.connect(lambda: spinmovie.abrir_janela_spin(window))
    view_menu.addAction(acao_spin)
    
    # Ao clicar em "Color"
    view_menu.addSeparator()
    color_submenu = color.criar_submenu_color(window)
    view_menu.addMenu(color_submenu)
    view_menu.addSeparator()
    
    # Submenu "Interactions"
    interactions_submenu = QMenu("Interactions", window)

    # 1. Mapa 2D Vetorial (Estrutura química com setas)
    acao_2d_map = QAction("2D Interaction Map", window)
    acao_2d_map.triggered.connect(lambda: ligand_diagram_2d.gerar_mapa_2d(window))
    interactions_submenu.addAction(acao_2d_map)

    # 2. Rede 2D em Grafo
    acao_2d_diagram = QAction("2D Interaction Network", window)
    acao_2d_diagram.triggered.connect(lambda: diagram.gerar_diagrama_2d(window))
    interactions_submenu.addAction(acao_2d_diagram)

    # 3. Visualização 3D
    acao_lig_interactions = QAction("3D Interaction View", window)
    acao_lig_interactions.triggered.connect(lambda: interactions.mostrar_interacoes_3d(window))
    interactions_submenu.addAction(acao_lig_interactions)

    view_menu.addMenu(interactions_submenu)
    
    # Ao clicar em "Surfaces"
    view_menu.addSeparator()
    surfaces_submenu = QMenu("Surfaces", window)
    
    acao_surf_molecular = QAction("Molecular", window)
    acao_surf_molecular.triggered.connect(lambda: surfaces.gerar_superficie_molecular(window))
    surfaces_submenu.addAction(acao_surf_molecular)
    
    acao_surf_hydrophobic = QAction("Hydrophobic", window)
    acao_surf_hydrophobic.triggered.connect(lambda: surfaces.gerar_superficie_hidrofobica(window))
    surfaces_submenu.addAction(acao_surf_hydrophobic)
    
    acao_surf_electrostatic = QAction("Electrostatic", window)
    acao_surf_electrostatic.triggered.connect(lambda: surfaces.gerar_superficie_eletrostatica(window))
    surfaces_submenu.addAction(acao_surf_electrostatic)
    
    view_menu.addMenu(surfaces_submenu)
    view_menu.addSeparator()
    
    # Ao clicar em "Clear Surfaces"
    acao_surf_clear = QAction("Clear Surfaces", window)
    acao_surf_clear.triggered.connect(lambda: surfaces.limpar_superficies(window))
    view_menu.addAction(acao_surf_clear)
    
    # Ao clicar em "Structure"
    view_menu.addSeparator()
    structure_submenu = QMenu("Structure", window)
    protein_sub = QMenu("Protein", window)
    acoes_prot = [
        ("Cartoon", "cartoon"),
        ("Stick", "stick"),
        ("Ball and Stick", "ball_and_stick"),
        ("Spheres", "sphere"),
        ("Lines", "line")
    ]
    for nome_menu, cod_estilo in acoes_prot:
        acao = QAction(nome_menu, window)
        acao.triggered.connect(lambda checked, e=cod_estilo: structure.mudar_estilo_proteina(window, e))
        protein_sub.addAction(acao)
        
    ligand_sub = QMenu("Ligand", window)
    acoes_lig = [
        ("Stick", "stick"),
        ("Ball and Stick", "ball_and_stick"),
        ("Spheres", "sphere")
    ]
    for nome_menu, cod_estilo in acoes_lig:
        acao = QAction(nome_menu, window)
        acao.triggered.connect(lambda checked, e=cod_estilo: structure.mudar_estilo_ligante(window, e))
        ligand_sub.addAction(acao)
        
    structure_submenu.addMenu(protein_sub)
    structure_submenu.addMenu(ligand_sub)
    view_menu.addMenu(structure_submenu)
    view_menu.addSeparator()

    def verificar_estado_menu():
        aba_atual = None
        tem_aba = False
        
        if hasattr(window, 'central_tabs') and window.central_tabs.count() > 0:
            aba_atual = window.central_tabs.currentWidget()
            if aba_atual:
                tem_aba = True

        tem_arquivo = False
        if tem_aba:
            if hasattr(aba_atual, 'moleculas') and bool(aba_atual.moleculas):
                tem_arquivo = True
            elif hasattr(aba_atual, 'dados_molecula') and bool(aba_atual.dados_molecula):
                tem_arquivo = True
            elif hasattr(aba_atual, 'arvore_lateral') and aba_atual.arvore_lateral.topLevelItemCount() > 0:
                tem_arquivo = True
            elif hasattr(aba_atual, 'proteina_atual') and bool(aba_atual.proteina_atual):
                tem_arquivo = True
            elif hasattr(aba_atual, 'registros') and bool(aba_atual.registros):
                tem_arquivo = True

        tipo_aba = getattr(aba_atual, 'tipo_aba', '3D') if tem_aba else None
        eh_3d = (tipo_aba == '3D') and tem_arquivo
        tem_superficie = getattr(aba_atual, 'superficie_ativa', False)

        acao_spin.setEnabled(eh_3d)
        color_submenu.menuAction().setEnabled(eh_3d)
        interactions_submenu.menuAction().setEnabled(eh_3d)
        surfaces_submenu.menuAction().setEnabled(eh_3d)
        structure_submenu.menuAction().setEnabled(eh_3d)
        acao_surf_clear.setEnabled(eh_3d and tem_superficie)

    view_menu.aboutToShow.connect(verificar_estado_menu)
    return view_menu
