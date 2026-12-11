import math
from rdkit import Chem
from rdkit.Chem import AllChem
from meeko import MoleculePreparation
from menubar.dock_menu.ligand_repair import reparar_ligante

TIPOS_AD_ELEMENTO = {
    "ZN": "Zn", "MG": "Mg", "CA": "Ca", "FE": "Fe", "MN": "Mn",
    "CU": "Cu", "CO": "Co", "NI": "Ni", "CD": "Cd", "NA": "Na",
    "K": "K", "CL": "Cl", "BR": "Br", "F": "F", "I": "I",
    "C": "C", "N": "NA", "O": "OA", "S": "SA", "P": "P", "H": "HD",
}

CARGAS_PADRAO_RES = {
    "ZN": 2.0, "MG": 2.0, "CA": 2.0, "MN": 2.0, "FE2": 2.0,
    "CU": 2.0, "CO": 2.0, "NI": 2.0, "CD": 2.0,
    "FE": 3.0, "FE3": 3.0,
    "NA": 1.0, "K": 1.0, "CU1": 1.0,
    "CL": -1.0, "BR": -1.0, "F": -1.0, "IOD": -1.0, "I": -1.0,
    "OH": -1.0, "OHE": -1.0, "HO": -1.0,
}

METAIS_RES = {"FE", "FE2", "FE3", "ZN", "MG", "MN", "CU", "CU1", "CO", "NI", "CA", "CD", "NA", "K"}

# Identifica o simbolo quimico real de uma linha ATOM/HETATM do PDB
def _extrair_elemento_pdb(linha):
    resn = linha[17:20].strip().upper()
    nome_at = linha[12:16].strip().upper()
    elem_col = linha[76:78].strip().upper() if len(linha) >= 78 else ""

    if elem_col and elem_col.isalpha() and elem_col in TIPOS_AD_ELEMENTO:
        if elem_col == "CA" and resn not in METAIS_RES:
            return "C"
        return elem_col

    res_limpo = "".join(c for c in resn if c.isalpha())
    if res_limpo in METAIS_RES or res_limpo in ("CL", "BR", "IOD"):
        return "I" if res_limpo == "IOD" else res_limpo[:2]

    letras = "".join(c for c in nome_at if c.isalpha())
    if not letras:
        return "C"
    if letras[:2] in ("ZN", "MG", "FE", "MN", "CU", "CO", "NI", "CD", "NA", "CL", "BR"):
        return letras[:2]
    if letras[:2] == "CA" and resn == "CA":
        return "CA"
    return letras[0]

# Le carga formal explicita nas colunas 79-80 do PDB (ex: 2+, 1-, +2)
def _ler_carga_pdb(linha):
    if len(linha) < 80:
        return None
    campo = linha[78:80].strip()
    if not campo:
        return None
    try:
        if campo.endswith(("+", "-")):
            sinal = 1.0 if campo[-1] == "+" else -1.0
            mag = float(campo[:-1]) if campo[:-1] else 1.0
            return sinal * mag
        return float(campo)
    except ValueError:
        return None

# Conta atomos pesados (nao-hidrogenio) em um bloco de linhas PDB
def _contar_atomos_pesados(linhas_cof):
    total = 0
    for l in linhas_cof:
        if l.startswith(("ATOM", "HETATM")) and len(l) >= 54:
            if _extrair_elemento_pdb(l) != "H":
                total += 1
    return total

# Gera linhas PDBQT rigidas sem adicionar hidrogenios artificiais
def _gerar_pdbqt_rigido_direto(linhas_cof, nome_res=""):
    atomos = [l for l in linhas_cof if l.startswith(("ATOM", "HETATM")) and len(l) >= 54]
    if not atomos:
        return ""

    res_key = (nome_res or atomos[0][17:20]).strip().upper()
    n_pesados = sum(1 for l in atomos if _extrair_elemento_pdb(l) != "H")
    linhas_pdbqt = []

    for l in atomos:
        elem = _extrair_elemento_pdb(l)
        tipo_ad = TIPOS_AD_ELEMENTO.get(elem, "C")
        carga = _ler_carga_pdb(l)
        if carga is None:
            if n_pesados == 1 and elem != "H":
                carga = CARGAS_PADRAO_RES.get(res_key, CARGAS_PADRAO_RES.get(elem, 0.0))
            else:
                carga = 0.0
        base = "HETATM" + l[6:54]
        linhas_pdbqt.append(f"{base:<54}  1.00  0.00{carga:>10.3f} {tipo_ad:<2}")
    return "\n".join(linhas_pdbqt)

