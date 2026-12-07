import os
import sys
import csv
import shutil
import tempfile
import subprocess

AMINOACIDOS_PADRAO = {
    'ALA', 'ARG', 'ASN', 'ASP', 'CYS', 'GLN', 'GLU', 'GLY', 'HIS', 'ILE',
    'LEU', 'LYS', 'MET', 'PHE', 'PRO', 'SER', 'THR', 'TRP', 'TYR', 'VAL',
    'MSE', 'SEC', 'PYL'
}

def criar_mapa_residuos(conteudo_pdb):
    mapa = {}
    for linha in conteudo_pdb.splitlines():
        if linha.startswith("ATOM") or linha.startswith("HETATM"):
            resn = linha[17:20].strip()
            chain = linha[21].strip()
            resi = linha[22:26].strip()
            chave_p2rank = f"{chain}_{resi}"
            mapa[chave_p2rank] = f"{resn}{resi}" 
    return mapa

def calcular_box_size(conteudo_pdb, lista_residuos_ids):
    alvos = set(lista_residuos_ids)
    xs, ys, zs = [], [], []
    
    for linha in conteudo_pdb.splitlines():
        if linha.startswith(("ATOM", "HETATM")) and len(linha) >= 54:
            chain = linha[21].strip()
            resi = linha[22:26].strip()
            chave_p2rank = f"{chain}_{resi}"
            
            if chave_p2rank in alvos:
                try:
                    xs.append(float(linha[30:38]))
                    ys.append(float(linha[38:46]))
                    zs.append(float(linha[46:54]))
                except ValueError:
                    pass
                
    if not xs:
        return "20.00  20.00  20.00" 
    
    size_x = max(20.0, max(xs) - min(xs))
    size_y = max(20.0, max(ys) - min(ys))
    size_z = max(20.0, max(zs) - min(zs))
    
    return f"{size_x:.2f}  {size_y:.2f}  {size_z:.2f}"

def obter_caminho_recurso(caminho_relativo):
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    return os.path.join(base_path, caminho_relativo)

