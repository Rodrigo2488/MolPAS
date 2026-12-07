import os
import sys
import subprocess
from typing import List, Set, Tuple

# Localiza o executavel autogrid4 no diretorio de binarios do MolPAS
def localizar_executavel_autogrid() -> str:
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

    candidatos = [
        os.path.join(base_path, "bin", "autogrid", "autogrid4.exe"),
        os.path.join(base_path, "bin", "autogrid", "autogrid4"),
        os.path.join(base_path, "bin", "vina", "autogrid4.exe"),
        os.path.join(base_path, "bin", "vina", "autogrid4"),
    ]
    for c in candidatos:
        if os.path.isfile(c):
            return c

    # Tenta encontrar qualquer executavel na pasta bin/autogrid
    pasta_ag = os.path.join(base_path, "bin", "autogrid")
    if os.path.exists(pasta_ag):
        for arq in sorted(os.listdir(pasta_ag)):
            caminho = os.path.join(pasta_ag, arq)
            nome = arq.lower()
            if not os.path.isfile(caminho):
                continue
            if os.name == "nt":
                if nome.endswith(".exe"):
                    return caminho
            elif nome not in ("license", "notice", "copying", "readme") and not nome.endswith((".txt", ".md", ".rst")) and os.access(caminho, os.X_OK):
                return caminho

    raise FileNotFoundError(
        "AutoGrid4 executable not found.\n"
        "Please place 'autogrid4.exe' into 'bin/autogrid/'."
    )

# Extrai os tipos de atomos unicos de um arquivo PDBQT
def extrair_tipos_atomos_pdbqt(caminho_pdbqt: str) -> Set[str]:
    tipos: Set[str] = set()
    if not os.path.exists(caminho_pdbqt):
        return tipos

    with open(caminho_pdbqt, "r", encoding="utf-8", errors="ignore") as f:
        for linha in f:
            if linha.startswith(("ATOM", "HETATM")):
                tipo = ""
                if len(linha) >= 79:
                    tipo = linha[77:79].strip()
                if not tipo:
                    partes = linha.split()
                    if len(partes) >= 3:
                        tipo = partes[-1].strip()
                if tipo and len(tipo) <= 3 and tipo.isalnum():
                    tipos.add(tipo)
    return tipos

# Gera o arquivo GPF (Grid Parameter File) compativel com AutoGrid 4.2
def gerar_arquivo_gpf(temp_dir: str, rec_path: str, lig_paths: List[str], config: dict) -> Tuple[str, str]:
    rec_nome = os.path.basename(rec_path)
    rec_stem = os.path.splitext(rec_nome)[0]

    # Extrai tipos de atomos do receptor e dos ligantes
    tipos_receptor = extrair_tipos_atomos_pdbqt(rec_path)
    if not tipos_receptor:
        tipos_receptor = {"C", "A", "N", "NA", "OA", "SA", "HD"}

    tipos_ligante: Set[str] = set()
    for lp in lig_paths:
        tipos_ligante.update(extrair_tipos_atomos_pdbqt(lp))
    if not tipos_ligante:
        tipos_ligante = {"C", "A", "N", "NA", "OA", "HD"}

    # Garante tipos comuns essenciais
    tipos_lig_ordenados = sorted(list(tipos_ligante))
    tipos_rec_ordenados = sorted(list(tipos_receptor))

    # Calcula numero de pontos (npts) - AutoGrid exige numeros pares
    spacing = float(config.get("spacing", 0.375))
    sx, sy, sz = config.get("size", (20.0, 20.0, 20.0))
    nx = int(round(sx / spacing))
    ny = int(round(sy / spacing))
    nz = int(round(sz / spacing))

    nx = nx + 1 if nx % 2 != 0 else nx
    ny = ny + 1 if ny % 2 != 0 else ny
    nz = nz + 1 if nz % 2 != 0 else nz

    # Limita entre 20 e 126 (faixa estavel do AutoGrid 4)
    nx = max(20, min(126, nx))
    ny = max(20, min(126, ny))
    nz = max(20, min(126, nz))

    cx, cy, cz = config.get("center", (0.0, 0.0, 0.0))

    linhas_gpf = [
        f"npts {nx} {ny} {nz}",
        f"gridfld {rec_stem}.maps.fld",
        f"spacing {spacing:.3f}",
        f"receptor_types {' '.join(tipos_rec_ordenados)}",
        f"ligand_types {' '.join(tipos_lig_ordenados)}",
        f"receptor {rec_nome}",
        f"gridcenter {cx:.3f} {cy:.3f} {cz:.3f}",
        "smooth 0.5"
    ]

    for t in tipos_lig_ordenados:
        linhas_gpf.append(f"map {rec_stem}.{t}.map")

    linhas_gpf.append(f"elecmap {rec_stem}.e.map")
    linhas_gpf.append(f"dsolvmap {rec_stem}.d.map")
    linhas_gpf.append("dielectric -0.1465")

    caminho_gpf = os.path.join(temp_dir, f"{rec_stem}.gpf")
    with open(caminho_gpf, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas_gpf) + "\n")

    return caminho_gpf, rec_stem

# Executa o AutoGrid4 para pre-calcular os mapas de afinidade
def precomputar_mapas_ad4(temp_dir: str, rec_path: str, lig_paths: List[str], config: dict, cb_log) -> str:
    caminho_autogrid = localizar_executavel_autogrid()
    gpf_path, rec_stem = gerar_arquivo_gpf(temp_dir, rec_path, lig_paths, config)
    gpf_nome = os.path.basename(gpf_path)
    glg_nome = f"{rec_stem}.glg"

    cb_log(f"AutoGrid4: Generating affinity grid maps for '{rec_stem}'...", "#2b78e4")

    cmd = [caminho_autogrid, "-p", gpf_nome, "-l", glg_nome]
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

    processo = subprocess.Popen(
        cmd,
        cwd=temp_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        creationflags=flags
    )
    stdout, _ = processo.communicate()

    # Valida se os mapas foram gerados
    arquivo_fld = os.path.join(temp_dir, f"{rec_stem}.maps.fld")
    mapa_eletrico = os.path.join(temp_dir, f"{rec_stem}.e.map")

    if not (os.path.exists(arquivo_fld) or os.path.exists(mapa_eletrico)):
        msg_erro = stdout[-500:] if stdout else "Unknown AutoGrid error"
        cb_log(f"AutoGrid4 warning/error: {msg_erro}", "#d32f2f")
        raise RuntimeError(f"AutoGrid4 failed to generate affinity maps:\n{msg_erro}")

    cb_log("AutoGrid4: Affinity grid maps successfully generated.", "#2e7d32")
    return os.path.join(temp_dir, rec_stem)
