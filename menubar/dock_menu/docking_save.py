import os
import csv
import json
import re
from datetime import datetime
from rdkit import Chem
from menubar.dock_menu.docking_reconstruct import (vestir_mol_original, atualizar_receptor_com_flex)

def sanitizar_nome_arquivo(nome):
    return re.sub(r'[\\/*?:"<>|]', '_', str(nome)).strip()

def exportar_resultados(pacote_docking, dados_poses, logs_ui, raw_terminal, script_vina):
    config = pacote_docking.get("config", {})
    pasta_base = config.get("output_dir", "").strip() if config.get("output_dir") else ""
    caminho_padrao = os.path.normpath(os.path.join(os.path.expanduser("~"), "MolPAS"))
    if not pasta_base:
        pasta_base = caminho_padrao
    pasta_base = os.path.normpath(pasta_base)
    try:
        os.makedirs(pasta_base, exist_ok=True)
    except Exception:
        pasta_base = caminho_padrao
        try: os.makedirs(pasta_base, exist_ok=True)
        except Exception: pass

    data_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    caminho_raiz = os.path.normpath(os.path.join(pasta_base, f"Docking_{data_str}"))
    os.makedirs(caminho_raiz, exist_ok=True)

    rec_payload = pacote_docking.get("receptor_payload", "")
    with open(os.path.normpath(os.path.join(caminho_raiz, "receptor.pdbqt")), "w", encoding="utf-8") as f:
        f.write(rec_payload)

    if config.get("save_log", True):
        ext = config.get("log_format", ".txt")
        for nome_arq, texto in [("system_log", logs_ui), ("raw_terminal", raw_terminal), ("vina_script", script_vina)]:
            with open(os.path.normpath(os.path.join(caminho_raiz, f"{nome_arq}{ext}")), "w", encoding="utf-8") as f:
                f.write(texto)

    salvar_tabela = config.get("save_table", True)
    formato_tabela = config.get("table_format", ".csv")
    extensao_poses = config.get("save_poses_ext", ".pdbqt")
    formato_poses = config.get("save_poses_format", "Multiple files")
    mols_gabarito = pacote_docking.get("mols_gabarito", {})
    mol_ref = pacote_docking.get("mol_referencia")
    flex_res_list = config.get("flexible_residues", []) if config.get("flexible_residues_enabled") else []

    linhas_csv = [["Ligand", "Run", "Pose", "Seed", "Affinity (kcal/mol)", "Vina RMSD", "RMSD"]]
    dados_complexo = {
        "type": "complex_build",
        "receptor": {"nome": "receptor.pdbqt", "conteudo": rec_payload, "formato": "pdbqt"},
        "poses": []
    }
    logs_coletados = []
    melhores_linhas_flex = None
    todas_linhas_flex = []

    for ligante, runs in dados_poses.items():
        nome_limpo = ligante.replace(".pdbqt", "").replace(".mol2", "").replace(".sdf", "")
        nome_pasta_ligante = sanitizar_nome_arquivo(nome_limpo)
        pasta_ligante = os.path.normpath(os.path.join(caminho_raiz, nome_pasta_ligante))
        os.makedirs(pasta_ligante, exist_ok=True)

        texto_single_file = ""
        fallback_ativado = False
        gabarito_atual = (
            mols_gabarito.get(nome_limpo) or mols_gabarito.get(ligante) or
            mols_gabarito.get(f"{nome_limpo}_Prep") or mols_gabarito.get(f"{ligante}_Prep")
        )

        poses_ordenadas = sorted(
            ((r_idx, p) for r_idx, lista_p in runs.items() for p in lista_p),
            key=lambda item: (item[1]["affinity"], item[0], item[1]["pose"])
        )
        for run_idx, p in poses_ordenadas:
            pose_rank = p["pose"]
            nome_pose_atual = f"{nome_limpo}_run{run_idx}_pose{pose_rank}"
            conteudo_salvar = p["pdbqt_text"]
            extensao_final = ".pdbqt"
            true_rmsd_str = "N/A"

            resultado = None
            if extensao_poses == ".sdf" or mol_ref:
                resultado = vestir_mol_original(
                    p["pdbqt_text"], nome_pose_atual, p["affinity"], p["rmsd"],
                    gabarito_atual, mol_ref, flex_res_list=flex_res_list
                )

            if resultado:
                bloco_sdf, val_true_rmsd, msg_aviso, flex_lines = resultado
                if msg_aviso:
                    logs_coletados.append(msg_aviso)
                if flex_lines:
                    if melhores_linhas_flex is None:
                        melhores_linhas_flex = flex_lines
                    todas_linhas_flex.append(f"MODEL {p.get('pose', 1)}\n" + "\n".join(flex_lines) + "\nENDMDL\n")

                if extensao_poses == ".sdf":
                    if bloco_sdf:
                        conteudo_salvar = bloco_sdf
                        extensao_final = ".sdf"
                    else:
                        fallback_ativado = True
                if val_true_rmsd is not None:
                    true_rmsd_str = f"{val_true_rmsd:.3f}"

            p["true_rmsd_str"] = true_rmsd_str
            linhas_csv.append([
                ligante, run_idx, p["pose"], p["seed"],
                f"{p['affinity']:.3f}", f"{p['rmsd']:.3f}", true_rmsd_str
            ])

            dados_complexo["poses"].append({
                "nome": nome_pose_atual,
                "conteudo": conteudo_salvar,
                "formato": extensao_final.replace(".", ""),
                "affinity": p["affinity"],
                "rmsd": true_rmsd_str
            })

            if formato_poses == "Multiple files":
                nome_arq = sanitizar_nome_arquivo(nome_pose_atual)
                caminho_p = os.path.normpath(os.path.join(pasta_ligante, f"{nome_arq}{extensao_final}"))
                with open(caminho_p, "w", encoding="utf-8") as f:
                    f.write(conteudo_salvar)
            else:
                texto_single_file += conteudo_salvar + ("\n" if extensao_final == ".pdbqt" else "")

        if formato_poses == "Single file" and texto_single_file:
            ext_single = ".sdf" if (extensao_poses == ".sdf" and not fallback_ativado) else ".pdbqt"
            caminho_s = os.path.normpath(os.path.join(pasta_ligante, f"{nome_pasta_ligante}_all_poses{ext_single}"))
            with open(caminho_s, "w", encoding="utf-8") as f:
                f.write(texto_single_file)

    if melhores_linhas_flex:
        rec_atualizado = atualizar_receptor_com_flex(rec_payload, melhores_linhas_flex)
        dados_complexo["receptor"]["conteudo"] = rec_atualizado
        caminho_rec_docked = os.path.normpath(os.path.join(caminho_raiz, "receptor_docked_flex.pdbqt"))
        with open(caminho_rec_docked, "w", encoding="utf-8") as f:
            f.write(rec_atualizado)

    if todas_linhas_flex:
        caminho_flex_out = os.path.normpath(os.path.join(caminho_raiz, "flexible_residues_poses.pdbqt"))
        with open(caminho_flex_out, "w", encoding="utf-8") as f:
            f.write("\n".join(todas_linhas_flex))

    if salvar_tabela:
        try:
            import pandas as pd
            df = pd.DataFrame(linhas_csv[1:], columns=linhas_csv[0])
            caminho_tab = os.path.normpath(os.path.join(caminho_raiz, "results_summary.xlsx" if formato_tabela == ".xlsx" else "results_summary.csv"))
            if formato_tabela == ".xlsx":
                df.to_excel(caminho_tab, index=False)
            else:
                df.to_csv(caminho_tab, index=False)
        except Exception:
            caminho_tab = os.path.normpath(os.path.join(caminho_raiz, "results_summary.csv"))
            with open(caminho_tab, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows(linhas_csv)

    caminho_complexo = os.path.normpath(os.path.join(caminho_raiz, f"Complex_Build_{data_str}.mpas"))
    with open(caminho_complexo, "w", encoding="utf-8") as f:
        json.dump(dados_complexo, f, indent=4)

    if config.get("save_mpas", True):
        gabaritos_texto = {nome: (mol if isinstance(mol, str) else Chem.MolToMolBlock(mol)) for nome, mol in mols_gabarito.items()}
        dados_mpas = {
            "metadata": {"software": "MolPAS", "module": "Molecular Docking", "date": data_str},
            "workspace_state": {"receptor_payload": pacote_docking.get("receptor_payload", ""), "ligantes_payloads": pacote_docking.get("ligantes_payloads", {}), "gabaritos_sdf": gabaritos_texto},
            "calculation_setup": config,
            "results_data": {"poses_tabela": linhas_csv, "logs": {"system": logs_ui, "terminal": raw_terminal, "script": script_vina}}
        }
        with open(os.path.normpath(os.path.join(caminho_raiz, f"Docking_Project_{data_str}.mpas")), "w", encoding="utf-8") as f:
            json.dump(dados_mpas, f, indent=4)

    return {
        "pasta": caminho_raiz,
        "complexo_mpas": caminho_complexo,
        "avisos_ui": logs_coletados
    }
