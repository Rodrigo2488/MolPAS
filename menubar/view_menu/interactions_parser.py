import json
import os

SOLVENTES_TAMPOES = {
    "HOH", "WAT", "H2O", "TIP", "TIP3", "SOL", "SO4", "PO4", "GOL", "GLY",
    "EDO", "PEG", "PG4", "1PE", "DMS", "DMSO", "ACT", "ACY", "FMT", "TRS",
    "BME", "MPD", "CIT", "MES", "HEP", "AZI", "NO3", "CL", "NA", "K"
}

METAIS = {"ZN", "MG", "CA", "MN", "FE", "CU", "CO", "NI", "CD", "MO"}

COFATORES = {"HEM", "HEC", "FAD", "FMN", "NAD", "NAP", "NDP", "PLP", "SAM", "SAH", "COA"}

TIPO_MAP = {
    "HBDonor": ("Conventional H-Bond", "#00C853"),
    "HBAcceptor": ("Conventional H-Bond", "#00C853"),
    "CarbonHBond": ("Carbon H-Bond", "#00E5FF"),
    "PiStacking": ("Pi-Pi Stacked", "#8E24AA"),
    "PiStacking_T": ("Pi-Pi T-Shaped", "#6A1B9A"),
    "PiCation": ("Pi-Cation", "#00BCD4"),
    "CationPi": ("Pi-Cation", "#00BCD4"),
    "PiAlkyl": ("Pi-Alkyl", "#EC407A"),
    "Alkyl": ("Alkyl", "#FF96CB"),
    "Hydrophobic": ("Alkyl", "#FF69B4"),
    "PiSigma": ("Pi-Sigma", "#BA68C8"),
    "PiSulfur": ("Pi-Sulfur", "#FF9800"),
    "MetalCoord": ("Metal Coord", "#606060"),
    "MetalDonor": ("Metal Coord", "#606060"),
    "MetalAcceptor": ("Metal Coord", "#606060"),
    "SaltBridge": ("Salt Bridge", "#304FFE"),
    "Cationic": ("Salt Bridge", "#304FFE"),
    "Anionic": ("Salt Bridge", "#304FFE"),
    "HalogenDonor": ("Halogen Bond", "#00BFA5"),
    "HalogenAcceptor": ("Halogen Bond", "#00BFA5"),
    "Unfavorable": ("Unfavorable Bump", "#FF0000"),
}

def obter_aba_atual(window):
    if not hasattr(window, 'central_tabs') or window.central_tabs.count() == 0:
        return None
    return window.central_tabs.currentWidget()

def extrair_texto_pdb_da_aba(aba):
    """Extrai e unifica as estruturas da aba atual (PDB único ou misto PDB+SDF)."""
    registros = []
    if hasattr(aba, 'arvore_lateral') and hasattr(aba.arvore_lateral, 'registros'):
        registros = aba.arvore_lateral.registros
    elif hasattr(aba, 'registros'):
        registros = aba.registros
    elif hasattr(aba, 'moleculas'):
        registros = aba.moleculas

    if not registros:
        return None, None

    if len(registros) == 1 and registros[0].formato in ['pdb', 'pdbqt']:
        return registros[0].conteudo, registros[0].nome

    linhas_finais, nomes = [], []
    try:
        from rdkit import Chem
    except ImportError:
        Chem = None

    for reg in registros:
        fmt = getattr(reg, 'formato', '').lower()
        conteudo = getattr(reg, 'conteudo', '')
        nomes.append(getattr(reg, 'nome', 'Molecule'))

        if not conteudo:
            continue

        if fmt in ['pdb', 'pdbqt']:
            for linha in conteudo.splitlines():
                if linha.startswith(("ATOM", "HETATM", "CONECT")):
                    linhas_finais.append(linha)
        elif fmt in ['sdf', 'mol', 'mol2'] and Chem is not None:
            try:
                mol = Chem.MolFromMolBlock(conteudo, removeHs=False) if fmt in ['sdf', 'mol'] else Chem.MolFromMol2Block(conteudo, removeHs=False)
                if mol is None:
                    mol = Chem.MolFromMolBlock(conteudo, sanitize=False, removeHs=False) if fmt in ['sdf', 'mol'] else Chem.MolFromMol2Block(conteudo, sanitize=False, removeHs=False)
                if mol is not None:
                    for l in Chem.MolToPDBBlock(mol).splitlines():
                        if l.startswith("HETATM") and len(l) >= 20:
                            l = l[:17] + "LIG" + l[20:]
                        if l.startswith(("ATOM", "HETATM", "CONECT")):
                            linhas_finais.append(l)
            except Exception:
                pass

    if not linhas_finais:
        for reg in registros:
            if getattr(reg, 'formato', '').lower() in ['pdb', 'pdbqt']:
                return reg.conteudo, reg.nome
        return None, None

    linhas_finais.append("END")
    nome_comp = "_".join(nomes[:2]) if len(nomes) > 1 else nomes[0]
    return "\n".join(linhas_finais), nome_comp
