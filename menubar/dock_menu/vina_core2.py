import os
import sys
import random
import subprocess

def obter_caminho_recurso(caminho_relativo):
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    return os.path.join(base_path, caminho_relativo)

# Valida se arquivo e executavel real na plataforma atual
def _eh_executavel(caminho):
    if not os.path.isfile(caminho):
        return False
    nome = os.path.basename(caminho).lower()
    if os.name == 'nt':
        return nome.endswith('.exe')
    if nome in ('license', 'notice', 'copying', 'readme') or nome.endswith(('.txt', '.md', '.rst')):
        return False
    return os.access(caminho, os.X_OK)

def localizar_executavel_vina():
    pasta_vina = obter_caminho_recurso(os.path.join("bin", "vina"))
    
    if not os.path.exists(pasta_vina):
        raise FileNotFoundError(f"Vina directory not found at:\n{pasta_vina}")
    candidatos = [
        os.path.join(pasta_vina, arq)
        for arq in sorted(os.listdir(pasta_vina))
        if _eh_executavel(os.path.join(pasta_vina, arq))
    ]
    for c in candidatos:
        if "vina" in os.path.basename(c).lower():
            return c
    if candidatos:
        return candidatos[0]
    raise FileNotFoundError(f"No executable file found inside:\n{pasta_vina}")

def extrair_resultados(out_path):
    poses = []

    if not os.path.exists(out_path):
        return poses
        
    with open(out_path, 'r', encoding='utf-8') as f:
        conteudo = f.read()
        
    # O Vina divide as poses usando a tag "MODEL"
    modelos = conteudo.split("MODEL ")[1:] 
    
    for m in modelos:
        linhas = m.split('\n')
        if not linhas:
            continue
            
        try:
            pose_idx = int(linhas[0].strip())
        except ValueError:
            continue
            
        afinidade = 0.0
        rmsd = 0.0
        
        for linha in linhas:
            if linha.startswith("REMARK VINA RESULT:"):
                partes = linha.split()
                if len(partes) >= 6:
                    afinidade = float(partes[3])
                    rmsd = float(partes[5])
                break
                
        poses.append({
            "pose": pose_idx,
            "affinity": afinidade,
            "rmsd": rmsd,
            "pdbqt_text": "MODEL " + m 
        })
        
    return poses

