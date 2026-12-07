from menubar.pred_menu import (descritores, druglikeness)

def configurar_menu_pred(window, menu_bar):
    
    pred_menu = menu_bar.addMenu("Predictions")

    # 1. Molecular Descriptors
    acao_descriptors = pred_menu.addAction("Molecular Descriptors")
    acao_descriptors.triggered.connect(lambda: descritores.abrir_janela_descritores(window))
    
    # 2. Drug-Likeness (Regra de Lipinski, Veber, Ghose, etc.)
    acao_druglikeness = pred_menu.addAction("Drug-Likeness")
    acao_druglikeness.triggered.connect(lambda: druglikeness.abrir_janela_druglikeness(window))
    
    pred_menu.addSeparator()
    
    # Espaço reservado para expansões futuras (ADMET, etc.)
    acao_admet = pred_menu.addAction("ADMET")
    acao_admet.setEnabled(False) # Desativado por enquanto

    def verificar_estado_menu():
        tem_ligante = False
        
        # 1. Verifica se existe alguma aba aberta
        if hasattr(window, 'central_tabs') and window.central_tabs.count() > 0:
            aba_atual = window.central_tabs.currentWidget()
                
            # 2. Verifica se a aba atual possui a árvore
            if aba_atual and hasattr(aba_atual, 'arvore_lateral') and aba_atual.arvore_lateral:
                arvore = aba_atual.arvore_lateral
                
                # 3. DELEGA a verificação para a árvore (seja ela qual for)
                if hasattr(arvore, 'possui_moleculas_calculaveis'):
                    tem_ligante = arvore.possui_moleculas_calculaveis()

        # 4. Ativa/Desativa os botões com base no resultado
        acao_descriptors.setEnabled(tem_ligante)
        acao_druglikeness.setEnabled(tem_ligante)

    # Conecta a verificação ao momento em que o usuário clica no menu
    pred_menu.aboutToShow.connect(verificar_estado_menu)
    
    return pred_menu