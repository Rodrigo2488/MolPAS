import os
import json
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QMessageBox
from menubar.file_menu.recentes import adicionar_recente

# Identifica o modulo de destino de um dicionario .mpas
def identificar_mpas(dados):
    if not isinstance(dados, dict):
        return None
    if dados.get("type") == "complex_build":
        return "complex_build"
    meta = dados.get("metadata")
    if isinstance(meta, dict) and meta.get("module") == "Molecular Docking":
        return "docking"
    if dados.get("type") in ("protein_receptor", "ligand_batch"):
        return "docking"
    return None

# Abre um arquivo .mpas diretamente em seu espaco dedicado
def abrir_mpas(window, caminho):
    nome_arq = os.path.basename(caminho)
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
    except Exception as e:
        QMessageBox.warning(window, "Invalid MPAS File", f"Could not read project file '{nome_arq}':\n{e}")
        return False

    tipo = identificar_mpas(dados)
    if tipo == "complex_build":
        from menubar.tool_menu.build_complex_ui import BuildComplexTab
        aba = BuildComplexTab(window)
        window.protein_view("Build Complex", aba)
        aba.importar_arquivos([caminho])
        adicionar_recente(window, caminho)
        return True

    if tipo == "docking":
        from menubar.dock_menu.docking_ui import JanelaDocking
        adicionar_recente(window, caminho)
        janela = JanelaDocking("No Receptor Ready", [], [], parent=window)
        nome_base = os.path.splitext(nome_arq)[0]
        janela.carregar_dados_mpas(dados, nome_padrao=nome_base, mostrar_aviso=False)
        if not janela.receptor_payload:
            lbl = QLabel("No prepared receptor found.\n\nPlease use 'Import Files' to load a structure.")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("QLabel { background-color: #eaeaea; color: #d32f2f; font-size: 16px; font-weight: bold; border: 2px dashed #cccccc; }")
            janela.set_3d_viewer(lbl)
            janela.btn_next.setEnabled(False)
            janela.btn_next.setStyleSheet("QPushButton { font-weight: bold; font-size: 14px; background-color: #cccccc; color: #666666; border-radius: 5px; }")
        janela.exec()
        viewer = getattr(janela, "viewer_3d", None)
        if viewer is not None and hasattr(viewer, "setPage"):
            try:
                viewer.setPage(None)
                viewer.deleteLater()
            except Exception:
                pass
        return True

    QMessageBox.warning(window, "Unsupported MPAS Format", f"'{nome_arq}' is not a recognized Docking Project or Complex Builder file.")
    return False
