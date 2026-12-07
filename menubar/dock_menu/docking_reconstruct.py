import re
from rdkit import Chem
from rdkit.Chem import rdFMCS, rdMolAlign
from rdkit.Geometry import Point3D

AMINOACIDOS_FLEXIVEIS = {
    "ARG", "LYS", "MET", "GLU", "GLN", "LEU", "ILE", "VAL",
    "THR", "SER", "CYS", "TYR", "PHE", "TRP", "HIS", "ASP", "ASN"
}

def separar_linhas_pose(pdbqt_text, flex_res_set=None):
    """Separa átomos do ligante dos átomos de cadeias laterais flexíveis do receptor."""
    flex_set = set(flex_res_set or [])
    linhas_ligante = []
    linhas_flex = []
    tem_fantasma = False

    for linha in (pdbqt_text or "").splitlines():
        if not linha.startswith(("ATOM", "HETATM")):
            continue
        partes_fim = linha[66:].split()
        if partes_fim:
            ad_type = partes_fim[-1].upper()
            if "G" in ad_type or ad_type == "XX":
                tem_fantasma = True
                continue
            elem = ad_type
            if len(elem) > 1:
                if elem in ["CL", "BR", "FE", "ZN", "CA", "MG", "MN", "CU"]: elem = elem.capitalize()
                elif elem in ["OA", "OS"]: elem = "O"
                elif elem in ["NA", "NS", "NX"]: elem = "N"
                elif elem in ["SA"]: elem = "S"
                elif elem in ["HD", "HS"]: elem = "H"
                elif elem in ["C", "A"]: elem = "C"
                else: elem = elem[0]
            elif elem == "A": elem = "C"
            elem_formatado = f"{elem:>2}"
        else:
            nome_atomo = linha[12:16].strip()
            if "G" in nome_atomo:
                tem_fantasma = True
                continue
            elem = ''.join([c for c in nome_atomo if c.isalpha()][:1])
            elem_formatado = f"{elem:>2}"

        nova_linha = linha[:66].ljust(76) + elem_formatado + "  "
        cad = linha[21].strip() or "A"
        resi = linha[22:26].strip()
        resn = linha[17:20].strip().upper()
        tag = f"{cad}:{resi}"

        is_flex = False
        if flex_set:
            is_flex = (tag in flex_set) or (f":{resi}" in flex_set)
        else:
            is_flex = (resn in AMINOACIDOS_FLEXIVEIS)

        if is_flex:
            linhas_flex.append(nova_linha)
        else:
            linhas_ligante.append(nova_linha)

    if not linhas_ligante and linhas_flex:
        linhas_ligante = linhas_flex
        linhas_flex = []

    return linhas_ligante, linhas_flex, tem_fantasma

def atualizar_receptor_com_flex(receptor_payload, linhas_flex):
    """Atualiza as coordenadas das cadeias laterais flexíveis no PDBQT do receptor."""
    if not receptor_payload or not linhas_flex:
        return receptor_payload

    mapa_coords = {}
    for linha in linhas_flex:
        try:
            nome_at = linha[12:16].strip()
            cad = linha[21].strip() or "A"
            resi = linha[22:26].strip()
            x = float(linha[30:38])
            y = float(linha[38:46])
            z = float(linha[46:54])
            mapa_coords[(cad, resi, nome_at)] = (x, y, z)
        except ValueError:
            continue

    if not mapa_coords:
        return receptor_payload

    novas_linhas = []
    for linha in receptor_payload.splitlines():
        if linha.startswith(("ATOM", "HETATM")) and len(linha) >= 54:
            nome_at = linha[12:16].strip()
            cad = linha[21].strip() or "A"
            resi = linha[22:26].strip()
            chave = (cad, resi, nome_at)
            if chave in mapa_coords:
                x, y, z = mapa_coords[chave]
                coord_str = f"{x:8.3f}{y:8.3f}{z:8.3f}"
                linha = linha[:30] + coord_str + linha[54:]
        novas_linhas.append(linha)

    return "\n".join(novas_linhas) + "\n"

