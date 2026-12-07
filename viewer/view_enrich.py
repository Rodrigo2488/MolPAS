# Enriquece coordenadas de hidroxilas para visualizacao PDB
def _enriquecer_hidroxilas(conteudo):
    linhas = conteudo.splitlines()
    residuos_oh, metais, max_s = {}, [], 0
    for i, l in enumerate(linhas):
        if l.startswith(("ATOM", "HETATM")) and len(l) >= 54:
            try:
                s = int(l[6:11].strip())
                if s > max_s: max_s = s
            except ValueError: pass
            resn = l[17:20].strip().upper()
            if resn in ["ZN", "MG", "CA", "FE", "FE2", "MN", "CU", "CU1", "NA", "K", "NI", "CO", "CD"]:
                try: metais.append((float(l[30:38]), float(l[38:46]), float(l[46:54])))
                except ValueError: pass
            elif resn in ["OH", "OHE", "HO"]:
                k = (resn, l[21].strip(), l[22:26].strip())
                if k not in residuos_oh: residuos_oh[k] = []
                try:
                    s = int(l[6:11].strip())
                    residuos_oh[k].append({"idx": i, "nome": l[12:16].strip().upper(), "x": float(l[30:38]), "y": float(l[38:46]), "z": float(l[46:54]), "serial": s})
                except ValueError: pass
    if not residuos_oh: return conteudo

    novas_linhas, conects, insercoes = list(linhas), [], []
    for (resn, cad, resi), ats in residuos_oh.items():
        if any(a["nome"].startswith("H") for a in ats): continue
        ox = next((a for a in ats if a["nome"].startswith("O")), ats[0])
        dx, dy, dz = 0.554, 0.554, 0.554
        if metais:
            m_prox = min(metais, key=lambda m: (ox["x"]-m[0])**2 + (ox["y"]-m[1])**2 + (ox["z"]-m[2])**2)
            vx, vy, vz = ox["x"] - m_prox[0], ox["y"] - m_prox[1], ox["z"] - m_prox[2]
            norma = (vx**2 + vy**2 + vz**2)**0.5
            if norma > 0.05: dx, dy, dz = (vx / norma) * 0.96, (vy / norma) * 0.96, (vz / norma) * 0.96
        max_s += 1
        c_char = cad if cad else " "
        l_h = f"HETATM{max_s:5d}  H   {resn:>3s} {c_char}{resi:>4s}    {ox['x']+dx:8.3f}{ox['y']+dy:8.3f}{ox['z']+dz:8.3f}  1.00 20.00           H"
        insercoes.append((ox["idx"] + 1, l_h))
        conects.append(f"CONECT{ox['serial']:5d}{max_s:5d}")

    for idx, l_h in sorted(insercoes, key=lambda x: x[0], reverse=True): novas_linhas.insert(idx, l_h)
    novas_linhas.extend(conects)
    return "\n".join(novas_linhas)
