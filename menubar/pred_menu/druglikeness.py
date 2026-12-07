from rdkit import Chem
from rdkit.Chem import Descriptors, QED, FilterCatalog
from PyQt6.QtWidgets import QApplication
from menubar.pred_menu import (results, predictions_ui)
from viewer.workspace_utils import (extrair_ligantes_da_arvore, extrair_mol_rdkit)

# Inicialização do Catálogo PAINS
params = FilterCatalog.FilterCatalogParams()
params.AddCatalog(FilterCatalog.FilterCatalogParams.FilterCatalogs.PAINS)
pains_catalog = FilterCatalog.FilterCatalog(params)


# =====================================================================
# FUNÇÕES DE AVALIAÇÃO (Retornam Tuplas: (Status, ToolTip))
# =====================================================================
def avaliar_lipinski(mol):
    mw = Descriptors.MolWt(mol)
    logp = Descriptors.MolLogP(mol)
    hbd = Descriptors.NumHDonors(mol)
    hba = Descriptors.NumHAcceptors(mol)
    
    violacoes = []
    if mw > 500: violacoes.append(f"MW = {mw:.1f} (> 500)")
    if logp > 5: violacoes.append(f"LogP = {logp:.1f} (> 5)")
    if hbd > 5:  violacoes.append(f"HBD = {hbd} (> 5)")
    if hba > 10: violacoes.append(f"HBA = {hba} (> 10)")
        
    if len(violacoes) <= 1:
        return ("Pass", "")
    return ("Fail", "Violations:\n" + "\n".join(violacoes))

def avaliar_veber(mol):
    nrotb = Descriptors.NumRotatableBonds(mol)
    tpsa = Descriptors.TPSA(mol)
    
    violacoes = []
    if nrotb > 10: violacoes.append(f"nRotB = {nrotb} (> 10)")
    if tpsa > 140: violacoes.append(f"TPSA = {tpsa:.1f} (> 140)")
        
    if not violacoes:
        return ("Pass", "")
    return ("Fail", "Violations:\n" + "\n".join(violacoes))

def avaliar_ghose(mol):
    mw = Descriptors.MolWt(mol)
    logp = Descriptors.MolLogP(mol)
    mr = Descriptors.MolMR(mol)
    natoms = mol.GetNumAtoms()
    
    violacoes = []
    if not (160 <= mw <= 480): violacoes.append(f"MW = {mw:.1f} (Must be 160-480)")
    if not (-0.4 <= logp <= 5.6): violacoes.append(f"LogP = {logp:.1f} (Must be -0.4-5.6)")
    if not (40 <= mr <= 130): violacoes.append(f"MR = {mr:.1f} (Must be 40-130)")
    if not (20 <= natoms <= 70): violacoes.append(f"nAtoms = {natoms} (Must be 20-70)")
        
    if not violacoes:
        return ("Pass", "")
    return ("Fail", "Violations:\n" + "\n".join(violacoes))

def avaliar_egan(mol):
    logp = Descriptors.MolLogP(mol)
    tpsa = Descriptors.TPSA(mol)
    
    violacoes = []
    if logp > 5.88: violacoes.append(f"LogP = {logp:.1f} (> 5.88)")
    if tpsa > 131.6: violacoes.append(f"TPSA = {tpsa:.1f} (> 131.6)")
        
    if not violacoes:
        return ("Pass", "")
    return ("Fail", "Violations:\n" + "\n".join(violacoes))

def avaliar_muegge(mol):
    mw = Descriptors.MolWt(mol)
    logp = Descriptors.MolLogP(mol)
    tpsa = Descriptors.TPSA(mol)
    nrings = Descriptors.RingCount(mol)
    ncarbon = sum(1 for atom in mol.GetAtoms() if atom.GetAtomicNum() == 6)
    nhetero = Descriptors.NumHeteroatoms(mol)
    nrotb = Descriptors.NumRotatableBonds(mol)
    hba = Descriptors.NumHAcceptors(mol)
    hbd = Descriptors.NumHDonors(mol)
    
    violacoes = []
    if not (200 <= mw <= 600): violacoes.append(f"MW = {mw:.1f} (200-600)")
    if not (-2 <= logp <= 5): violacoes.append(f"LogP = {logp:.1f} (-2 to 5)")
    if tpsa > 150: violacoes.append(f"TPSA = {tpsa:.1f} (> 150)")
    if nrings > 7: violacoes.append(f"nRings = {nrings} (> 7)")
    if ncarbon < 4: violacoes.append(f"nC = {ncarbon} (< 4)")
    if nhetero < 1: violacoes.append(f"nHet = {nhetero} (< 1)")
    if nrotb > 15: violacoes.append(f"nRotB = {nrotb} (> 15)")
    if hba > 10: violacoes.append(f"HBA = {hba} (> 10)")
    if hbd > 5: violacoes.append(f"HBD = {hbd} (> 5)")
        
    if not violacoes:
        return ("Pass", "")
    return ("Fail", "Violations:\n" + "\n".join(violacoes))

