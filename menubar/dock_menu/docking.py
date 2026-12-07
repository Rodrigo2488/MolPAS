from copy import copy
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel
from viewer.view import Simple3DViewer
from menubar.dock_menu.docking_ui import JanelaDocking

def iniciar_docking(window):
    aba_atual = None
    registros = []
    lista_cavidades_ia = []
    
    if hasattr(window, 'central_tabs'):
        aba_atual = window.central_tabs.currentWidget()
        if aba_atual:
            if hasattr(aba_atual, 'registros'):
                registros.extend(aba_atual.registros)
                
            # ---> PUXA AS CAVIDADES
            if hasattr(aba_atual, 'arvore_lateral') and hasattr(aba_atual.arvore_lateral, 'cavidades_p2rank'):
                lista_cavidades_ia = aba_atual.arvore_lateral.cavidades_p2rank
            
            # ---> LÓGICA DE CATÁLOGO
            catalogo = getattr(getattr(aba_atual, 'arvore_lateral', None), 'catalogo', [])
            for cat_item in catalogo:
                if cat_item not in registros:
                    registros.append(cat_item)
    
    # ==========================================
    # 1. BUSCA DO RECEPTOR PREPARADO
    # ==========================================
    proteinas = [r for r in registros if getattr(r, 'formato', '') == 'pdbqt']
    receptor_obj = None
    
    for p in proteinas:
        if getattr(p, 'is_receptor_prepared', False) == True:
            receptor_obj = p
            break

    if receptor_obj:
        receptor_nome = receptor_obj.nome
        if not receptor_nome.endswith(".pdbqt"):
            receptor_nome += ".pdbqt"
    else:
        receptor_nome = "No Receptor Ready"

    # ==========================================
    # 2. BUSCA DOS LIGANTES PREPARADOS
    # ==========================================
    ligantes_preparados = []
    dicionario_payloads_iniciais = {}
    mols_gabarito = {}
    
    for reg in registros:
        if getattr(reg, 'is_prepared', False) == True:
            nome_lig = reg.nome
            if nome_lig not in ligantes_preparados:
                ligantes_preparados.append(nome_lig)
                
                payload = getattr(reg, 'pdbqt_payload', None) or getattr(reg, 'conteudo', None)
                if payload:
                    dicionario_payloads_iniciais[nome_lig] = payload
                    
                mol_g = getattr(reg, 'mol_rdkit_preparada', None)
                if not mol_g and getattr(reg, 'formato', '') in ['sdf', 'mol'] and getattr(reg, 'conteudo', ''):
                    try:
                        from rdkit import Chem
                        mol_g = Chem.MolFromMolBlock(reg.conteudo)
                    except Exception:
                        pass
                if mol_g:
                    mols_gabarito[nome_lig] = mol_g
                    nome_tronco = nome_lig.rsplit('.', 1)[0]
                    mols_gabarito[nome_tronco] = mol_g
                    if nome_tronco.endswith('_Prep'):
                        mols_gabarito[nome_tronco[:-5]] = mol_g
                    else:
                        mols_gabarito[f"{nome_tronco}_Prep"] = mol_g

    # ==========================================
    # 3. CRIAÇÃO DA INTERFACE (Agora no lugar certo!)
    # ==========================================
    janela = JanelaDocking(receptor_nome, ligantes_preparados, lista_cavidades_ia, parent=window)
    janela.ligantes_adicionais = dicionario_payloads_iniciais
    janela.mols_gabarito_vivas = mols_gabarito
    
    # Guarda o payload da proteína para a Thread de execução
    if receptor_obj:
        janela.receptor_payload = receptor_obj.conteudo
        janela.receptor_repaired_pdb = getattr(receptor_obj, 'repaired_pdb', '')
        if hasattr(janela, 'pagina_2') and hasattr(janela.pagina_2, 'set_receptor_dados'):
            janela.pagina_2.set_receptor_dados(janela.receptor_payload, janela.receptor_repaired_pdb)
    
    # ==========================================
    # 4. RENDERIZAÇÃO E TRAVA DE SEGURANÇA
    # ==========================================
    if receptor_obj:
        viewer_3d = Simple3DViewer()
        proteina_limpa = copy(receptor_obj)
        viewer_3d.carregar_moleculas([proteina_limpa])
        
        viewer_3d.page().runJavaScript("""
            setTimeout(() => {
                visualizador.setStyle({}, {cartoon: {color: 'spectrum'}});
                visualizador.zoomTo();
                visualizador.render();
            }, 200);
        """)
        janela.set_3d_viewer(viewer_3d)
    else:
        lbl_aviso = QLabel("No prepared receptor found.\n\nPlease use 'Import Files' to load a structure.")
        lbl_aviso.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        lbl_aviso.setStyleSheet("""
            QLabel { background-color: #eaeaea; color: #d32f2f; font-size: 16px; font-weight: bold; border: 2px dashed #cccccc; }
        """)
        
        janela.set_3d_viewer(lbl_aviso)
        janela.btn_next.setEnabled(False)
        janela.btn_next.setStyleSheet("""
            QPushButton { font-weight: bold; font-size: 14px; background-color: #cccccc; color: #666666; border-radius: 5px; }
        """)
        
    janela.exec()
    if receptor_obj and 'viewer_3d' in locals():
        try:
            viewer_3d.setPage(None)
            viewer_3d.deleteLater()
        except Exception:
            pass