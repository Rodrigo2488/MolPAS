import numpy as np
from menubar.view_menu.interactions_parser import (
    obter_aba_atual,
    extrair_texto_pdb_da_aba,
    SOLVENTES_TAMPOES,
    METAIS,
    COFATORES,
    TIPO_MAP
)

def calcular_interacoes(caminho_pdb_fisico):
    """Motor Científico de Interações Moleculares."""
    import warnings
    warnings.filterwarnings("ignore")
    import MDAnalysis as mda
    from MDAnalysis.analysis.distances import distance_array
    import prolif as plf

    u = mda.Universe(caminho_pdb_fisico)
    if not hasattr(u.atoms, "elements") or any(e is None or e == "" for e in u.atoms.elements):
        try:
            u.guess_TopologyAttrs(to_guess=["elements"])
        except Exception:
            pass

    candidatos_res, candidatos_cofatores = [], []
    for res in u.residues:
        nome_res = res.resname.strip().upper()
        if nome_res in SOLVENTES_TAMPOES or nome_res in METAIS:
            continue
        eh_prot = getattr(res, 'is_protein', lambda: False)() or nome_res in {
            "ALA", "ARG", "ASN", "ASP", "CYS", "GLU", "GLN", "GLY", "HIS",
            "ILE", "LEU", "LYS", "MET", "PHE", "PRO", "SER", "THR", "TRP", "TYR", "VAL"
        }
        if not eh_prot:
            n_pesados = len(res.atoms.select_atoms("not element H"))
            if n_pesados >= 4:
                (candidatos_cofatores if nome_res in COFATORES else candidatos_res).append((res, n_pesados))

    if not candidatos_res and candidatos_cofatores:
        candidatos_res = candidatos_cofatores
    if not candidatos_res:
        for res in u.residues:
            nr = res.resname.strip().upper()
            if nr not in SOLVENTES_TAMPOES and nr not in METAIS:
                np_count = len(res.atoms.select_atoms("not element H"))
                if np_count >= 1:
                    candidatos_res.append((res, np_count))

    if not candidatos_res:
        raise ValueError("No valid organic ligand found in structure (solvents and buffers excluded).")

    candidatos_res.sort(key=lambda x: x[1], reverse=True)
    lig_res = candidatos_res[0][0]
    lig_atoms = lig_res.atoms
    lig_resname = lig_res.resname.strip()

    metais_q, cof_q = " ".join(METAIS), " ".join(COFATORES)
    pocket_sel = f"byres ((protein or resname {metais_q} or element {metais_q} or resname {cof_q}) and around 6.5 group lig)"
    pocket_atoms = u.select_atoms(pocket_sel, lig=lig_atoms)
    if len(pocket_atoms) == 0:
        pocket_atoms = u.select_atoms("byres (around 6.5 group lig)", lig=lig_atoms)
    if len(pocket_atoms) == 0:
        raise ValueError("No binding pocket residues found near the ligand.")

    interacoes = []
    vistos = set()

    # 1. ProLIF Primário
    try:
        prot_m = plf.Molecule.from_mda(pocket_atoms, force=True, inferrer=None)
        lig_m = plf.Molecule.from_mda(lig_atoms, force=True, inferrer=None)
        fp = plf.Fingerprint()
        fp.run_from_iterable([lig_m], prot_m, n_jobs=1)
        if fp.ifp and len(fp.ifp) > 0:
            for (_, p_id), int_dict in fp.ifp[0].items():
                resn, resi = str(p_id.name), int(p_id.number)
                chain = str(p_id.chain) if p_id.chain else "A"
                for i_type, meta_tup in int_dict.items():
                    if i_type == "VdWContact":
                        continue
                    nome_tipo, cor = TIPO_MAP.get(i_type, (i_type, "#BA68C8"))
                    for m in meta_tup:
                        l_idx = m.get("indices", {}).get("ligand", ())
                        p_idx = m.get("indices", {}).get("protein", ())
                        if not l_idx or not p_idx:
                            continue
                        p1 = lig_m.xyz[list(l_idx)].mean(axis=0).tolist() if len(l_idx) > 2 else lig_m.xyz[l_idx[0]].tolist()
                        p2 = prot_m.xyz[list(p_idx)].mean(axis=0).tolist() if len(p_idx) > 2 else prot_m.xyz[p_idx[0]].tolist()
                        chave = (resi, nome_tipo, round(p1[0], 1), round(p1[1], 1), round(p2[0], 1))
                        if chave not in vistos:
                            vistos.add(chave)
                            interacoes.append({
                                "tipo": nome_tipo, "tipo_raw": i_type, "cor": cor, "cor_2d": cor,
                                "resn": resn, "resi": resi, "chain": chain, "p1": p1, "p2": p2,
                                "dist": float(m.get("distance", np.linalg.norm(np.array(p1) - np.array(p2))))
                            })
    except Exception:
        pass

    # 2. Coordenação Metálica (Zn2+, Mg2+, Fe, etc.)
    p_metais = pocket_atoms.select_atoms(f"element {' '.join(METAIS)} or resname {' '.join(METAIS)} or name {' '.join(METAIS)}")
    if len(p_metais) > 0:
        lig_coord = lig_atoms.select_atoms("element O N S P Cl F")
        if len(lig_coord) > 0:
            d_m = distance_array(lig_coord.positions, p_metais.positions)
            for l_i, m_i in zip(*np.where((d_m >= 1.8) & (d_m <= 2.85))):
                la, ma = lig_coord[l_i], p_metais[m_i]
                p1, p2 = la.position.tolist(), ma.position.tolist()
                chave = (int(ma.resid), "Metal Coord", round(p1[0], 1), round(p1[1], 1), round(p2[0], 1))
                if chave not in vistos:
                    vistos.add(chave)
                    interacoes.append({
                        "tipo": "Metal Coord", "tipo_raw": "MetalCoord", "cor": "#9C27B0", "cor_2d": "#9C27B0",
                        "resn": ma.resname, "resi": int(ma.resid), "chain": getattr(ma, "chainID", getattr(ma, "segid", "A")),
                        "p1": p1, "p2": p2, "dist": float(d_m[l_i, m_i])
                    })

    # 3. Ligações de Hidrogênio Polares (Átomo-a-átomo preservadas, incluindo bidentadas)
    prot_bb_o = pocket_atoms.select_atoms("protein and name O")
    prot_bb_n = pocket_atoms.select_atoms("protein and name N and not resname PRO")
    prot_s_acc = pocket_atoms.select_atoms("(resname ASP and name OD1 OD2) or (resname GLU and name OE1 OE2)")
    prot_s_don = pocket_atoms.select_atoms("(resname LYS and name NZ) or (resname ARG and name NE NH1 NH2) or (resname TRP and name NE1)")
    prot_s_amb = pocket_atoms.select_atoms("(resname SER and name OG) or (resname THR and name OG1) or (resname TYR and name OH) or (resname ASN and name OD1 ND2) or (resname GLN and name OE1 NE2) or (resname HIS and name ND1 NE2)")

    prot_all_acc = prot_bb_o + prot_s_acc + prot_s_amb
    prot_all_don = prot_bb_n + prot_s_don + prot_s_amb
    lig_hetero = lig_atoms.select_atoms("element O N S F")

    def eh_acc_estrito(atomo):
        el = atomo.element.upper()
        if el in ["F", "CL"]: return True
        if el == "O":
            dists = np.linalg.norm(lig_atoms.positions - atomo.position, axis=1)
            viz = [lig_atoms[i] for i, d in enumerate(dists) if 0.1 < d <= 1.55]
            if len(viz) == 2 and all(v.element.upper() == "C" for v in viz): return True
            if len(viz) == 1 and dists[dists > 0.1].min() <= 1.29: return True
        return False

    if not any(i["tipo"] == "Conventional H-Bond" for i in interacoes) and len(lig_hetero) > 0:
        if len(prot_all_acc) > 0:
            d_arr = distance_array(lig_hetero.positions, prot_all_acc.positions)
            for l, p in zip(*np.where((d_arr >= 2.4) & (d_arr <= 3.35))):
                la, pa = lig_hetero[l], prot_all_acc[p]
                if eh_acc_estrito(la) and (pa in prot_bb_o or pa in prot_s_acc):
                    continue
                p1, p2 = la.position.tolist(), pa.position.tolist()
                chave = (int(pa.resid), "Conventional H-Bond", round(p1[0], 1), round(p1[1], 1), round(p2[0], 1))
                if chave not in vistos:
                    vistos.add(chave)
                    interacoes.append({
                        "tipo": "Conventional H-Bond", "tipo_raw": "HBond_Conv", "cor": "#00C853", "cor_2d": "#00C853",
                        "resn": pa.resname, "resi": int(pa.resid), "chain": getattr(pa, "chainID", getattr(pa, "segid", "A")),
                        "p1": p1, "p2": p2, "dist": float(d_arr[l, p])
                    })

        if len(prot_all_don) > 0:
            d_arr2 = distance_array(lig_hetero.positions, prot_all_don.positions)
            for l, p in zip(*np.where((d_arr2 >= 2.4) & (d_arr2 <= 3.35))):
                la, pa = lig_hetero[l], prot_all_don[p]
                p1, p2 = la.position.tolist(), pa.position.tolist()
                chave = (int(pa.resid), "Conventional H-Bond", round(p1[0], 1), round(p1[1], 1), round(p2[0], 1))
                if chave not in vistos:
                    vistos.add(chave)
                    interacoes.append({
                        "tipo": "Conventional H-Bond", "tipo_raw": "HBond_Conv", "cor": "#00C853", "cor_2d": "#00C853",
                        "resn": pa.resname, "resi": int(pa.resid), "chain": getattr(pa, "chainID", getattr(pa, "segid", "A")),
                        "p1": p1, "p2": p2, "dist": float(d_arr2[l, p])
                    })

    # Unfavorable Aceptor-Aceptor
    prot_p_acc = prot_bb_o + prot_s_acc
    if len(prot_p_acc) > 0 and len(lig_hetero) > 0:
        d_acc = distance_array(lig_hetero.positions, prot_p_acc.positions)
        for l, p in zip(*np.where(d_acc < 3.05)):
            la = lig_hetero[l]
            if eh_acc_estrito(la):
                pa = prot_p_acc[p]
                p1, p2 = la.position.tolist(), pa.position.tolist()
                chave = (int(pa.resid), "Unfavorable", round(p1[0], 1), round(p1[1], 1), round(p2[0], 1))
                if chave not in vistos:
                    vistos.add(chave)
                    interacoes.append({
                        "tipo": "Unfavorable Bump", "tipo_raw": "Unfavorable_AA", "cor": "#FF0000", "cor_2d": "#FF0000",
                        "resn": pa.resname, "resi": int(pa.resid), "chain": getattr(pa, "chainID", getattr(pa, "segid", "A")),
                        "p1": p1, "p2": p2, "dist": float(d_acc[l, p])
                    })

    # 4. Carbon H-Bond (Apenas o melhor contato C-H por centro aceptor)
    lig_c = lig_atoms.select_atoms("element C")
    if len(lig_c) > 0 and len(prot_all_acc) > 0:
        d_ch = distance_array(lig_c.positions, prot_all_acc.positions)
        for p_idx in range(len(prot_all_acc)):
            dists_p = d_ch[:, p_idx]
            cand = np.where((dists_p >= 3.0) & (dists_p <= 3.45))[0]
            if len(cand) > 0:
                melhor_l = cand[np.argmin(dists_p[cand])]
                pa = prot_all_acc[p_idx]
                p1, p2 = lig_c[melhor_l].position.tolist(), pa.position.tolist()
                chave = (int(pa.resid), "Carbon H-Bond", round(p2[0], 1), round(p2[1], 1))
                if chave not in vistos:
                    vistos.add(chave)
                    interacoes.append({
                        "tipo": "Carbon H-Bond", "tipo_raw": "CarbonHBond", "cor": "#00E5FF", "cor_2d": "#00E5FF",
                        "resn": pa.resname, "resi": int(pa.resid), "chain": getattr(pa, "chainID", getattr(pa, "segid", "A")),
                        "p1": p1, "p2": p2, "dist": float(dists_p[melhor_l])
                    })

    # 5. Interações Aromáticas (Pi-Alkyl, Pi-Sulfur) (1 linha por anel/parceiro)
    aneis_prot = []
    for res in pocket_atoms.residues:
        rn = res.resname.strip().upper()
        if rn in ["PHE", "TYR"]:
            ats = res.atoms.select_atoms("name CG CD1 CD2 CE1 CE2 CZ")
            if len(ats) >= 5: aneis_prot.append((res, ats))
        elif rn == "TRP":
            ats = res.atoms.select_atoms("name CD2 CE2 CE3 CZ2 CZ3 CH2")
            if len(ats) >= 5: aneis_prot.append((res, ats))
        elif rn == "HIS":
            ats = res.atoms.select_atoms("name CG ND1 CD2 CE1 NE2")
            if len(ats) >= 4: aneis_prot.append((res, ats))

    for res_p, ats_p in aneis_prot:
        c_prot = ats_p.positions.mean(axis=0)
        # Pi-Sulfur: o enxofre mais próximo deste anel
        s_ats = lig_atoms.select_atoms("element S")
        if len(s_ats) > 0:
            d_s = [np.linalg.norm(c_prot - s.position) for s in s_ats]
            s_cand = [idx for idx, d in enumerate(d_s) if 3.2 <= d <= 5.0]
            if s_cand:
                melhor_s = s_cand[np.argmin([d_s[i] for i in s_cand])]
                p1, p2 = s_ats[melhor_s].position.tolist(), c_prot.tolist()
                chave = (int(res_p.resid), "Pi-Sulfur")
                if chave not in vistos:
                    vistos.add(chave)
                    interacoes.append({
                        "tipo": "Pi-Sulfur", "tipo_raw": "PiSulfur", "cor": "#FF9800", "cor_2d": "#FF9800",
                        "resn": res_p.resname, "resi": int(res_p.resid), "chain": getattr(res_p.atoms[0], "chainID", "A"),
                        "p1": p1, "p2": p2, "dist": float(d_s[melhor_s])
                    })

        # Pi-Alkyl: o carbono de contato mais próximo deste anel
        if len(lig_c) > 0:
            d_c = [np.linalg.norm(c_prot - c.position) for c in lig_c]
            c_cand = [idx for idx, d in enumerate(d_c) if 3.6 <= d <= 4.9]
            if c_cand:
                melhor_c = c_cand[np.argmin([d_c[i] for i in c_cand])]
                p1, p2 = lig_c[melhor_c].position.tolist(), c_prot.tolist()
                chave = (int(res_p.resid), "Pi-Alkyl")
                if chave not in vistos:
                    vistos.add(chave)
                    interacoes.append({
                        "tipo": "Pi-Alkyl", "tipo_raw": "PiAlkyl", "cor": "#EC407A", "cor_2d": "#EC407A",
                        "resn": res_p.resname, "resi": int(res_p.resid), "chain": getattr(res_p.atoms[0], "chainID", "A"),
                        "p1": p1, "p2": p2, "dist": float(d_c[melhor_c])
                    })

    # 6. Alkyl Alifático: O par de carbonos de menor distância por resíduo alifático
    if len(lig_c) > 0:
        for res in pocket_atoms.residues:
            if res.resname.strip().upper() in ["ALA", "VAL", "LEU", "ILE", "MET", "PRO"]:
                sc_c = res.atoms.select_atoms("element C and not name C CA")
                if len(sc_c) == 0:
                    sc_c = res.atoms.select_atoms("element C and name CA")
                if len(sc_c) > 0:
                    d_mat = distance_array(lig_c.positions, sc_c.positions)
                    l_idx, p_idx = np.where((d_mat >= 3.6) & (d_mat <= 4.3))
                    if len(l_idx) > 0:
                        melhor = np.argmin(d_mat[l_idx, p_idx])
                        l_best, p_best = l_idx[melhor], p_idx[melhor]
                        p1, p2 = lig_c[l_best].position.tolist(), sc_c[p_best].position.tolist()
                        chave = (int(res.resid), "Alkyl")
                        if chave not in vistos:
                            vistos.add(chave)
                            interacoes.append({
                                "tipo": "Alkyl", "tipo_raw": "Alkyl", "cor": "#FF96CB", "cor_2d": "#FF96CB",
                                "resn": res.resname, "resi": int(res.resid),
                                "chain": getattr(res.atoms[0], "chainID", getattr(res.atoms[0], "segid", "A")),
                                "p1": p1, "p2": p2, "dist": float(d_mat[l_best, p_best])
                            })

    return lig_resname, interacoes
