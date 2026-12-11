import os
import multiprocessing
from PyQt6.QtCore import (Qt, QLocale)
from menubar.dock_menu.docking_config_io import (extrair_dados_cavidades, coletar_configuracoes, 
                                                 aplicar_setup_config)
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, 
                             QLabel, QComboBox, QDoubleSpinBox, QSpinBox, 
                             QLineEdit, QCheckBox, QPushButton, QScrollArea, 
                             QFileDialog, QGridLayout, QFormLayout, QMessageBox)

def _criar_spin_double(locale, min_v, max_v, val, step=0.1, dec=2):
    s = QDoubleSpinBox()
    s.setLocale(locale)
    s.setRange(min_v, max_v)
    s.setDecimals(dec)
    s.setSingleStep(step)
    s.setValue(val)
    return s

def _criar_eixo(texto, spinbox):
    layout = QHBoxLayout()
    layout.setContentsMargins(0, 0, 15, 0)
    layout.setSpacing(3)
    layout.addWidget(QLabel(texto))
    layout.addWidget(spinbox)
    return layout

class WidgetConfigDocking(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._modo_rmsd = False
        self.locale_en = QLocale(QLocale.Language.English, QLocale.Country.UnitedStates)
        self.mapa_cavidades = {}
        self.residuos_flexiveis = []
        self.receptor_payload = ""
        self.receptor_repaired_pdb = ""
        
        layout_principal = QVBoxLayout(self)
        layout_principal.setContentsMargins(0, 0, 0, 0)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        container = QWidget()
        layout_container = QVBoxLayout(container)
        layout_container.setSpacing(15)
        layout_container.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        # 1. Scoring & Engine
        linha_superior = QHBoxLayout()
        grupo_engine = QGroupBox("1. Scoring Function")
        layout_engine = QFormLayout(grupo_engine)
        layout_engine.setVerticalSpacing(15)
        self.combo_scoring = QComboBox()
        self.combo_scoring.addItems(["Vina", "Vinardo", "Ad4"])
        layout_engine.addRow("Scoring:", self.combo_scoring)
        self.spin_spacing = _criar_spin_double(self.locale_en, 0.1, 1.0, 0.375, step=0.005, dec=3)
        layout_engine.addRow("Spacing (Å):", self.spin_spacing)
        self.spin_exhaustiveness = QSpinBox()
        self.spin_exhaustiveness.setRange(1, 128)
        self.spin_exhaustiveness.setValue(16)
        layout_engine.addRow("Exhaustiveness:", self.spin_exhaustiveness)
        linha_superior.addWidget(grupo_engine, stretch=1)
        
        # 2. Binding Site (Grid Box)
        grupo_grid = QGroupBox("2. Binding Site (Grid Box)")
        layout_grid = QGridLayout(grupo_grid)
        layout_grid.setVerticalSpacing(15)
        layout_grid.addWidget(QLabel("Origin:"), 0, 0)
        self.combo_cavities = QComboBox()
        self.combo_cavities.addItem("Manual Setup", None)
        layout_grid.addWidget(self.combo_cavities, 0, 1, 1, 3)
        self.combo_cavities.currentIndexChanged.connect(self.atualizar_coordenadas_cavidade)
        
        layout_grid.addWidget(QLabel("Box Center (Å):"), 1, 0)
        self.spin_cx = _criar_spin_double(self.locale_en, -999.99, 999.99, 0.0)
        self.spin_cy = _criar_spin_double(self.locale_en, -999.99, 999.99, 0.0)
        self.spin_cz = _criar_spin_double(self.locale_en, -999.99, 999.99, 0.0)
        layout_grid.addLayout(_criar_eixo("X:", self.spin_cx), 1, 1)
        layout_grid.addLayout(_criar_eixo("Y:", self.spin_cy), 1, 2)
        layout_grid.addLayout(_criar_eixo("Z:", self.spin_cz), 1, 3)
        
        layout_grid.addWidget(QLabel("Box Size (Å):"), 2, 0)
        self.spin_sx = _criar_spin_double(self.locale_en, 1.0, 120.0, 20.0)
        self.spin_sy = _criar_spin_double(self.locale_en, 1.0, 120.0, 20.0)
        self.spin_sz = _criar_spin_double(self.locale_en, 1.0, 120.0, 20.0)
        layout_grid.addLayout(_criar_eixo("X:", self.spin_sx), 2, 1)
        layout_grid.addLayout(_criar_eixo("Y:", self.spin_sy), 2, 2)
        layout_grid.addLayout(_criar_eixo("Z:", self.spin_sz), 2, 3)
        linha_superior.addWidget(grupo_grid, stretch=2)
        layout_container.addLayout(linha_superior)
        
        # 3. Advanced Configuration
        grupo_adv = QGroupBox("3. Advanced Configuration")
        layout_adv = QGridLayout(grupo_adv)
        layout_adv.setVerticalSpacing(15)
        
        # Linha 0
        layout_adv.addWidget(QLabel("Independent Runs:"), 0, 0)
        self.spin_runs = QSpinBox(); self.spin_runs.setRange(1, 50); self.spin_runs.setValue(5)
        layout_adv.addWidget(self.spin_runs, 0, 1)
        
        layout_adv.addWidget(QLabel("CPU Threads:"), 0, 2)
        self.spin_cpu = QSpinBox()
        total_th = multiprocessing.cpu_count()
        self.spin_cpu.setRange(1, total_th)
        self.spin_cpu.setValue(max(1, total_th // 2))
        self.spin_cpu.setToolTip(f"Detected {total_th} threads. Allocated half by default.")
        layout_adv.addWidget(self.spin_cpu, 0, 3)
        
        self.chk_batch = QCheckBox("Run multiple ligands concurrently")
        layout_adv.addWidget(self.chk_batch, 0, 4, 1, 2)
        
        # Linha 1
        layout_adv.addWidget(QLabel("Max Poses (per run):"), 1, 0)
        self.spin_poses_run = QSpinBox(); self.spin_poses_run.setRange(1, 20); self.spin_poses_run.setValue(5)
        layout_adv.addWidget(self.spin_poses_run, 1, 1)
        
        layout_adv.addWidget(QLabel("Max Poses (returned overall):"), 1, 2)
        self.spin_poses_ret = QSpinBox(); self.spin_poses_ret.setRange(1, 100); self.spin_poses_ret.setValue(5)
        layout_adv.addWidget(self.spin_poses_ret, 1, 3)
        
        self.chk_energy = QCheckBox("Energy Range (kcal/mol):")
        self.chk_energy.setChecked(True)
        layout_adv.addWidget(self.chk_energy, 1, 4)
        self.spin_energy = _criar_spin_double(self.locale_en, 1.0, 10.0, 3.0)
        layout_adv.addWidget(self.spin_energy, 1, 5)
        self.chk_energy.toggled.connect(self.spin_energy.setEnabled)
        
        # Linha 2
        self.chk_rmsd = QCheckBox("Ignore similar poses (RMSD <):")
        self.chk_rmsd.setChecked(True)
        layout_adv.addWidget(self.chk_rmsd, 2, 0)
        self.spin_rmsd = _criar_spin_double(self.locale_en, 0.1, 5.0, 1.0)
        layout_adv.addWidget(self.spin_rmsd, 2, 1)
        self.chk_rmsd.toggled.connect(self.spin_rmsd.setEnabled)
        
        layout_adv.addWidget(QLabel("Random Seed:"), 2, 2)
        self.line_seed = QLineEdit("Random")
        layout_adv.addWidget(self.line_seed, 2, 3)
        
        self.chk_flexible = QCheckBox("Enable Flexible Residues")
        self.btn_select_flex = QPushButton("Select Residues...")
        self.btn_select_flex.setEnabled(False)
        self.chk_flexible.toggled.connect(self.btn_select_flex.setEnabled)
        self.btn_select_flex.clicked.connect(self._abrir_dialogo_flexiveis)
        layout_adv.addWidget(self.chk_flexible, 2, 4)
        layout_adv.addWidget(self.btn_select_flex, 2, 5)
        layout_container.addWidget(grupo_adv)
        
        # 4. Data Output
        grupo_out = QGroupBox("4. Data Output")
        layout_out = QVBoxLayout(grupo_out)
        layout_out.setSpacing(10)
        
        layout_opcoes = QHBoxLayout()
        self.chk_save_table = QCheckBox("Save ranking table")
        self.chk_save_table.setChecked(True)
        self.combo_table_format = QComboBox(); self.combo_table_format.addItems([".xlsx", ".csv"])
        self.chk_save_table.toggled.connect(self.combo_table_format.setEnabled)
        layout_opcoes.addWidget(self.chk_save_table); layout_opcoes.addWidget(self.combo_table_format)
        layout_opcoes.addSpacing(15)
        
        self.chk_save_log = QCheckBox("Save Log")
        self.chk_save_log.setChecked(True)
        self.combo_log_format = QComboBox(); self.combo_log_format.addItems([".log", ".txt"])
        self.chk_save_log.toggled.connect(self.combo_log_format.setEnabled)
        layout_opcoes.addWidget(self.chk_save_log); layout_opcoes.addWidget(self.combo_log_format)
        layout_opcoes.addSpacing(15)
        
        layout_opcoes.addWidget(QLabel("Poses format:"))
        self.combo_poses_ext = QComboBox(); self.combo_poses_ext.addItems([".sdf", ".pdbqt"])
        layout_opcoes.addWidget(self.combo_poses_ext)
        layout_opcoes.addSpacing(10)
        
        layout_opcoes.addWidget(QLabel("Layout:"))
        self.combo_poses = QComboBox(); self.combo_poses.addItems(["Single file", "Multiple files"])
        layout_opcoes.addWidget(self.combo_poses)
        layout_opcoes.addStretch()
        layout_out.addLayout(layout_opcoes)
        
        layout_dir = QHBoxLayout()
        layout_dir.addWidget(QLabel("Output Directory:"))
        self.line_output = QLineEdit()
        self.line_output.setReadOnly(True)
        padrao = os.path.normpath(os.path.join(os.path.expanduser("~"), "MolPAS"))
        if not os.path.exists(padrao):
            try: os.makedirs(padrao, exist_ok=True)
            except: pass
        self.line_output.setText(padrao)
        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self.escolher_pasta)
        layout_dir.addWidget(self.line_output); layout_dir.addWidget(btn_browse)
        layout_out.addLayout(layout_dir)
        layout_container.addWidget(grupo_out)
        
        scroll.setWidget(container)
        layout_principal.addWidget(scroll)

    def carregar_cavidades(self, lista_cavidades):
        while self.combo_cavities.count() > 1:
            self.combo_cavities.removeItem(1)
        self.mapa_cavidades = extrair_dados_cavidades(lista_cavidades)
        for idx in sorted(self.mapa_cavidades.keys()):
            self.combo_cavities.addItem(self.mapa_cavidades[idx]["nome"])
        if self.combo_cavities.count() > 1:
            self.combo_cavities.setCurrentIndex(1)
            self.atualizar_coordenadas_cavidade(1)
        else:
            self.combo_cavities.setCurrentIndex(0)

    def atualizar_coordenadas_cavidade(self, index):
        if index == 0 or not self.mapa_cavidades:
            return
        dados = self.mapa_cavidades.get(index)
        if dados:
            cx, cy, cz = dados.get("center", (0.0, 0.0, 0.0))
            sx, sy, sz = dados.get("size", (20.0, 20.0, 20.0))
            self.spin_cx.setValue(cx); self.spin_cy.setValue(cy); self.spin_cz.setValue(cz)
            self.spin_sx.setValue(sx); self.spin_sy.setValue(sy); self.spin_sz.setValue(sz)

    def set_receptor_dados(self, receptor_payload, receptor_repaired_pdb=""):
        self.receptor_payload = receptor_payload
        self.receptor_repaired_pdb = receptor_repaired_pdb

    # Aplica perfil padrao para docking normal (ativar=True) ou redocking RMSD (ativar=False)
    def definir_filtros_padrao(self, ativar):
        modo_rmsd = not bool(ativar)
        if self._modo_rmsd == modo_rmsd:
            return
        self._modo_rmsd = modo_rmsd
        self.chk_energy.setChecked(not modo_rmsd)
        self.chk_rmsd.setChecked(not modo_rmsd)
        if modo_rmsd:
            self.spin_exhaustiveness.setValue(28)
            total = min(self.spin_poses_ret.maximum(), self.spin_runs.value() * self.spin_poses_run.value())
            self.spin_poses_ret.setValue(total)
        else:
            self.spin_exhaustiveness.setValue(16)
            self.spin_poses_ret.setValue(5)

    def _abrir_dialogo_flexiveis(self):
        from menubar.dock_menu.docking_flex_dialog import DialogFlexibleResidues
        conteudo = getattr(self, 'receptor_repaired_pdb', '') or getattr(self, 'receptor_payload', '')
        if not conteudo:
            QMessageBox.information(self, "Flexible Residues", "No receptor structure is currently loaded.")
            return
        box_center = (self.spin_cx.value(), self.spin_cy.value(), self.spin_cz.value())
        dlg = DialogFlexibleResidues(conteudo, box_center, self.residuos_flexiveis, parent=self)
        if dlg.exec():
            self.residuos_flexiveis = dlg.obter_residuos_selecionados()
            qtd = len(self.residuos_flexiveis)
            self.btn_select_flex.setText(f"Select Residues ({qtd})" if qtd > 0 else "Select Residues...")
            self.btn_select_flex.setToolTip(f"Flexible: {', '.join(self.residuos_flexiveis)}" if qtd > 0 else "")

    def escolher_pasta(self):
        pasta = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if pasta:
            self.line_output.setText(os.path.normpath(pasta))

    def obter_configuracoes(self):
        return coletar_configuracoes(self)

    def carregar_setup(self, config):
        aplicar_setup_config(self, config)
