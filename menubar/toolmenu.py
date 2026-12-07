from menubar.tool_menu.build_complex_ui import BuildComplexTab
from menubar.tool_menu.rmsd_ui import iniciar_calculo_rmsd
from menubar.tool_menu.ramachandran import iniciar_ramachandran
from menubar.tool_menu.workspace_tool import gerenciar_workspace

def iniciar_build_complex(window):
    aba_complexo = BuildComplexTab(window)
    window.protein_view("Build Complex", aba_complexo)

def configurar_menu_tool(window, menu_bar):
    tool_menu = menu_bar.addMenu("Tools")
    # 1. Build Complex
    acao_build_complex = tool_menu.addAction("Build Complex")
    acao_build_complex.triggered.connect(lambda: iniciar_build_complex(window))    
    # 2. Calculate RMSD
    acao_calc_rmsd = tool_menu.addAction("Calculate RMSD")
    acao_calc_rmsd.triggered.connect(lambda: iniciar_calculo_rmsd(window))   
    # 3. Ramachandran Plot
    acao_ramachandran = tool_menu.addAction("Ramachandran Plot")
    acao_ramachandran.triggered.connect(lambda: iniciar_ramachandran(window))    
    # 4. Workspace
    acao_workspace = tool_menu.addAction("Workspace")
    acao_workspace.triggered.connect(lambda: gerenciar_workspace(window))
    
    # LÓGICA DE ATIVAÇÃO DOS BOTÕES
    def verificar_estado_menu():
        tem_ligante = False
        tem_proteina = False
        
        if hasattr(window, 'central_tabs') and window.central_tabs.count() > 0:
            aba_atual = window.central_tabs.currentWidget()
                
            if aba_atual and hasattr(aba_atual, 'arvore_lateral') and aba_atual.arvore_lateral:
                arvore = aba_atual.arvore_lateral
        
                if hasattr(arvore, 'possui_moleculas_calculaveis'):
                    tem_ligante = arvore.possui_moleculas_calculaveis()
                    
                if hasattr(arvore, 'possui_proteina'):
                    tem_proteina = arvore.possui_proteina()

        tem_qualquer_estrutura = tem_ligante or tem_proteina
        acao_calc_rmsd.setEnabled(True)
        acao_ramachandran.setEnabled(tem_qualquer_estrutura)
        acao_workspace.setEnabled(tem_qualquer_estrutura)

    tool_menu.aboutToShow.connect(verificar_estado_menu)
    
    return tool_menu
