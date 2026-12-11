import os
import sys
import json
import types
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QGroupBox, QWidget,
                             QLabel, QComboBox, QTreeWidget, QTreeWidgetItem, QStackedWidget,
                             QFrame, QFileDialog, QMessageBox, QApplication)
from viewer.view import Simple3DViewer
from menubar.dock_menu.docking_config import WidgetConfigDocking
from menubar.dock_menu.docking_execute import JanelaExecucaoDocking

STYLE_BTN_BLUE = (
    "QPushButton { font-weight: bold; font-size: 14px; background-color: #2b78e4; "
    "color: white; border-radius: 5px; } QPushButton:hover { background-color: #1e5aab; }"
)
STYLE_BTN_GRAY = (
    "QPushButton { font-weight: bold; background-color: #e0e0e0; color: #333; "
    "border: 1px solid #ccc; border-radius: 4px; padding: 5px; } QPushButton:hover { background-color: #d6d6d6; }"
)

class JanelaDocking(QDialog):
    def __init__(self, receptor_nome, ligantes, cavidades, mols_referencia=None, parent=None):
        super().__init__(parent)
        self.mols_referencia = mols_referencia or {}
        self.receptor_atual = receptor_nome
        self.receptor_payload = None
        self.ligantes_adicionais = {}
        self.atualizar_titulo()
        self.resize(950, 650)
        self.layout_principal = QVBoxLayout(self)
        
        self.stacked_widget = QStackedWidget()
        self.layout_principal.addWidget(self.stacked_widget)
        
        self.pagina_1 = QWidget()
        self.pagina_2 = WidgetConfigDocking()
        self._construir_pagina_1(ligantes)
        if cavidades:
            self.pagina_2.carregar_cavidades(cavidades)
        self.stacked_widget.addWidget(self.pagina_1)
        self.stacked_widget.addWidget(self.pagina_2)
        
        layout_botao = QHBoxLayout()
        self.btn_next = QPushButton("Next")
        self.btn_next.setMinimumHeight(40)
        self.btn_next.setFixedWidth(300)
        self.btn_next.setStyleSheet(STYLE_BTN_BLUE)
        layout_botao.addStretch()
        layout_botao.addWidget(self.btn_next)
        layout_botao.addStretch()
        self.layout_principal.addLayout(layout_botao)
        self.btn_next.clicked.connect(self.ir_para_proxima_pagina)

    def atualizar_titulo(self, novo_nome=None):
        if novo_nome:
            self.receptor_atual = novo_nome
        self.setWindowTitle(f"Molecular Docking - {self.receptor_atual}" if self.receptor_atual else "Molecular Docking - Setup")

    def _construir_pagina_1(self, ligantes):
        layout = QVBoxLayout(self.pagina_1)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout_selecao = QHBoxLayout()
        
        grupo_rec = QGroupBox("Receptor Viewer")
        layout_rec = QVBoxLayout(grupo_rec)
        self.frame_3d = QFrame()
        self.frame_3d.setStyleSheet("background-color: #eaeaea; border: 1px solid #ccc; border-radius: 3px;")
        self.layout_esq_interno = QVBoxLayout(self.frame_3d)
        self.layout_esq_interno.setContentsMargins(0, 0, 0, 0)
        layout_rec.addWidget(self.frame_3d)
        layout_selecao.addWidget(grupo_rec, stretch=5)
        
        layout_dir = QVBoxLayout()
        grupo_lig = QGroupBox("1. Select Ligands")
        layout_lig = QVBoxLayout(grupo_lig)
        self.arvore_ligantes = QTreeWidget()
        self.arvore_ligantes.setHeaderHidden(True)
        self.no_todos_ligantes = QTreeWidgetItem(["All Ligands"])
        self.no_todos_ligantes.setFlags(self.no_todos_ligantes.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsAutoTristate)
        self.no_todos_ligantes.setCheckState(0, Qt.CheckState.Checked)
        self.arvore_ligantes.addTopLevelItem(self.no_todos_ligantes)
        for lig in ligantes:
            no = QTreeWidgetItem(self.no_todos_ligantes, [lig])
            no.setFlags(no.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            no.setCheckState(0, Qt.CheckState.Checked)
        self.no_todos_ligantes.setExpanded(True)
        layout_lig.addWidget(self.arvore_ligantes)
        layout_dir.addWidget(grupo_lig, stretch=1)
        
        grupo_extra = QGroupBox("2. Extra Files")
        layout_extra = QHBoxLayout(grupo_extra)
        self.btn_import_files = QPushButton("Import Files")
        self.btn_import_files.setStyleSheet(STYLE_BTN_GRAY)
        self.btn_import_files.clicked.connect(self.importar_arquivos_inteligente)
        layout_extra.addWidget(self.btn_import_files)
        layout_dir.addWidget(grupo_extra)
        layout_selecao.addLayout(layout_dir, stretch=4)
        layout.addLayout(layout_selecao)
        
        linha = QFrame()
        linha.setFrameShape(QFrame.Shape.HLine)
        linha.setFrameShadow(QFrame.Shadow.Plain)
        linha.setStyleSheet("border-top: 1px solid #dcdcdc; margin-top: 5px; margin-bottom: 2px;")
        layout.addWidget(linha)
        
        layout_rmsd = QHBoxLayout()
        self.combo_rmsd = QComboBox()
        self.combo_rmsd.setMinimumWidth(250)
        self.combo_rmsd.addItem("None")
        self.combo_rmsd.addItems(ligantes)
        layout_rmsd.addWidget(QLabel("Reference ligand (for RMSD calculations):"))
        layout_rmsd.addWidget(self.combo_rmsd)
        layout_rmsd.addStretch()
        layout.addLayout(layout_rmsd)
        self.combo_rmsd.currentTextChanged.connect(self._ao_mudar_referencia_rmsd)

    def set_3d_viewer(self, widget_viewer):
        for i in reversed(range(self.layout_esq_interno.count())):
            widget = self.layout_esq_interno.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        self.viewer_3d = widget_viewer
        self.layout_esq_interno.addWidget(widget_viewer)

    # Restaura receptor, ligantes e parametros a partir de estrutura .mpas
    def carregar_dados_mpas(self, dados, nome_padrao="Receptor_From_Project", mostrar_aviso=False):
        if not isinstance(dados, dict):
            return False
        metadata = dados.get("metadata", {})
        tipo_projeto = dados.get("type")
        if isinstance(metadata, dict) and metadata.get("module") == "Molecular Docking":
            workspace = dados.get("workspace_state", {})
            rec_payload = workspace.get("receptor_payload", "")
            if rec_payload:
                self._processar_receptor_importado(nome_padrao, rec_payload)
            for nome_lig, payload_lig in workspace.get("ligantes_payloads", {}).items():
                self._processar_ligante_importado(nome_lig, payload_lig)
            self.mols_gabarito_restaurados = workspace.get("gabaritos_sdf", {})
            self.pagina_2.carregar_setup(dados.get("calculation_setup", {}))
            if mostrar_aviso:
                QMessageBox.information(self, "Project Restored", "Docking project loaded successfully!")
            return True
        if tipo_projeto == "protein_receptor":
            rec_info = dados.get("receptor", {})
            if rec_info.get("pdbqt_payload"):
                self._processar_receptor_importado(rec_info.get("nome", nome_padrao), rec_info["pdbqt_payload"])
            return True
        if tipo_projeto == "ligand_batch":
            if not hasattr(self, "mols_gabarito_restaurados"):
                self.mols_gabarito_restaurados = {}
            for lig in dados.get("ligantes", []):
                if lig.get("nome") and lig.get("pdbqt"):
                    self._processar_ligante_importado(lig["nome"], lig["pdbqt"])
                    if lig.get("sdf_block"):
                        self.mols_gabarito_restaurados[lig["nome"]] = lig["sdf_block"]
            return True
        return False

    def importar_arquivos_inteligente(self):
        caminhos, _ = QFileDialog.getOpenFileNames(
            self, "Import Docking Files", "", "Prepared Files (*.pdbqt *.mpas)"
        )
        if not caminhos:
            return
        try:
            for caminho in caminhos:
                nome_arquivo = os.path.basename(caminho)
                if caminho.lower().endswith('.mpas'):
                    with open(caminho, 'r', encoding='utf-8') as f:
                        dados = json.load(f)
                    self.carregar_dados_mpas(dados, "Receptor_From_Project", mostrar_aviso=True)
                elif caminho.lower().endswith('.pdbqt'):
                    with open(caminho, 'r', encoding='utf-8') as f:
                        conteudo = f.read()
                    atom_count = sum(1 for l in conteudo.splitlines() if l.startswith("ATOM"))
                    if atom_count > 50:
                        self._processar_receptor_importado(nome_arquivo, conteudo)
                    else:
                        self._processar_ligante_importado(nome_arquivo, conteudo)
        except Exception as e:
            QMessageBox.critical(self, "Import Error", f"Failed to process files:\n{str(e)}")

    def _processar_receptor_importado(self, nome, payload):
        self.receptor_payload = payload
        self.atualizar_titulo(nome)
        if hasattr(self, 'pagina_2'):
            self.pagina_2.set_receptor_dados(payload, getattr(self, 'receptor_repaired_pdb', ''))
        viewer = Simple3DViewer()
        viewer.carregar_moleculas([types.SimpleNamespace(conteudo=payload, formato="pdbqt")])
        viewer.page().runJavaScript("""
            setTimeout(() => {
                visualizador.setStyle({}, {cartoon: {color: 'spectrum'}});
                visualizador.zoomTo();
                visualizador.render();
            }, 200);
        """)
        self.set_3d_viewer(viewer)
        self.btn_next.setEnabled(True)
        self.btn_next.setStyleSheet(STYLE_BTN_BLUE)

    def _processar_ligante_importado(self, nome, payload):
        self.ligantes_adicionais[nome] = payload
        itens = self.arvore_ligantes.findItems(nome, Qt.MatchFlag.MatchExactly | Qt.MatchFlag.MatchRecursive)
        if not itens:
            no = QTreeWidgetItem(self.no_todos_ligantes, [nome])
            no.setFlags(no.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            no.setCheckState(0, Qt.CheckState.Checked)
            self.combo_rmsd.addItem(nome)

    def _ao_mudar_referencia_rmsd(self, texto):
        if hasattr(self, "pagina_2"):
            self.pagina_2.definir_filtros_padrao(texto == "None")

    def ir_para_proxima_pagina(self):
        if self.stacked_widget.currentIndex() == 0:
            self.stacked_widget.setCurrentIndex(1)
            self.btn_next.setText("Start Docking")
            self.btn_next.setStyleSheet(STYLE_BTN_BLUE)
        else:
            self.iniciar_docking_backend()

    def iniciar_docking_backend(self):
        ligantes_selecionados = [
            self.no_todos_ligantes.child(i).text(0)
            for i in range(self.no_todos_ligantes.childCount())
            if self.no_todos_ligantes.child(i).checkState(0) == Qt.CheckState.Checked
        ]
        if not ligantes_selecionados:
            QMessageBox.warning(self, "Warning", "Please select at least one ligand to dock.")
            self.stacked_widget.setCurrentIndex(0)
            self.btn_next.setText("Next")
            return
            
        config_geral = self.pagina_2.obter_configuracoes()
        mols_gabarito_finais = {}
        if hasattr(self, 'mols_gabarito_vivas'):
            mols_gabarito_finais.update(self.mols_gabarito_vivas)
        if hasattr(self, 'mols_gabarito_restaurados'):
            mols_gabarito_finais.update(self.mols_gabarito_restaurados)
            
        nome_referencia = self.combo_rmsd.currentText()
        mol_ref_escolhida = mols_gabarito_finais.get(nome_referencia) if nome_referencia != "None" else None
        
        pacote_docking = {
            "receptor_nome": self.receptor_atual,
            "receptor_payload": self.receptor_payload,
            "receptor_repaired_pdb": getattr(self, 'receptor_repaired_pdb', ''),
            "ligantes_selecionados": ligantes_selecionados,
            "ligantes_payloads": self.ligantes_adicionais,
            "referencia_rmsd": self.combo_rmsd.currentText(),
            "mol_referencia": mol_ref_escolhida,
            "config": config_geral,
            "mols_gabarito": mols_gabarito_finais
        }
        
        janela_exec = JanelaExecucaoDocking(config_geral, parent=self.parent())
        janela_exec.pacote_docking = pacote_docking
        self.hide()
        janela_exec.exec()
        self.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    janela = JanelaDocking("3i06_receptor.pdbqt", ["ligand_1.pdbqt", "ligand_2.pdbqt"], [])
    janela.show()
    sys.exit(app.exec())
