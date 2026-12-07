import os
import sys
import re
import subprocess

def sanitizar_pdb_para_meeko(conteudo_bruto):
    """Filtra apenas ATOMs de proteína e garante colunas PDB válidas e elementos 76:78."""
    linhas_saida = []
    elementos_validos = {"H", "C", "N", "O", "S", "P"}
    for linha in (conteudo_bruto or "").splitlines():
        if not linha.startswith("ATOM"):
            if linha.startswith("TER") or linha.startswith("END"):
                linhas_saida.append(linha[:80])
            continue
        if len(linha) < 54:
            continue
        parte_coord = linha[:54]
        occ_bf = linha[54:66] if len(linha) >= 66 else "  1.00 20.00"
        if len(occ_bf.strip()) == 0:
            occ_bf = "  1.00 20.00"
        else:
            occ_bf = f"{occ_bf:<12}"[:12]
        elem = ""
        if len(linha) >= 78:
            elem = linha[76:78].strip().upper()
        if not elem or elem not in elementos_validos:
            nome_at = linha[12:16].strip()
            nome_limpo = re.sub(r'^\d+', '', nome_at)
            letra = nome_limpo[0].upper() if nome_limpo else 'C'
            elem = letra if letra in elementos_validos else 'C'
        linhas_saida.append(f"{parte_coord:<54}{occ_bf:<12}{' ' * 10}{elem:>2}")
    return "\n".join(linhas_saida) + "\n"

def preparar_particionamento_flexivel(temp_dir, pacote, flex_res_list, cb_log):
    """Executa o Meeko para particionar o receptor em rígido e flexível."""
    try:
        pdb_conteudo = pacote.get("receptor_repaired_pdb", "")
        if not pdb_conteudo:
            pdb_conteudo = pacote.get("receptor_payload", "")
        if not pdb_conteudo or not flex_res_list:
            return None, None
        rec_input_pdb = os.path.join(temp_dir, "flex_input_receptor.pdb")
        with open(rec_input_pdb, "w", encoding="utf-8") as f:
            f.write(sanitizar_pdb_para_meeko(pdb_conteudo))
        base_out_pdbqt = os.path.join(temp_dir, "rec_flex_out.pdbqt")
        flex_str = ",".join(flex_res_list)
        cmd_mk = ["mk_prepare_receptor", "-i", rec_input_pdb, "-f", flex_str, "-a", "--write_pdbqt", base_out_pdbqt]
        candidatos = [
            os.path.join(getattr(sys, '_MEIPASS', ''), "mk_prepare_receptor.exe"),
            os.path.join(os.path.dirname(sys.executable), "mk_prepare_receptor.exe"),
            os.path.join(getattr(sys, '_MEIPASS', ''), "bin", "mk_prepare_receptor.exe"),
            os.path.join(os.path.dirname(sys.executable), "bin", "mk_prepare_receptor.exe"),
            os.path.join(os.path.dirname(sys.executable), "Scripts", "mk_prepare_receptor.exe")
        ]
        for c in candidatos:
            if os.path.exists(c):
                cmd_mk[0] = c
                break
        flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        try:
            subprocess.run(cmd_mk, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True, creationflags=flags)
        except Exception:
            try:
                from meeko.cli import mk_prepare_receptor
                argv_bkp = sys.argv
                sys.argv = ["mk_prepare_receptor", "-i", rec_input_pdb, "-f", flex_str, "-a", "--write_pdbqt", base_out_pdbqt]
                mk_prepare_receptor.main()
                sys.argv = argv_bkp
            except Exception:
                pass
        rigid_path = os.path.join(temp_dir, "rec_flex_out_rigid.pdbqt")
        flex_path = os.path.join(temp_dir, "rec_flex_out_flex.pdbqt")
        if os.path.exists(rigid_path) and os.path.exists(flex_path):
            linhas_cof = [l for l in pacote.get("receptor_payload", "").splitlines() if l.startswith("HETATM") and not any(r in l for r in ["HOH", "WAT"])]
            if linhas_cof:
                with open(rigid_path, "a", encoding="utf-8") as f:
                    f.write("\nTER\n" + "\n".join(linhas_cof) + "\nTER\n")
            cb_log(f" + Flexible residues partitioned: {flex_str}", "#388e3c")
            return rigid_path, flex_path
        cb_log(" ! Flexible residues partitioning failed. Falling back to rigid receptor.", "#d84315")
        return None, None
    except Exception as e:
        cb_log(f" ! Flexible residues preparation error: {e}", "#d84315")
        return None, None
