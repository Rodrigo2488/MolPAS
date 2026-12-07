import math
from rdkit import Chem
from rdkit.Chem import (AddHs, AllChem)
from meeko import MoleculePreparation
from menubar.dock_menu.ligand_repair import reparar_ligante


def _gerar_pdbqt_rigido_direto(linhas_cof):
    linhas_pdbqt = []
    metais = {"FE", "ZN", "MG", "MN", "CU", "CO", "NI", "CA", "CD", "MO", "NA", "K"}
    for l in linhas_cof:
        if (l.startswith("ATOM") or l.startswith("HETATM")) and len(l) >= 54:
            nome_at = l[12:16].strip().upper()
            resn = l[17:20].strip().upper()
            if nome_at in metais or resn in metais:
                tipo_ad = nome_at[:2]
            else:
                letras = [c for c in nome_at if c.isalpha()]
                primeira = letras[0] if letras else "C"
                tipo_ad = "C" if primeira == "C" else ("NA" if primeira == "N" else ("OA" if primeira == "O" else ("P" if primeira == "P" else ("SA" if primeira == "S" else primeira))))
            base = "HETATM" + l[6:54]
            linhas_pdbqt.append(f"{base:<54}  1.00  0.00    0.000 {tipo_ad:<2}")
    return "\n".join(linhas_pdbqt)


def processar_cofatores_pdbqt(grupos_cofatores, sinal_log=None):
    blocos_cofatores_pdbqt = []

    def _log(msg, cor="black"):
        if sinal_log:
            sinal_log.emit(msg, cor)

    metais_transicao = {"FE", "ZN", "MG", "MN", "CU", "CO", "NI", "CA", "CD", "MO"}

    for (chain, nome_res, res_seq), linhas_cof in grupos_cofatores.items():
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

            # Proteção para metais onde Gasteiger falha (NaN/inf)
            for atom in mol_cofator_h.GetAtoms():
                simb = atom.GetSymbol().upper()
                carga_val = 0.0
                if atom.HasProp('_GasteigerCharge'):
                    try:
                        val = float(atom.GetProp('_GasteigerCharge'))
                        if not (math.isnan(val) or math.isinf(val)):
                            carga_val = val
                        elif simb in metais_transicao:
                            carga_val = float(atom.GetFormalCharge())
                    except Exception:
                        if simb in metais_transicao:
                            carga_val = float(atom.GetFormalCharge())
                elif simb in metais_transicao:
                    carga_val = float(atom.GetFormalCharge())
                atom.SetDoubleProp('_GasteigerCharge', carga_val)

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
                if l.startswith("ATOM") or l.startswith("HETATM")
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
                    menor_dist = float('inf')
                    idx_mais_prox = 999999
                    for idx, (xr, yr, zr) in enumerate(coords_rdkit):
                        dist = math.sqrt((x - xr)**2 + (y - yr)**2 + (z - zr)**2)
                        if dist < menor_dist:
                            menor_dist = dist
                            idx_mais_prox = idx
                    if menor_dist > 0.1:
                        return 999999
                    return idx_mais_prox
                except (ValueError, IndexError):
                    return 999999

            linhas_rigidas.sort(key=indice_original)
            blocos_cofatores_pdbqt.append("\n".join(linhas_rigidas))
            _log(f" + Cofactor {nome_res} ({chain}:{res_seq}) protonated and rigidified.", "#000000")

        except Exception as e:
            _log(f" ! Flexible parametrization skipped for {nome_res} ({chain}:{res_seq}): {e}", "#d84315")
            _log(f" + Preserving rigid coordinates for cofactor {nome_res}...", "#1e5aab")
            pdbqt_fb = _gerar_pdbqt_rigido_direto(linhas_cof)
            if pdbqt_fb:
                blocos_cofatores_pdbqt.append(pdbqt_fb)
                _log(f" + Cofactor {nome_res} ({chain}:{res_seq}) integrated into receptor.", "#388e3c")
            else:
                _log(" ! Proceeding without this cofactor to prevent Vina crash.", "#d32f2f")

    return "\n".join(blocos_cofatores_pdbqt)