def vestir_mol_original(pdbqt_text, nome_pose, afinidade, rmsd, mol_gabarito=None, mol_referencia=None, flex_res_list=None):
    """Reconstrói a pose em SDF de alta fidelidade química utilizando o gabarito."""
    try:
        if isinstance(mol_gabarito, str):
            mol_gabarito = Chem.MolFromMolBlock(mol_gabarito)
        if isinstance(mol_referencia, str):
            mol_referencia = Chem.MolFromMolBlock(mol_referencia)

        linhas_ligante, linhas_flex, tem_fantasma = separar_linhas_pose(pdbqt_text, flex_res_list)
        pdb_block = "\n".join(linhas_ligante)
        pose_vina = Chem.MolFromPDBBlock(pdb_block, sanitize=False, removeHs=False)

        def fallback(motivo=""):
            msg = f"WARNING: Fallback triggered for pose '{nome_pose}'. Reason: {motivo}"
            if tem_fantasma or "Heavy atom mismatch" in motivo or "MCS failed" in motivo:
                msg += " | MOLPAS TIP: If this is a Macrocycle, check 'Keep Macrocycle rings rigid' in Ligand Preparation to avoid topological distortion."
            if pose_vina:
                pose_vina.SetProp("_Name", nome_pose)
                pose_vina.SetProp("Vina_Affinity", str(afinidade))
                pose_vina.SetProp("Vina_RMSD", str(rmsd))
                try:
                    bloco = Chem.MolToMolBlock(pose_vina, kekulize=False) + "$$$$\n"
                    return (bloco, None, msg, linhas_flex)
                except Exception:
                    pass
            return (None, None, msg, linhas_flex)

        if not pose_vina:
            return fallback("Failed to read Vina PDBBlock.")
        if not mol_gabarito:
            return fallback("Template not provided.")

        for atom in mol_gabarito.GetAtoms():
            atom.SetIntProp("Orig_Idx", atom.GetIdx())

        try:
            gabarito_heavy = Chem.RemoveHs(mol_gabarito)
        except Exception as e:
            return fallback(f"Template structurally corrupted when removing Hs: {e}")

        rw_pose = Chem.RWMol(pose_vina)
        indices_h = [atom.GetIdx() for atom in rw_pose.GetAtoms() if atom.GetAtomicNum() == 1]
        for idx in sorted(indices_h, reverse=True):
            rw_pose.RemoveAtom(idx)

        pose_heavy = rw_pose.GetMol()
        num_heavy_gab = gabarito_heavy.GetNumAtoms()
        num_heavy_pose = pose_heavy.GetNumAtoms()

        if num_heavy_gab != num_heavy_pose:
            return fallback(f"Heavy atom mismatch (Template: {num_heavy_gab}, Pose: {num_heavy_pose})")

        res = rdFMCS.FindMCS(
            [gabarito_heavy, pose_heavy],
            atomCompare=rdFMCS.AtomCompare.CompareElements,
            bondCompare=rdFMCS.BondCompare.CompareAny,
            timeout=5
        )

        if res.numAtoms != num_heavy_gab:
            return fallback(f"MCS failed (Match: {res.numAtoms} atoms, Expected: {num_heavy_gab})")

        mcs_query = Chem.MolFromSmarts(res.smartsString)
        match_gab = gabarito_heavy.GetSubstructMatch(mcs_query)
        match_pose = pose_heavy.GetSubstructMatch(mcs_query)
        mol_final = Chem.Mol(mol_gabarito)
        conf_final = mol_final.GetConformer()
        conf_pose = pose_heavy.GetConformer()

        for i in range(len(match_gab)):
            atom_heavy = gabarito_heavy.GetAtomWithIdx(match_gab[i])
            idx_real = atom_heavy.GetIntProp("Orig_Idx")
            coord_vina = conf_pose.GetAtomPosition(match_pose[i])
            conf_final.SetAtomPosition(idx_real, Point3D(coord_vina.x, coord_vina.y, coord_vina.z))

        avisos_extra = ""
        try:
            mol_final_heavy = Chem.RemoveHs(mol_final)
            mol_rebuilt = Chem.AddHs(mol_final_heavy, addCoords=True)
            conf_rebuilt = mol_rebuilt.GetConformer()
            usados = set()
            for atom in mol_final.GetAtoms():
                if atom.GetAtomicNum() == 1:
                    orig_heavy_idx = atom.GetNeighbors()[0].GetIntProp("Orig_Idx")
                    for atom_reb in mol_rebuilt.GetAtoms():
                        if atom_reb.GetAtomicNum() == 1 and atom_reb.GetIdx() not in usados:
                            reb_n = atom_reb.GetNeighbors()[0]
                            if reb_n.HasProp("Orig_Idx") and reb_n.GetIntProp("Orig_Idx") == orig_heavy_idx:
                                c_h = conf_rebuilt.GetAtomPosition(atom_reb.GetIdx())
                                conf_final.SetAtomPosition(atom.GetIdx(), Point3D(c_h.x, c_h.y, c_h.z))
                                usados.add(atom_reb.GetIdx())
                                break
        except Exception as e:
            avisos_extra += f"WARNING: Geometric failure rebuilding H's for {nome_pose}: {e} | "

        for atom in mol_final.GetAtoms():
            if atom.HasProp("Orig_Idx"):
                atom.ClearProp("Orig_Idx")

        mol_final.SetProp("_Name", nome_pose)
        mol_final.SetProp("Vina_Affinity", str(afinidade))
        mol_final.SetProp("Vina_RMSD", str(rmsd))

        true_rmsd = None
        if mol_referencia:
            try:
                ref_heavy = Chem.RemoveHs(mol_referencia)
                pose_heavy_calc = Chem.RemoveHs(mol_final)
                matches = ref_heavy.GetSubstructMatches(pose_heavy_calc, uniquify=False)
                if matches:
                    melhor_rmsd = float('inf')
                    for match in matches:
                        mapa_sim = list(enumerate(match))
                        rmsd_atual = rdMolAlign.CalcRMS(pose_heavy_calc, ref_heavy, map=[mapa_sim])
                        if rmsd_atual < melhor_rmsd:
                            melhor_rmsd = rmsd_atual
                    true_rmsd = melhor_rmsd
                    mol_final.SetProp("True_RMSD", f"{true_rmsd:.3f}")
            except Exception as e:
                avisos_extra += f"WARNING: Could not calculate True RMSD for {nome_pose}: {e} | "

        lista_cargas = []
        for atom in mol_final.GetAtoms():
            c = atom.GetProp("_TriposPartialCharge") if atom.HasProp("_TriposPartialCharge") else (
                atom.GetProp("_GasteigerCharge") if atom.HasProp("_GasteigerCharge") else "0.000"
            )
            lista_cargas.append(c)

        mol_final.SetProp("Partial_Charges", ",".join(lista_cargas))
        sdf_text = Chem.MolToMolBlock(mol_final)

        props_str = ""
        for prop in mol_final.GetPropNames():
            props_str += f">  <{prop}>\n{mol_final.GetProp(prop)}\n\n"

        return (sdf_text + props_str + "$$$$\n", true_rmsd, avisos_extra.strip(" | "), linhas_flex)

    except Exception as e:
        return (None, None, f"CRITICAL ERROR reconstructing via MCS for {nome_pose}: {e}", [])
