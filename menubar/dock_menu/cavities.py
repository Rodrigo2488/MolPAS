from copy import copy
from PyQt6.QtWidgets import QMessageBox
from menubar.dock_menu.cavities_ui import JanelaDetectCavities
from viewer.view import Simple3DViewer
from viewer.workspace_utils import extrair_ligantes_da_arvore


METAIS_PDB = {"FE", "ZN", "MG", "MN", "CU", "NI", "CO", "CD", "CL", "BR", "NA", "K", "CA"}
TIPO_AD_MAP = {
    'C': 'C', 'A': 'C',
    'N': 'N', 'NA': 'N', 'NS': 'N',
    'O': 'O', 'OA': 'O', 'OS': 'O',
    'S': 'S', 'SA': 'S',
    'P': 'P', 'F': 'F', 'CL': 'CL', 'BR': 'BR', 'I': 'I',
    'H': 'H', 'HD': 'H', 'HS': 'H',
    'MG': 'MG', 'ZN': 'ZN', 'FE': 'FE', 'MN': 'MN', 'CU': 'CU',
    'CD': 'CD', 'NI': 'NI'
}


def limpar_aguas_pdb(conteudo_texto, is_prepared=False):
    linhas_limpas = []
    for linha in conteudo_texto.splitlines():
        if linha.startswith(("ATOM", "HETATM")):
            resn = linha[17:20].strip().upper()
            if resn in ['HOH', 'WAT', 'DOD', 'H2O']:
                continue

            if is_prepared and len(linha) >= 54:
                tipo_ad = linha[77:79].strip().upper() if len(linha) >= 79 else ""
                nome_atomo = linha[12:16].strip().upper()

                if resn in METAIS_PDB:
                    elem = resn[:2]
                elif tipo_ad in TIPO_AD_MAP:
                    elem = TIPO_AD_MAP[tipo_ad]
                elif nome_atomo in METAIS_PDB:
                    elem = nome_atomo[:2]
                else:
                    letras = [c for c in nome_atomo if c.isalpha()]
                    elem = letras[0] if letras and letras[0] in ["C", "N", "O", "S", "P", "H"] else "C"

                if nome_atomo == "CA" and resn not in METAIS_PDB:
                    elem = "C"

                if elem == "H":
                    continue

                prefixo = "HETATM" if linha.startswith("HETATM") else "ATOM  "
                base = prefixo + linha[6:54]
                linha = f"{base:<54}  1.00  0.00          {elem:>2}  "

        linhas_limpas.append(linha)
    return "\n".join(linhas_limpas)


def extrair_ligantes_pdb(conteudo_texto):
    """Extrai os ligantes co-cristalizados (ignorando águas)."""
    ligantes_unicos = set()
    for linha in conteudo_texto.splitlines():
        if linha.startswith("HETATM") and len(linha) >= 26:
            resn = linha[17:20].strip()
            chain = linha[21:22].strip() or "A"
            resi = linha[22:26].strip()
            if resn not in ['HOH', 'WAT', 'DOD', 'H2O', '']:
                ligantes_unicos.add(f"{resn} {chain}:{resi}")
    return sorted(list(ligantes_unicos))


def obter_ligantes_workspace(aba_atual):
    """Obtém ligantes co-cristalizados reais preservados no Workspace."""
    ligantes = []
    if hasattr(aba_atual, 'arvore_lateral'):
        for lig in extrair_ligantes_da_arvore(aba_atual.arvore_lateral):
            if lig not in ligantes:
                ligantes.append(lig)

    if not ligantes and hasattr(aba_atual, 'registros'):
        for reg in aba_atual.registros:
            if not getattr(reg, 'is_receptor_prepared', False):
                if getattr(reg, 'formato', '') in ['pdb', 'pdbqt']:
                    for lig in extrair_ligantes_pdb(reg.conteudo):
                        if lig not in ligantes:
                            ligantes.append(lig)
                elif getattr(reg, 'formato', '') in ['sdf', 'mol', 'mol2']:
                    if reg.nome not in ligantes:
                        ligantes.append(reg.nome)
    return ligantes


def obter_cofatores_workspace(aba_atual):
    """
    Retorna o conjunto de chaves dos cofatores estritamente se existir a pasta 'Cofactors' no Workspace.
    Se a pasta 'Cofactors' não existir, retorna conjunto vazio set().
    """
    cofatores = set()
    if not aba_atual or not hasattr(aba_atual, 'arvore_lateral'):
        return cofatores

    arvore = aba_atual.arvore_lateral
    for i in range(arvore.topLevelItemCount()):
        item_raiz = arvore.topLevelItem(i)
        if item_raiz.text(0) == "Cofactors":
            for j in range(item_raiz.childCount()):
                filho = item_raiz.child(j)
                texto = filho.text(0).strip()
                partes = texto.split()
                if len(partes) >= 2:
                    resn = partes[0]
                    ref = partes[1].replace("_Prep", "")
                    chain, resi = ref.split(":", 1) if ":" in ref else ("A", ref)
                    cofatores.add(f"{chain}_{resi}")
                    cofatores.add(f"_{resi}")
                    cofatores.add(f"{resn}_{resi}")
                elif len(partes) == 1:
                    cofatores.add(partes[0])
            break
    return cofatores


def iniciar_deteccao_cavidades(window):
    aba_atual = window.central_tabs.currentWidget()
    if not aba_atual or not hasattr(aba_atual, 'registros'):
        QMessageBox.warning(window, "Error", "No workspace active.")
        return

    registros = aba_atual.registros
    formatos_proteina = ['pdb', 'pdbqt', 'cif', 'mmcif']
    proteinas = [r for r in registros if r.formato in formatos_proteina]

    if not proteinas:
        QMessageBox.warning(window, "Error", "No protein found to detect cavities.")
        return

    proteina_original = None
    for p in proteinas:
        if getattr(p, 'is_receptor_prepared', False) is True:
            proteina_original = p
            break

    if proteina_original is None:
        proteina_original = proteinas[0]

    proteina_limpa = copy(proteina_original)
    is_prepared = getattr(proteina_original, 'is_receptor_prepared', False)

    if proteina_limpa.formato in ['pdb', 'pdbqt']:
        proteina_limpa.conteudo = limpar_aguas_pdb(proteina_original.conteudo, is_prepared)

    # Extrai ligantes do Workspace para o Targeted Docking
    ligantes_referencia = obter_ligantes_workspace(aba_atual)

    # Extrai estritamente os cofatores presentes na pasta Cofactors do Workspace (se existir)
    cofatores_workspace = obter_cofatores_workspace(aba_atual)

    janela = JanelaDetectCavities(proteina_limpa, ligantes_referencia, cofatores=cofatores_workspace, parent=window)

    viewer_3d = Simple3DViewer()
    viewer_3d.carregar_moleculas([proteina_limpa])
    viewer_3d.page().runJavaScript("""
        setTimeout(() => {
            visualizador.setStyle({}, {cartoon: {color: 'spectrum'}});
            visualizador.setStyle({hetflag: true}, {stick: {radius: 0.25, colorscheme: 'greenCarbon'}});
            visualizador.setStyle({invert: true, resn: ['ALA','ARG','ASN','ASP','CYS','GLN','GLU','GLY','HIS','ILE','LEU','LYS','MET','PHE','PRO','SER','THR','TRP','TYR','VAL','MSE','SEC','PYL']}, {stick: {radius: 0.25, colorscheme: 'greenCarbon'}});
            visualizador.render();
        }, 200);
    """)

    janela.set_3d_viewer(viewer_3d)
    janela.exec()