def avaliar_pains(mol):
    if pains_catalog.HasMatch(mol):
        match = pains_catalog.GetFirstMatch(mol)
        return ("Warning", f"PAINS Alert:\n{match.GetDescription()}")
    return ("Pass", "")


# =====================================================================
# O MOTOR DE CÁLCULO
# =====================================================================
def motor_rdkit_druglikeness(janela_ui, aba_atual):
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
        janela_ui.atualizar_progresso(porcentagem, f"Evaluating {nome_ligante} ({indice + 1}/{total_ligantes})...")
        QApplication.processEvents()
        
        mol, avisos = extrair_mol_rdkit(nome_ligante, aba_atual)
        
        if avisos:
            for linha_aviso in avisos.split('\n'):
                if linha_aviso.strip():
                    texto_limpo = linha_aviso.split("] ")[-1] if "] " in linha_aviso else linha_aviso
                    janela_ui.adicionar_log(f"RDKit Warning: {texto_limpo}", "#ff9800")
        
        if mol is None:
            janela_ui.adicionar_log(f"Error: Failed to parse coordinates for {nome_ligante}.", "#d32f2f")
            continue
        try:
            mol.UpdatePropertyCache(strict=False)
            Chem.SanitizeMol(mol, catchErrors=True)
            Chem.GetSymmSSSR(mol) # Vital para os filtros de Lipinski e Veber
            Chem.AssignStereochemistry(mol, cleanIt=True, force=True, flagPossibleStereoCenters=True)
        except Exception:
            pass
            
        resultados_finais[nome_ligante] = {}

        for feature in features_selecionadas:
            valor = ("N/A", "")
            try:
                if "Lipinski" in feature: valor = avaliar_lipinski(mol)
                elif "Veber" in feature: valor = avaliar_veber(mol)
                elif "Ghose" in feature: valor = avaliar_ghose(mol)
                elif "Egan" in feature: valor = avaliar_egan(mol)
                elif "Muegge" in feature: valor = avaliar_muegge(mol)
                elif "PAINS" in feature: valor = avaliar_pains(mol)
                elif "QED" in feature: valor = (round(QED.qed(mol), 3), "")
                    
                resultados_finais[nome_ligante][feature] = valor
                janela_ui.adicionar_log(f"Evaluated {feature}: {valor[0]}", "gray")
                QApplication.processEvents()
                
            except Exception as e:
                janela_ui.adicionar_log(f"Error evaluating {feature}: {str(e)}", "#d32f2f")

    if janela_ui.fase_atual == "CANCELAR":
        janela_ui.atualizar_progresso(100, "All evaluations completed.")
        janela_ui.resultados_calculo = resultados_finais 
        janela_ui.finalizar_sucesso()

def abrir_janela_druglikeness(janela_principal):
    aba_atual = janela_principal.central_tabs.currentWidget()
    if not aba_atual or not hasattr(aba_atual, 'arvore_lateral'): 
        return
    
    ligantes_encontrados = extrair_ligantes_da_arvore(aba_atual.arvore_lateral)
    
    if ligantes_encontrados:
        filtros = [
            "Lipinski's Rule of 5 (Lipinski)", 
            "Veber Filter (Veber)", 
            "Ghose Filter (Ghose)",
            "Egan Rule (Egan)", 
            "Muegge Filter (Muegge)",
            "Pan Assay Interference Compounds (PAINS)", 
            "Quantitative Estimate of Drug-likeness (QED)"
        ]
        
        def callback_rdkit(ui_window):
            motor_rdkit_druglikeness(ui_window, aba_atual)
            
        janela = predictions_ui.JanelaPredicoes(
            ligantes=ligantes_encontrados,
            titulo="Drug-Likeness Evaluation",
            label_dir="Select Filters",
            label_todos="All Filters",
            texto_botao="Evaluate Drug-Likeness",
            lista_features=filtros,
            callback_calculo=callback_rdkit, 
            parent=janela_principal
        )
        janela.exec()
        
        if hasattr(janela, 'resultados_calculo') and janela.resultados_calculo:
            results.exibir_tabela_resultados(
                janela_principal, 
                "Drug-Likeness", 
                janela.resultados_calculo
            )