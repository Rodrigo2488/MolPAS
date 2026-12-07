from menubar.dock_menu import cavities_ui, cavities
from menubar.dock_menu.ligand_prep import iniciar_preparacao_ligantes
from menubar.dock_menu.protein_prep import iniciar_preparacao_proteina
from menubar.dock_menu.docking import iniciar_docking
def configurar_menu_dock(window, menu_bar):
    dock_menu = menu_bar.addMenu("Docking")
    
    # 1. Prepare Ligands
    acao_prep_lig = dock_menu.addAction("Prepare Ligands")
    acao_prep_lig.triggered.connect(lambda: iniciar_preparacao_ligantes(window))
    
    # 2. Prepare Receptors
    acao_prep_prot = dock_menu.addAction("Prepare Receptors")
    acao_prep_prot.triggered.connect(lambda: iniciar_preparacao_proteina(window))
    
    # 3. Detect Cavities
    acao_cavities = dock_menu.addAction("Detect Cavities")
    acao_cavities.triggered.connect(lambda: cavities.iniciar_deteccao_cavidades(window))
    
    # 4. Molecular Docking
    acao_docking = dock_menu.addAction("Molecular Docking")
    acao_docking.triggered.connect(lambda: iniciar_docking(window))

    # LÓGICA DE ATIVAÇÃO DOS BOTÕES
    def verificar_estado_menu():
        tem_ligante = False
        tem_proteina = False
        
        # 1. Verifica se existe alguma aba aberta
        if hasattr(window, 'central_tabs') and window.central_tabs.count() > 0:
            aba_atual = window.central_tabs.currentWidget()
                
            # 2. Verifica se a aba atual possui a árvore
            if aba_atual and hasattr(aba_atual, 'arvore_lateral') and aba_atual.arvore_lateral:
                arvore = aba_atual.arvore_lateral
                
                # 3. Faz as verificações de forma independente
                if hasattr(arvore, 'possui_moleculas_calculaveis'):
                    tem_ligante = arvore.possui_moleculas_calculaveis()
                    
                if hasattr(arvore, 'possui_proteina'):
                    tem_proteina = arvore.possui_proteina()

        # 4. Ativa/Desativa os botões com base no que cada ação precisa
        acao_cavities.setEnabled(tem_proteina)
        acao_prep_prot.setEnabled(tem_proteina)
        acao_prep_lig.setEnabled(tem_ligante)
    dock_menu.aboutToShow.connect(verificar_estado_menu)
    
    return dock_menu