def processar_cofatores_pdbqt(grupos_cofatores, sinal_log=None):
    blocos_cofatores_pdbqt = []

    def _log(msg, cor="black"):
        if sinal_log:
            sinal_log.emit(msg, cor)

    metais_transicao = {"FE", "ZN", "MG", "MN", "CU", "CO", "NI", "CA", "CD", "MO"}

    for (chain, nome_res, res_seq), linhas_cof in grupos_cofatores.items():
        # Especies monoatomicas e diatomicas preservam coordenadas exatas sem AddHs
        if _contar_atomos_pesados(linhas_cof) <= 2:
            pdbqt_curto = _gerar_pdbqt_rigido_direto(linhas_cof, nome_res=nome_res)
            if pdbqt_curto:
                blocos_cofatores_pdbqt.append(pdbqt_curto)
                _log(f" + Cofactor {nome_res} ({chain}:{res_seq}) preserved rigidly without artificial hydrogens.", "#388e3c")
            continue

        cofator_str = "\n".join(linhas_cof)
        try:
            mol_cofator = Chem.MolFromPDBBlock(cofator_str, sanitize=False)
            if not mol_cofator:
                raise ValueError("Could not parse cofactor block in RDKit")

            mol_reparada, sucesso_reparo = reparar_ligante(mol_cofator, nome_residuo=nome_res)
            if sucesso_reparo:
                mol_cofator = mol_reparada
                _log(f" + Topology repaired for cofactor {nome_res} ({chain}:{res_seq}).", "#000000")

            mol_cofator.UpdatePropertyCache(strict=False)
            Chem.SanitizeMol(mol_cofator, catchErrors=True)
            mol_cofator_h = Chem.AddHs(mol_cofator, addCoords=True)
            h_counter = 1

            for atom in mol_cofator_h.GetAtoms():
                if atom.GetAtomicNum() == 1 and not atom.GetPDBResidueInfo():
                    vizinhos = atom.GetNeighbors()
                    if vizinhos:
                        pai_info = vizinhos[0].GetPDBResidueInfo()
                        if pai_info:
                            h_info = Chem.AtomPDBResidueInfo()
                            h_info.SetResidueName(pai_info.GetResidueName())
                            h_info.SetResidueNumber(pai_info.GetResidueNumber())
                            h_info.SetChainId(pai_info.GetChainId())
                            h_info.SetIsHeteroAtom(pai_info.GetIsHeteroAtom())
                            nome_h = f" H{h_counter:<2}" if h_counter < 100 else f"H{h_counter:<3}"
                            h_info.SetName(nome_h[:4])
                            atom.SetPDBResidueInfo(h_info)
                            h_counter += 1

            try:
                AllChem.ComputeGasteigerCharges(mol_cofator_h)
            except Exception:
                pass

            # Protecao para metais onde Gasteiger falha (NaN/inf)
            for atom in mol_cofator_h.GetAtoms():
                simb = atom.GetSymbol().upper()
                carga_val = 0.0
                if atom.HasProp("_GasteigerCharge"):
                    try:
                        val = float(atom.GetProp("_GasteigerCharge"))
                        if not (math.isnan(val) or math.isinf(val)):
                            carga_val = val
                        elif simb in metais_transicao:
                            carga_val = float(atom.GetFormalCharge())
                    except Exception:
                        if simb in metais_transicao:
                            carga_val = float(atom.GetFormalCharge())
                elif simb in metais_transicao:
                    carga_val = float(atom.GetFormalCharge())
                atom.SetDoubleProp("_GasteigerCharge", carga_val)

            prep = MoleculePreparation()
            preparations = prep.prepare(mol_cofator_h)

            if isinstance(preparations, list) and len(preparations) > 0:
                from meeko import PDBQTWriterLegacy
                setup = preparations[0]
                cofator_raw_pdbqt, is_ok, err_msg = PDBQTWriterLegacy.write_string(setup)
                if not is_ok:
                    raise RuntimeError(f"Meeko formatting error: {err_msg}")
            else:
                cofator_raw_pdbqt = prep.write_pdbqt_string()

            linhas_rigidas = [
                l for l in cofator_raw_pdbqt.splitlines()
                if l.startswith(("ATOM", "HETATM"))
            ]

            conf = mol_cofator_h.GetConformer()
            coords_rdkit = [
                (conf.GetAtomPosition(i).x, conf.GetAtomPosition(i).y, conf.GetAtomPosition(i).z)
                for i in range(mol_cofator_h.GetNumAtoms())
            ]

            def indice_original(linha_pdbqt):
                try:
                    x = float(linha_pdbqt[30:38])
                    y = float(linha_pdbqt[38:46])
                    z = float(linha_pdbqt[46:54])
                    menor_dist = float("inf")
                    idx_mais_prox = 999999
                    for idx, (xr, yr, zr) in enumerate(coords_rdkit):
                        dist = math.sqrt((x - xr) ** 2 + (y - yr) ** 2 + (z - zr) ** 2)
                        if dist < menor_dist:
                            menor_dist = dist
                            idx_mais_prox = idx
                    return idx_mais_prox if menor_dist <= 0.1 else 999999
                except (ValueError, IndexError):
                    return 999999

            linhas_rigidas.sort(key=indice_original)
            blocos_cofatores_pdbqt.append("\n".join(linhas_rigidas))
            _log(f" + Cofactor {nome_res} ({chain}:{res_seq}) protonated and rigidified.", "#000000")

        except Exception as e:
            _log(f" ! Flexible parametrization skipped for {nome_res} ({chain}:{res_seq}): {e}", "#d84315")
            _log(f" + Preserving rigid coordinates for cofactor {nome_res}...", "#1e5aab")
            pdbqt_fb = _gerar_pdbqt_rigido_direto(linhas_cof, nome_res=nome_res)
            if pdbqt_fb:
                blocos_cofatores_pdbqt.append(pdbqt_fb)
                _log(f" + Cofactor {nome_res} ({chain}:{res_seq}) integrated into receptor.", "#388e3c")
            else:
                _log(" ! Proceeding without this cofactor to prevent Vina crash.", "#d32f2f")

    return "\n".join(blocos_cofatores_pdbqt)