def executar_vina_run(config, temp_dir, rec_path, lig_nome, lig_path, run_idx, cb_log, cb_script, 
                      cb_progresso_batch, cb_terminal, cb_progresso_parcial, flex_path=None, maps_prefix=None,
                      cb_registrar_processo=None, cb_remover_processo=None):
    try:
        caminho_vina = localizar_executavel_vina() 
        out_name = f"out_{run_idx}_{lig_nome}.pdbqt"
        out_path = os.path.join(temp_dir, out_name)
        
        seed_str = str(config.get("seed", "random")).lower()
        if seed_str == "random" or not seed_str.isdigit():
            seed_usada = random.randint(1000000, 9999999)
        else:
            seed_usada = int(seed_str) + run_idx 

        cx, cy, cz = config["center"]
        sx, sy, sz = config["size"]
        max_run = int(config.get("max_poses_run", 5))
        # Buffer maior evita perda de poses por colapso no refinamento continuo do Vina
        num_modes_vina = str(max(20, max_run * 4))
        
        if maps_prefix:
            cmd = [
                caminho_vina,
                "--ligand", lig_path,
                "--maps", maps_prefix,
                "--scoring", "ad4",
                "--exhaustiveness", str(config["exhaustiveness"]),
                "--num_modes", num_modes_vina,
                "--cpu", str(config["cpu_threads"]),
                "--seed", str(seed_usada),
                "--out", out_path
            ]
            if flex_path and os.path.exists(flex_path):
                cmd.extend(["--flex", flex_path])
        else:
            cmd = [
                caminho_vina, 
                "--receptor", rec_path,
                "--ligand", lig_path,
                "--center_x", str(cx), "--center_y", str(cy), "--center_z", str(cz),
                "--size_x", str(sx), "--size_y", str(sy), "--size_z", str(sz),
                "--spacing", str(config["spacing"]),
                "--exhaustiveness", str(config["exhaustiveness"]),
                "--num_modes", num_modes_vina,
                "--cpu", str(config["cpu_threads"]),
                "--seed", str(seed_usada),
                "--out", out_path
            ]
            if flex_path and os.path.exists(flex_path):
                cmd.extend(["--flex", flex_path])
            if config["scoring"].lower() != "vina":
                cmd.extend(["--scoring", config["scoring"].lower()])
            
        if config.get("use_energy_range", True):
            cmd.extend(["--energy_range", str(config["energy_range"])])
        else:
            cmd.extend(["--energy_range", "999"])

        if config.get("use_min_rmsd", True):
            cmd.extend(["--min_rmsd", str(config.get("min_rmsd", 1.0))])
        else:
            cmd.extend(["--min_rmsd", "0.25"])

        linha_cmd_texto = " ".join(cmd)
        
        # Usa o CallBack para mandar mensagens direto pra interface
        cb_log(f"-> Computing {lig_nome} (Run {run_idx}) - Please wait...", "#333333")
        
        if run_idx == 1:
            cb_script(f"### Script generated for {lig_nome} (Run {run_idx}) ###\n{linha_cmd_texto}\n")

        flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

        processo = subprocess.Popen(
            cmd, 
            cwd=temp_dir,
            stdout=subprocess.PIPE, 
            stderr=subprocess.STDOUT, 
            text=True, 
            bufsize=1, 
            universal_newlines=True,
            creationflags=flags
        )
        if callable(cb_registrar_processo):
            cb_registrar_processo(processo)
        
        buffer_linha = ""
        asteriscos_contados = 0
        total_runs = config["runs"]
        linhas_saida = []
        
        while True:
            char = processo.stdout.read(1)
            
            if not char and processo.poll() is not None:
                break
                
            buffer_linha += char
            
            if char == '*':
                asteriscos_contados += 1
                pct_busca = min(100, asteriscos_contados * 2) 
                
                pct_base = ((run_idx - 1) / total_runs) * 100
                pct_avanco = (pct_busca / 100.0) * (100.0 / total_runs)
                pct_exato = int(pct_base + pct_avanco)
                
                cb_progresso_batch(lig_nome, run_idx, total_runs, pct_exato)
                cb_progresso_parcial(lig_nome, run_idx, pct_busca)
                
                continue
                
            if char == '\n':
                linha_completa = buffer_linha.strip()
                buffer_linha = "" 
                
                if linha_completa:
                    linhas_saida.append(linha_completa)
                    prefixo = f"[{lig_nome[:8]} R{run_idx}]"
                    cb_terminal(f"{prefixo} {linha_completa}\n")
                
                # 2. IMPRIME NO SYSTEM LOG
                if "Performing search" in linha_completa:
                    cb_log(f"[{lig_nome} - Run {run_idx}] Searching structural space...", "#666666")
                
                if linha_completa and linha_completa[0].isdigit():
                    partes = linha_completa.split()
                    if len(partes) >= 3:
                        try:
                            pose_idx = int(partes[0])
                            affinity = float(partes[1])
                            if pose_idx <= max_run:
                                cb_log(f"[{lig_nome} - Run {run_idx}] Pose {pose_idx} ranked: {affinity} kcal/mol", "#666666")
                        except ValueError:
                            pass
                            
        processo.wait()
        
        if processo.returncode != 0:
            msg_erro = ""
            for l in reversed(linhas_saida):
                if any(w in l.lower() for w in ["error", "cannot", "failed", "fatal", "missing"]):
                    msg_erro = l
                    break
            if not msg_erro and linhas_saida:
                msg_erro = linhas_saida[-1]
            raise Exception(msg_erro or "Execution failed or crashed.")
            
        poses_extraidas = extrair_resultados(out_path)[:max_run]
        return True, seed_usada, poses_extraidas
        
    except Exception as e:
        raise Exception(str(e))
    finally:
        if callable(cb_remover_processo) and 'processo' in locals():
            cb_remover_processo(processo)