def rodar_p2rank(conteudo_pdb, threads, max_cavities, sort_by, cofatores_permitidos=None):
    pasta_bin = obter_caminho_recurso("bin")
    P2RANK_DIR = os.path.join(pasta_bin, "p2rank")
    pasta_jre_raiz = os.path.join(pasta_bin, "jre")
    pasta_jre_bin = os.path.join(pasta_jre_raiz, "bin")
    prank_bat = os.path.join(P2RANK_DIR, "prank.bat")

    if not os.path.exists(prank_bat):
        raise FileNotFoundError(f"Executable script prank.bat not found at:\n{prank_bat}")
    if not os.path.exists(pasta_jre_bin):
        raise FileNotFoundError(f"Embedded JRE bin directory not found at:\n{pasta_jre_bin}")

    tradutor_residuos = criar_mapa_residuos(conteudo_pdb)
    temp_dir = tempfile.mkdtemp()
    pdb_path = os.path.join(temp_dir, "protein.pdb")
    out_dir = os.path.join(temp_dir, "output")
    
    cofatores_set = set(cofatores_permitidos) if cofatores_permitidos else set()
    linhas_p2rank = []
    for linha in conteudo_pdb.splitlines():
        if linha.strip() == "TER":
            continue
        if linha.startswith("ATOM") and len(linha) >= 54:
            resn = linha[17:20].strip().upper()
            chain = linha[21].strip()
            resi = linha[22:26].strip()
            chave = f"{chain}_{resi}"
            if resn in AMINOACIDOS_PADRAO:
                linhas_p2rank.append(linha)
            elif chave in cofatores_set or f"_{resi}" in cofatores_set or resn in cofatores_set:
                linhas_p2rank.append(f"ATOM  {linha[6:17]}UNK{linha[20:]}")
            else:
                pass
        elif linha.startswith("HETATM") and len(linha) >= 54:
            resn = linha[17:20].strip().upper()
            chain = linha[21].strip()
            resi = linha[22:26].strip()
            chave = f"{chain}_{resi}"
            # Estritamente os cofatores presentes na pasta Cofactors do workspace
            if chave in cofatores_set or f"_{resi}" in cofatores_set or resn in cofatores_set:
                linhas_p2rank.append(f"ATOM  {linha[6:17]}UNK{linha[20:]}")
            elif resn in AMINOACIDOS_PADRAO:
                linhas_p2rank.append(f"ATOM  {linha[6:]}")
            else:
                # Ligantes, águas ou outros HETATMs que não estão em Cofactors são ignorados
                pass
        else:
            linhas_p2rank.append(linha)
    conteudo_p2rank = "\n".join(linhas_p2rank)

    with open(pdb_path, 'w', encoding='utf-8') as f:
        f.write(conteudo_p2rank)
        
    try:
        env_modificado = os.environ.copy()
        env_modificado["PATH"] = pasta_jre_bin + os.pathsep + env_modificado.get("PATH", "")
        env_modificado["JAVA_HOME"] = pasta_jre_raiz
        
        comspec = os.environ.get("COMSPEC", "cmd.exe")
        comando = [comspec, "/c", prank_bat, "predict", "-f", pdb_path, "-o", out_dir, "-threads", str(threads), "-visualizations", "0"]
        
        proc = subprocess.run(comando, capture_output=True, text=True, 
                              creationflags=subprocess.CREATE_NO_WINDOW, 
                              cwd=P2RANK_DIR, env=env_modificado)
        
        if proc.returncode != 0:
            erro_msg = proc.stderr.strip() or proc.stdout.strip() or f"Exit code: {proc.returncode}"
            raise RuntimeError(f"Error running P2Rank:\n{erro_msg}")
        
        csv_path = os.path.join(out_dir, "protein.pdb_predictions.csv")
        if not os.path.exists(csv_path):
            return [] 
            
        bolsoes = []
        with open(csv_path, 'r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile, skipinitialspace=True)
            if reader.fieldnames:
                reader.fieldnames = [coluna.strip() for coluna in reader.fieldnames]
                
            for row in reader:
                p_id = str(row.get('name', row.get('pocket', '0'))).replace("pocket", "").strip()
                prob_float = float(row.get('probability', 0))
                score_float = float(row.get('score', 0))
                sasa_int = int(float(row.get('sas_points', 0)))
                cx = float(row.get('center_x', 0))
                cy = float(row.get('center_y', 0))
                cz = float(row.get('center_z', 0))
                
                residuos_brutos = str(row.get('residue_ids', '')).split()
                residuos_traduzidos = [tradutor_residuos.get(r, r) for r in residuos_brutos]
                res_str = ", ".join(residuos_traduzidos)
                
                # Calcula a caixa com base estritamente nas dimensões reais dos átomos
                box_size_str = calcular_box_size(conteudo_pdb, residuos_brutos)
                
                bolsoes.append({
                    "id": p_id, "sasa": str(sasa_int), "score": f"{score_float:.2f}",
                    "drug": f"{prob_float * 100:.1f}%", "center": f"{cx:.2f}  {cy:.2f}  {cz:.2f}",
                    "box_size": box_size_str, "res": res_str,

                    "raw_res": residuos_brutos,
                    "_num_drug": prob_float, "_num_score": score_float, "_num_sasa": sasa_int
                })
                
        if "Druggability" in sort_by:
            bolsoes.sort(key=lambda x: x["_num_drug"], reverse=True)
        elif "Drug Score" in sort_by:
            bolsoes.sort(key=lambda x: x["_num_score"], reverse=True)
        else:
            bolsoes.sort(key=lambda x: x["_num_sasa"], reverse=True)
            
        return bolsoes[:max_cavities]

    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
