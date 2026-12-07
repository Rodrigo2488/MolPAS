from menubar.tool_menu.rmsd import calcular_rmsd
from menubar.file_menu.open_file import open_file
from menubar.tool_menu.rmsd_config import RMSDConfig
from menubar.tool_menu.rmsd_view import RMSDResultTab
from menubar.tool_menu.rmsd_extractor import (coletar_estruturas_workspace, ItemEstrutura)
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,QComboBox, QCheckBox, 
                             QPushButton, QGroupBox, QMessageBox, QFrame)

class JanelaConfigRMSD(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.setWindowTitle("Calculate RMSD – Molecular Structure Alignment")
        self.resize(580, 520)

        self.estruturas_disponiveis = coletar_estruturas_workspace(parent)
        self.estruturas_importadas = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        lbl_titulo = QLabel("<b>Molecular Root-Mean-Square Deviation (RMSD)</b>")
        lbl_titulo.setStyleSheet("font-size: 15px; color: #2b78e4;")
        layout.addWidget(lbl_titulo)

        # Banner explicativo de benchmarks
        banner = QFrame()
        banner.setStyleSheet(
            "QFrame { background-color: #eef4fd; border: 1px solid #b8d0f7; "
            "border-radius: 5px; padding: 2px; }"
        )
        banner_layout = QHBoxLayout(banner)
        banner_layout.setContentsMargins(10, 7, 10, 7)
        banner_layout.setSpacing(8)

        lbl_icon = QLabel("ℹ")
        lbl_icon.setStyleSheet("font-size: 14px; color: #2b78e4; border: none;")
        lbl_icon.setFixedWidth(18)
        banner_layout.addWidget(lbl_icon)

        lbl_banner_text = QLabel(
            "RMSD measures atomic displacement between conformations of the same molecule. "
            "In docking benchmarks (CASF/DUD-E), <b>RMSD ≤ 2.0 Å</b> defines docking success "
            "and requires <b>In-Situ mode (no superposition)</b>. Select reference and target ligands."
        )
        lbl_banner_text.setStyleSheet("font-size: 11px; color: #2c3e50; border: none; line-height: 1.4;")
        lbl_banner_text.setWordWrap(True)
        banner_layout.addWidget(lbl_banner_text, stretch=1)
        layout.addWidget(banner)

        # Grupo: Seleção de ligantes
        grupo_selecao = QGroupBox("Ligand Selection")
        grupo_selecao.setStyleSheet("""
            QGroupBox { font-weight: bold; font-size: 11px; color: #333; margin-top: 8px; }
            QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 4px; }
        """)
        layout_sel = QVBoxLayout(grupo_selecao)
        layout_sel.setContentsMargins(12, 14, 12, 12)
        layout_sel.setSpacing(10)

        layout_sel.addWidget(QLabel("<b>Reference Ligand  (Static / Crystal):</b>"))
        h_ref = QHBoxLayout()
        self.combo_ref = QComboBox()
        self.combo_ref.setMinimumHeight(28)
        h_ref.addWidget(self.combo_ref, stretch=8)

        btn_import_ref = QPushButton("Import…")
        btn_import_ref.setStyleSheet("padding: 4px 8px; font-size: 11px;")
        btn_import_ref.clicked.connect(lambda: self._importar_arquivo(is_ref=True))
        h_ref.addWidget(btn_import_ref, stretch=2)
        layout_sel.addLayout(h_ref)

        layout_sel.addWidget(QLabel("<b>Target Ligand  (Mobile / Docking Pose):</b>"))
        h_prb = QHBoxLayout()
        self.combo_prb = QComboBox()
        self.combo_prb.setMinimumHeight(28)
        h_prb.addWidget(self.combo_prb, stretch=8)

        btn_import_prb = QPushButton("Import…")
        btn_import_prb.setStyleSheet("padding: 4px 8px; font-size: 11px;")
        btn_import_prb.clicked.connect(lambda: self._importar_arquivo(is_ref=False))
        h_prb.addWidget(btn_import_prb, stretch=2)
        layout_sel.addLayout(h_prb)
        layout.addWidget(grupo_selecao)

        # Grupo: Parâmetros científicos
        grupo_params = QGroupBox("Calculation Parameters")
        grupo_params.setStyleSheet("""
            QGroupBox { font-weight: bold; font-size: 11px; color: #333; margin-top: 6px; }
            QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 4px; }
        """)
        layout_params = QVBoxLayout(grupo_params)
        layout_params.setContentsMargins(12, 14, 12, 12)
        layout_params.setSpacing(8)

        # Padrão: Desmarcado (In-situ pose RMSD para validação de docking)
        self.chk_align = QCheckBox("Superimpose coordinates via Kabsch algorithm (shape similarity only)")
        self.chk_align.setChecked(False)
        self.chk_align.setToolTip(
            "Unchecked (Standard for docking): Evaluates the ligand pose directly at its spatial\n"
            "position inside the binding site (in-situ). Necessary for CASF/DUD-E benchmark validation.\n\n"
            "Checked: Roto-translates the mobile ligand onto the reference, evaluating internal\n"
            "conformational similarity regardless of pocket position."
        )
        layout_params.addWidget(self.chk_align)

        self.chk_heavy_only = QCheckBox("Heavy atoms only — exclude hydrogens (recommended)")
        self.chk_heavy_only.setChecked(True)
        self.chk_heavy_only.setToolTip(
            "Checked (default): Evaluates RMSD over non-hydrogen atoms only (standard in medicinal chemistry).\n"
            "Hydrogens are still preserved and oriented in the exported aligned file.\n\n"
            "Unchecked: Requires explicit hydrogens in both structures."
        )
        layout_params.addWidget(self.chk_heavy_only)

        self.chk_symmetry = QCheckBox("Account for chemical symmetry and topological automorphisms")
        self.chk_symmetry.setChecked(True)
        self.chk_symmetry.setToolTip(
            "Checked: Evaluates all equivalent atom-mapping permutations (e.g. symmetric phenyl rings)\n"
            "to prevent artificial RMSD inflation caused by atom index order.\n\n"
            "Unchecked: Uses direct 1-to-1 atom index matching if identical."
        )
        layout_params.addWidget(self.chk_symmetry)

        self.chk_chirality = QCheckBox("Audit stereocenters for chiral inversion")
        self.chk_chirality.setChecked(True)
        self.chk_chirality.setToolTip(
            "Warns if docking inverted any chiral stereocenter relative to the reference."
        )
        layout_params.addWidget(self.chk_chirality)

        layout.addWidget(grupo_params)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setFrameShadow(QFrame.Shadow.Sunken)
        sep.setStyleSheet("color: #d0d0d0;")
        layout.addWidget(sep)
        layout.addStretch()

        # Botões de ação
        layout_botoes = QHBoxLayout()
        layout_botoes.addStretch()

        btn_cancelar = QPushButton("Cancel")
        btn_cancelar.setStyleSheet("padding: 7px 16px; font-size: 12px;")
        btn_cancelar.clicked.connect(self.reject)
        layout_botoes.addWidget(btn_cancelar)

        self.btn_calcular = QPushButton("Calculate RMSD")
        self.btn_calcular.setMinimumHeight(36)
        self.btn_calcular.setStyleSheet("""
            QPushButton {
                font-weight: bold; font-size: 13px; background-color: #2b78e4;
                color: white; border-radius: 4px; padding: 7px 22px;
            }
            QPushButton:hover { background-color: #1e5aab; }
            QPushButton:disabled { background-color: #a0c4f2; }
        """)
        self.btn_calcular.clicked.connect(self.executar_calculo)
        layout_botoes.addWidget(self.btn_calcular)
        layout.addLayout(layout_botoes)

        self._atualizar_combos()

    def _atualizar_combos(self):
        todas = self.estruturas_disponiveis + self.estruturas_importadas

        self.combo_ref.clear()
        self.combo_prb.clear()

        if not todas:
            self.combo_ref.addItem("No ligands found in workspace (use Import…)")
            self.combo_prb.addItem("No ligands found in workspace (use Import…)")
            self.combo_ref.setEnabled(False)
            self.combo_prb.setEnabled(False)
            self.btn_calcular.setEnabled(False)
            return

        self.combo_ref.setEnabled(True)
        self.combo_prb.setEnabled(True)
        self.btn_calcular.setEnabled(True)

        for est in todas:
            self.combo_ref.addItem(est.label, est)
            self.combo_prb.addItem(est.label, est)

        if len(todas) > 1:
            self.combo_prb.setCurrentIndex(1)

    def _importar_arquivo(self, is_ref: bool):
        moleculas = open_file(self, window_name="Import Ligand (*.sdf, *.mol, *.mol2, *.pdb, *.pdbqt)")
        if not moleculas:
            return

        formatos_permitidos = {'sdf', 'mol', 'mol2', 'pdb', 'pdbqt'}
        adicionados = 0
        for reg in moleculas:
            fmt = reg.formato.lower()
            if fmt not in formatos_permitidos:
                QMessageBox.warning(
                    self, "Invalid Format",
                    f"'{reg.nome}.{reg.formato}' is not a valid ligand file.\n"
                    f"Supported formats: *.sdf, *.mol, *.mol2, *.pdb, *.pdbqt."
                )
                continue

            item = ItemEstrutura(
                label=f"[Imported] {reg.nome} ({fmt.upper()})",
                nome=reg.nome,
                conteudo=reg.conteudo,
                formato=fmt,
                origem="import"
            )
            self.estruturas_importadas.append(item)
            adicionados += 1

        if adicionados > 0:
            self._atualizar_combos()
            ultimo_idx = self.combo_ref.count() - 1
            if is_ref:
                self.combo_ref.setCurrentIndex(ultimo_idx)
            else:
                self.combo_prb.setCurrentIndex(ultimo_idx)

    def executar_calculo(self):
        est_ref = self.combo_ref.currentData()
        est_prb = self.combo_prb.currentData()

        if not est_ref or not est_prb:
            QMessageBox.warning(
                self, "Invalid Selection",
                "Please select both a reference ligand and a target ligand."
            )
            return

        config = RMSDConfig(
            align=self.chk_align.isChecked(),
            heavy_atoms_only=self.chk_heavy_only.isChecked(),
            symmetry=self.chk_symmetry.isChecked(),
            check_chirality=self.chk_chirality.isChecked()
        )

        self.btn_calcular.setEnabled(False)
        self.btn_calcular.setText("Calculating…")

        try:
            resultado = calcular_rmsd(est_ref, est_prb, config)

            if self.parent_window:
                aba_resultado = RMSDResultTab(
                    resultado=resultado,
                    ref_nome=est_ref.nome,
                    prb_nome=est_prb.nome,
                    parent=self.parent_window
                )
                titulo_aba = f"RMSD: {est_ref.nome[:10]} vs {est_prb.nome[:10]}"
                self.parent_window.protein_view(titulo_aba, aba_resultado)

            self.accept()

        except ValueError as ve:
            QMessageBox.warning(self, "RMSD Validation", str(ve))
            self.btn_calcular.setEnabled(True)
            self.btn_calcular.setText("Calculate RMSD")
        except Exception as e:
            QMessageBox.critical(self, "Calculation Error", f"Failed to compute RMSD:\n\n{str(e)}")
            self.btn_calcular.setEnabled(True)
            self.btn_calcular.setText("Calculate RMSD")


def iniciar_calculo_rmsd(window):
    janela = JanelaConfigRMSD(window)
    janela.exec()
