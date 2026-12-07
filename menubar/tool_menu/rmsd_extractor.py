from PyQt6.QtCore import Qt
from typing import (List, Set)
from dataclasses import dataclass

FORMATOS_LIGANTE = {'pdb', 'sdf', 'mol', 'mol2'}

@dataclass
class ItemEstrutura:
    label: str
    nome: str
    conteudo: str
    formato: str
    origem: str


def _extrair_bloco_pdb_ligante(conteudo_pdb: str, nome_filho: str) -> str:
    """Extrai os átomos de um ligante específico de um arquivo PDB/PDBQT/CIF.
    
    Aplica filtros rigorosos:
      - Aceita tanto HETATM quanto ATOM para o resíduo alvo.
      - Descarta confôrmeros alternativos secundários (altLoc != ' ' e != 'A'), evitando duplicação atômica.
      - Preserva os registros CONECT dos átomos do ligante para reconstrução precisa da topologia.
    """
    partes = nome_filho.split()
    resn_alvo = partes[0] if len(partes) > 0 else ""
    cadeia_alvo = ""
    resi_alvo = ""
    if len(partes) > 1 and ":" in partes[1]:
        c_r = partes[1].split(":")
        cadeia_alvo = c_r[0]
        resi_alvo = c_r[1]

    linhas_ligante = []
    seriais_ligante: Set[int] = set()
    linhas_conect = []

    for linha in conteudo_pdb.splitlines():
        if linha.startswith(("HETATM", "ATOM")) and len(linha) >= 26:
            resn = linha[17:20].strip()
            cadeia = linha[21].strip() or "A"
            resi = linha[22:26].strip()

            if resn in ["HOH", "WAT"]:
                continue
            if resn_alvo and resn != resn_alvo:
                continue
            if cadeia_alvo and cadeia != cadeia_alvo:
                continue
            if resi_alvo and resi != resi_alvo:
                continue

            # Filtro altLoc (coluna 17 do PDB, índice 16)
            altloc = linha[16] if len(linha) > 16 else " "
            if altloc not in (" ", "A", "1"):
                continue

            try:
                serial = int(linha[6:11].strip())
                seriais_ligante.add(serial)
            except ValueError:
                pass

            linhas_ligante.append(linha)

        elif linha.startswith("CONECT") and len(linha) >= 11:
            try:
                serial_origem = int(linha[6:11].strip())
                if serial_origem in seriais_ligante:
                    linhas_conect.append(linha)
            except ValueError:
                pass

    if linhas_ligante:
        linhas_totais = linhas_ligante + linhas_conect
        linhas_totais.append("END")
        return "\n".join(linhas_totais)
    return ""


def coletar_estruturas_workspace(window) -> List[ItemEstrutura]:
    """Varre todas as abas abertas no workspace do MolPAS em busca de ligantes calculáveis."""
    estruturas: List[ItemEstrutura] = []

    if not hasattr(window, 'central_tabs') or window.central_tabs.count() == 0:
        return estruturas

    formatos_ligante_puro = {'pdb', 'sdf', 'mol', 'mol2'}

    for idx in range(window.central_tabs.count()):
        aba = window.central_tabs.widget(idx)
        titulo_aba = window.central_tabs.tabText(idx)

        # 1. Ligantes organizados na árvore lateral
        if hasattr(aba, 'arvore_lateral') and aba.arvore_lateral:
            arvore = aba.arvore_lateral
            registros = getattr(aba, 'registros', [])

            for i in range(arvore.topLevelItemCount()):
                item_raiz = arvore.topLevelItem(i)
                if item_raiz.text(0) == "Ligands":
                    for j in range(item_raiz.childCount()):
                        filho = item_raiz.child(j)
                        nome_filho = filho.text(0)
                        dado = filho.data(0, Qt.ItemDataRole.UserRole)
                        idx_modelo = dado.get('model', 0) if isinstance(dado, dict) else (dado if isinstance(dado, int) else 0)

                        if 0 <= idx_modelo < len(registros):
                            reg = registros[idx_modelo]
                            fmt = getattr(reg, 'formato', '').lower()

                            if fmt in ['pdb', 'pdbqt', 'cif', 'mmcif']:
                                conteudo_lig = _extrair_bloco_pdb_ligante(reg.conteudo, nome_filho)
                                if conteudo_lig:
                                    estruturas.append(ItemEstrutura(
                                        label=f"[{titulo_aba}] Ligand {nome_filho} (PDB)",
                                        nome=nome_filho,
                                        conteudo=conteudo_lig,
                                        formato="pdb",
                                        origem="complex_hetatm"
                                    ))
                            elif fmt in formatos_ligante_puro:
                                estruturas.append(ItemEstrutura(
                                    label=f"[{titulo_aba}] {nome_filho} ({fmt.upper()})",
                                    nome=getattr(reg, 'nome', nome_filho),
                                    conteudo=reg.conteudo,
                                    formato=fmt,
                                    origem="workspace_ligand"
                                ))

        # 2. Registros diretos na aba (ex: abas de visualização direta de ligante)
        elif hasattr(aba, 'registros') and aba.registros:
            for reg in aba.registros:
                fmt = getattr(reg, 'formato', '').lower()
                if fmt in formatos_ligante_puro and getattr(reg, 'conteudo', ''):
                    estruturas.append(ItemEstrutura(
                        label=f"[{titulo_aba}] {reg.nome} ({fmt.upper()})",
                        nome=reg.nome,
                        conteudo=reg.conteudo,
                        formato=fmt,
                        origem="workspace_direct"
                    ))

        # 3. Poses geradas no construtor de complexos (Build Complex)
        elif hasattr(aba, 'ligantes_atuais') and aba.ligantes_atuais:
            for lig in aba.ligantes_atuais:
                fmt = lig.get('formato', 'sdf').lower()
                if fmt in formatos_ligante_puro:
                    nome = lig.get('nome', 'Pose')
                    estruturas.append(ItemEstrutura(
                        label=f"[{titulo_aba}] {nome} ({fmt.upper()})",
                        nome=nome,
                        conteudo=lig.get('conteudo', ''),
                        formato=fmt,
                        origem="build_complex"
                    ))

    return estruturas
