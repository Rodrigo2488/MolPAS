from rdkit import Chem
from rdkit.Chem import Descriptors
from PyQt6.QtWidgets import QApplication
from menubar.pred_menu import (results, predictions_ui)
# IMPORTAMOS TUDO DE UTILS AGORA!
from viewer.workspace_utils import extrair_ligantes_da_arvore, extrair_mol_rdkit

# =====================================================================
# 2. O MOTOR DE CÁLCULO (RDKIT)
# =====================================================================
def motor_rdkit_descritores(janela_ui, aba_atual):
    ligantes_selecionados, features_selecionadas = janela_ui.obter_itens_selecionados()
    total_ligantes = len(ligantes_selecionados)
    
    if total_ligantes == 0:
        janela_ui.adicionar_log("Error: No ligands selected.", "#d32f2f")
        janela_ui.finalizar_sucesso()
        return

    resultados_finais = {}

    for indice, nome_ligante in enumerate(ligantes_selecionados):
        if janela_ui.fase_atual != "CANCELAR": 
            break
            
        porcentagem = int((indice / total_ligantes) * 100)
        janela_ui.atualizar_progresso(porcentagem, f"Processing {nome_ligante} ({indice + 1}/{total_ligantes})...")
        janela_ui.adicionar_log(f"Extracting '{nome_ligante}' from workspace...", "black")
        QApplication.processEvents()
        
        # Agora a extração devolve a molécula e os avisos
        mol, avisos = extrair_mol_rdkit(nome_ligante, aba_atual)
        
        # Se o RDKit gerou algum aviso/erro, nós exibimos em LARANJA (#ff9800)
        if avisos:
            for linha_aviso in avisos.split('\n'):
                if linha_aviso.strip():
                    # Formata para ficar mais amigável na UI
                    texto_limpo = linha_aviso.split("] ")[-1] if "] " in linha_aviso else linha_aviso
                    janela_ui.adicionar_log(f"RDKit Warning: {texto_limpo}", "#ff9800")
        
        if mol is None:
            janela_ui.adicionar_log(f"Error: Failed to parse coordinates for {nome_ligante}. Calculation skipped.", "#d32f2f")
            continue
        try:
            mol.UpdatePropertyCache(strict=False)
            Chem.SanitizeMol(mol, catchErrors=True)
            Chem.GetSymmSSSR(mol) # Essencial para calcular TPSA, LogP e nRings
            Chem.AssignStereochemistry(mol, cleanIt=True, force=True, flagPossibleStereoCenters=True)
        except Exception:
            pass
            
        janela_ui.adicionar_log(f"Successfully loaded 3D structure for {nome_ligante}.", "black")
        resultados_finais[nome_ligante] = {}

        for feature in features_selecionadas:
            valor = "N/A"
            try:
                if "Molecular Weight" in feature: valor = round(Descriptors.MolWt(mol), 2)
                elif "LogP" in feature: valor = round(Descriptors.MolLogP(mol), 2)
                elif "TPSA" in feature: valor = round(Descriptors.TPSA(mol), 2)
                elif "HBD" in feature: valor = Descriptors.NumHDonors(mol)
                elif "HBA" in feature: valor = Descriptors.NumHAcceptors(mol)
                elif "nRotB" in feature: valor = Descriptors.NumRotatableBonds(mol)
                elif "Molar Refractivity" in feature: valor = round(Descriptors.MolMR(mol), 2)
                elif "Formal Charge" in feature: valor = Chem.GetFormalCharge(mol)
                elif "nHeavy" in feature: valor = mol.GetNumHeavyAtoms()
                elif "nHetAtoms" in feature: valor = Descriptors.NumHeteroatoms(mol)
                elif "nRings" in feature: valor = Descriptors.RingCount(mol)
                elif "nAromRings" in feature: valor = Descriptors.NumAromaticRings(mol)
                elif "Fsp3" in feature: valor = round(Descriptors.FractionCSP3(mol), 3)
                elif "nStereo" in feature: valor = len(Chem.FindMolChiralCenters(mol, includeUnassigned=True))
                    
                resultados_finais[nome_ligante][feature] = valor
                janela_ui.adicionar_log(f"Calculated {feature}: {valor}", "gray")
                QApplication.processEvents()
                
            except Exception as e:
                janela_ui.adicionar_log(f"Error calculating {feature}: {str(e)}", "#d32f2f")

    if janela_ui.fase_atual == "CANCELAR":
        janela_ui.atualizar_progresso(100, "All calculations completed.")
        janela_ui.resultados_calculo = resultados_finais 
        janela_ui.finalizar_sucesso()


# =====================================================================
# 3. A SUA FUNÇÃO DE ABERTURA
# =====================================================================
def abrir_janela_descritores(janela_principal):
    aba_atual = janela_principal.central_tabs.currentWidget()
    if not aba_atual or not hasattr(aba_atual, 'arvore_lateral'): 
        return
    
    ligantes_encontrados = extrair_ligantes_da_arvore(aba_atual.arvore_lateral)
    
    if ligantes_encontrados:
        descritores = [
           "Molecular Weight (MW)", "Partition Coefficient (LogP)", "Topological Polar Surface Area (TPSA)",
            "H-Bond Donors (HBD)", "H-Bond Acceptors (HBA)", "Number of Rotatable Bonds (nRotB)",
            "Molar Refractivity (MR)", "Formal Charge (FC)", "Heavy Atom Count (nHeavy)",
            "Number of Heteroatoms (nHetAtoms)", "Number of Rings (nRings)", "Number of Aromatic Rings (nAromRings)",
            "Fraction of sp3 Carbons (Fsp3)", "Number of Stereocenters (nStereo)",
        ]
        
        # O "pacote" que envia a função do RDKit para a UI
        def callback_rdkit(ui_window):
            motor_rdkit_descritores(ui_window, aba_atual)
            
        janela = predictions_ui.JanelaPredicoes(
            ligantes=ligantes_encontrados,
            titulo="Molecular Descriptors",
            label_dir="Select Descriptors",
            label_todos="All Descriptors",
            texto_botao="Calculate Descriptors",
            lista_features=descritores,
            callback_calculo=callback_rdkit,
            parent=janela_principal
        )
        janela.exec()

        if hasattr(janela, 'resultados_calculo') and janela.resultados_calculo:
            # Chama o nosso novo módulo para criar a tabela!
            results.exibir_tabela_resultados(
                janela_principal, 
                "Molecular Descriptors", 
                janela.resultados_calculo
            )