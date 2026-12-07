import os
import json
from typing import List, Dict, Tuple, Optional
from menubar.tool_menu.build_complex_widgets import CheckboxPoseDelegate  # noqa: F401


def extrair_rmsd_real(pose_dict: Dict) -> Optional[float]:
    """Extrai o RMSD real calculado em relação à referência cristalográfica (não o relativo do Vina)."""
    for key in ["rmsd", "true_rmsd", "real_rmsd", "True_RMSD"]:
        val = pose_dict.get(key)
        if val not in [None, "N/A", "-", "", "None"]:
            try:
                return float(str(val).replace("Å", "").strip())
            except ValueError:
                pass

    conteudo = pose_dict.get("conteudo", "")
    if conteudo and ("<True_RMSD>" in conteudo or "<RMSD>" in conteudo or "<true_rmsd>" in conteudo):
        linhas = conteudo.splitlines()
        for i, linha in enumerate(linhas):
            l_strip = linha.strip()
            if l_strip.startswith(("> <True_RMSD>", ">  <True_RMSD>", "> <true_rmsd>", "> <RMSD>", ">  <RMSD>")):
                if i + 1 < len(linhas):
                    try:
                        return float(linhas[i + 1].strip().replace("Å", "").strip())
                    except ValueError:
                        pass
    return None


def processar_arquivos_complexo(caminhos: List[str]) -> Tuple[Optional[Dict], List[Dict]]:
    """Lê os arquivos selecionados e retorna o receptor e a lista de ligantes/poses."""
    proteina_carregada = None
    poses_carregadas = []

    for caminho in caminhos:
        nome = os.path.basename(caminho)
        extensao = nome.split('.')[-1].lower()

        with open(caminho, 'r', encoding='utf-8') as f:
            conteudo = f.read()

        if extensao == "mpas":
            dados_mpas = json.loads(conteudo)
            if dados_mpas.get("type") == "complex_build":
                rec = dados_mpas.get("receptor", {})
                proteina_carregada = {
                    "nome": rec.get("nome", "receptor.pdbqt"),
                    "conteudo": rec.get("conteudo", ""),
                    "formato": rec.get("formato", "pdbqt")
                }
                for pose in dados_mpas.get("poses", []):
                    rmsd_val = extrair_rmsd_real(pose)
                    poses_carregadas.append({
                        "nome": pose.get("nome", "Pose"),
                        "conteudo": pose.get("conteudo", ""),
                        "formato": pose.get("formato", "sdf"),
                        "affinity": pose.get("affinity", "N/A"),
                        "rmsd": rmsd_val
                    })
        else:
            if "ATOM" in conteudo and sum(1 for l in conteudo.splitlines() if l.startswith("ATOM")) > 50:
                proteina_carregada = {"nome": nome, "conteudo": conteudo, "formato": extensao}
            else:
                rmsd_val = extrair_rmsd_real({"conteudo": conteudo})
                poses_carregadas.append({
                    "nome": nome,
                    "conteudo": conteudo,
                    "affinity": "N/A",
                    "rmsd": rmsd_val,
                    "formato": extensao
                })

    return proteina_carregada, poses_carregadas


def decompor_nome_pose(nome_completo: str) -> Tuple[str, str, str]:
    """Separa nome_completo de docking em (ligand_name, run_val, pose_val)."""
    ligand_name = nome_completo
    run_val = "-"
    pose_val = "-"

    if "_run" in nome_completo and "_pose" in nome_completo:
        try:
            partes = nome_completo.split("_run")
            ligand_name = partes[0]
            run_pose = partes[1].split("_pose")
            run_val = run_pose[0]
            pose_val = run_pose[1]
        except Exception:
            pass

    return ligand_name, run_val, pose_val
