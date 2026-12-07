import re
import os
import json
from PyQt6.QtWidgets import QFileDialog, QMessageBox

try:
    from rdkit import Chem
except ImportError:
    pass # A validação principal do RDKit já é feita na UI

def exportar_ligantes_preparados(janela, resultados):
    """
    Exporta uma lista de resultados de ligantes preparados.
    Salva os PDBQTs individuais e gera o arquivo de projeto .mpas.
    """
    diretorio = QFileDialog.getExistingDirectory(janela, "Select Folder to Save PDBQT and MPAS files")
    
    if not diretorio:
        return 
        
    try:
        dados_mpas = {
            "app_version": "1.0",
            "type": "ligand_batch",
            "ligantes": []
        }
        
        for res in resultados:
            nome_ligante = res['nome_original']
            texto_pdbqt = res['pdbqt']
            mol_rdkit = res['mol_rdkit']
            
            # ==========================================
            # CORREÇÃO: Troca ":", "/", etc por "_" para o Windows aceitar
            # Ex: "NAD A:500" vira "NAD A_500"
            # ==========================================
            nome_seguro = re.sub(r'[\\/*?:"<>|]', "_", nome_ligante)
            
            # 1. Salvar o arquivo PDBQT individual usando o nome seguro
            caminho_pdbqt = os.path.join(diretorio, f"{nome_seguro}.pdbqt")
            with open(caminho_pdbqt, "w", encoding="utf-8") as f:
                f.write(texto_pdbqt)
                
            # 2. Gerar bloco SDF (preserva as coordenadas 3D) para o MPAS
            try:
                sdf_block = Chem.MolToMolBlock(mol_rdkit)
            except Exception:
                sdf_block = ""
                
            # Adiciona ao dicionário que será o nosso .mpas (aqui podemos manter o nome original)
            dados_mpas["ligantes"].append({
                "nome": nome_ligante,
                "pdbqt": texto_pdbqt,
                "sdf_block": sdf_block,
                "is_prepared": True
            })
            
        # 3. Salvar o arquivo de projeto (.mpas)
        caminho_mpas = os.path.join(diretorio, "docking_ligands.mpas")
        with open(caminho_mpas, "w", encoding="utf-8") as f:
            json.dump(dados_mpas, f, indent=4)
            
        QMessageBox.information(
            janela, 
            "Export Successful", 
            f"Successfully exported {len(resultados)} .pdbqt files and 'docking_ligands.mpas' to:\n{diretorio}"
        )
        
    except Exception as e:
        QMessageBox.critical(janela, "Export Error", f"An error occurred while saving files:\n{str(e)}")


def exportar_proteina_preparada(janela, resultado_proteina):
    """
    Exporta a proteína preparada (salvando apenas o PDBQT e o arquivo de projeto .mpas).
    """
    diretorio = QFileDialog.getExistingDirectory(janela, "Select Folder to Save Receptor Files")
    
    if not diretorio:
        return # Usuário cancelou
        
    try:
        nome_original = resultado_proteina["nome_original"]
        pdbqt_payload = resultado_proteina["pdbqt_payload"]
            
        # 1. Salvar o arquivo PDBQT (pronto para o AutoDock)
        caminho_pdbqt = os.path.join(diretorio, f"{nome_original}_receptor.pdbqt")
        with open(caminho_pdbqt, "w", encoding="utf-8") as f:
            f.write(pdbqt_payload)
            
        # 2. Salvar o arquivo de projeto (.mpas) contendo apenas o PDBQT
        dados_mpas = {
            "app_version": "1.0",
            "type": "protein_receptor",
            "receptor": {
                "nome": nome_original,
                "pdbqt_payload": pdbqt_payload,
                "is_prepared": True
            }
        }
        
        caminho_mpas = os.path.join(diretorio, f"{nome_original}_receptor.mpas")
        with open(caminho_mpas, "w", encoding="utf-8") as f:
            json.dump(dados_mpas, f, indent=4)
            
        QMessageBox.information(
            janela, 
            "Export Successful", 
            f"Successfully exported .pdbqt and .mpas to:\n{diretorio}"
        )
        
    except Exception as e:
        QMessageBox.critical(janela, "Export Error", f"An error occurred while saving files:\n{str(e)}")