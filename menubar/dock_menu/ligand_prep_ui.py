from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, 
                             QTreeWidget, QTreeWidgetItem, QPushButton, 
                             QGroupBox, QStackedWidget, QWidget, QLabel, 
                             QProgressBar, QTableWidget, QTableWidgetItem, 
                             QHeaderView, QCheckBox, QComboBox, QSpacerItem, QSizePolicy)
from PyQt6.QtCore import Qt, QTimer, QDateTime, QTime
from PyQt6.QtGui import QColor


class JanelaPreparacaoLigantes(QDialog):
    def __init__(self, ligantes, callback_calculo=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Ligand Preparation (Meeko / RDKit)")
        self.resize(800, 550)

        self.layout_principal = QVBoxLayout(self)

        self.stacked_widget = QStackedWidget()
        self.layout_principal.addWidget(self.stacked_widget)

        self.pagina_config = QWidget()
        self.pagina_progresso = QWidget()

        self._construir_pagina_configuracoes(ligantes)
        self._construir_pagina_progresso()

        self.stacked_widget.addWidget(self.pagina_config)
        self.stacked_widget.addWidget(self.pagina_progresso)

        layout_botao = QHBoxLayout()
        self.btn_acao = QPushButton("Prepare Ligands")
        self.btn_acao.setMinimumHeight(40)
        self.btn_acao.setFixedWidth(250)
        self.btn_acao.setStyleSheet("""
            QPushButton { font-weight: bold; font-size: 14px; background-color: #2b78e4; color: white; border-radius: 5px; }
            QPushButton:disabled { background-color: #a0c4f2; }
            QPushButton:hover:!disabled { background-color: #1e5aab; }
        """)

        layout_botao.addStretch()
        layout_botao.addWidget(self.btn_acao)
        layout_botao.addStretch()
        self.layout_principal.addLayout(layout_botao)

        self.callback_calculo = callback_calculo
        self.fase_atual = "Start"
        self.btn_acao.clicked.connect(self.gerenciar_clique)

    def _construir_pagina_configuracoes(self, ligantes):
        layout = QHBoxLayout(self.pagina_config)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(15)

        grupo_ligantes = QGroupBox("Select Ligands to Prepare")
        layout_esq = QVBoxLayout(grupo_ligantes)

        self.arvore_ligantes = QTreeWidget()
        self.arvore_ligantes.setHeaderHidden(True)

        self.no_todos = QTreeWidgetItem(["All Ligands"])
        self.no_todos.setFlags(self.no_todos.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsAutoTristate)
        self.no_todos.setCheckState(0, Qt.CheckState.Checked)
        self.arvore_ligantes.addTopLevelItem(self.no_todos)

        for lig in ligantes:
            no = QTreeWidgetItem(self.no_todos, [lig])
            no.setFlags(no.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            no.setCheckState(0, Qt.CheckState.Checked)

        self.no_todos.setExpanded(True)
        layout_esq.addWidget(self.arvore_ligantes)
        layout.addWidget(grupo_ligantes, stretch=1)

        painel_dir = QWidget()
        layout_dir = QVBoxLayout(painel_dir)
        layout_dir.setContentsMargins(0, 0, 0, 0)
        layout_dir.setSpacing(15)

        grupo_h = QGroupBox("1. Structure & Hydrogens")
        layout_h = QVBoxLayout(grupo_h)
        self.chk_add_h = QCheckBox("Add/Keep Polar Hydrogens (AutoDock Requirement)")
        self.chk_add_h.setChecked(True)
        self.chk_add_h.setEnabled(False)
        self.chk_add_h.setStyleSheet("color: #555555;")
        layout_h.addWidget(self.chk_add_h)
        layout_dir.addWidget(grupo_h)

        grupo_flex = QGroupBox("2. Flexibility (Rotatable Bonds)")
        layout_flex = QVBoxLayout(grupo_flex)
        self.chk_amides = QCheckBox("Prevent Amide/Peptide bonds from rotating")
        self.chk_amides.setChecked(True)
        self.chk_amides.setToolTip("Amide bonds have partial double-bond character and usually shouldn't rotate freely.")
        self.chk_macro = QCheckBox("Keep Macrocycle rings rigid (If present)")
        self.chk_macro.setChecked(False)
        self.chk_macro.setToolTip("Recommended for very large rings to prevent distorted geometries during docking.")
        layout_flex.addWidget(self.chk_amides)
        layout_flex.addWidget(self.chk_macro)
        layout_dir.addWidget(grupo_flex)

        grupo_cargas = QGroupBox("3. Partial Charges")
        layout_cargas = QVBoxLayout(grupo_cargas)
        self.combo_cargas = QComboBox()
        self.combo_cargas.addItem("Compute Gasteiger Charges")
        self.combo_cargas.addItem("Preserve Existing Charges")
        layout_cargas.addWidget(QLabel("Method for assigning charges:"))
        layout_cargas.addWidget(self.combo_cargas)
        layout_dir.addWidget(grupo_cargas)

        espacador = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        layout_dir.addItem(espacador)
        layout.addWidget(painel_dir, stretch=1)

        self.arvore_ligantes.itemChanged.connect(self.validar_botao)

    def _construir_pagina_progresso(self):
        layout = QVBoxLayout(self.pagina_progresso)
        layout.setContentsMargins(0, 0, 0, 0)

        layout_header = QHBoxLayout()
        self.lbl_iniciado = QLabel("<b>Started:</b> --:--:--")
        self.lbl_decorrido = QLabel("<b>Elapsed:</b> 00:00:00")
        layout_header.addWidget(self.lbl_iniciado)
        layout_header.addStretch()
        layout_header.addWidget(self.lbl_decorrido)
        layout.addLayout(layout_header)

        self.lbl_passo_atual = QLabel("Initializing...")
        layout.addWidget(self.lbl_passo_atual)

        self.barra_progresso = QProgressBar()
        self.barra_progresso.setValue(0)
        self.barra_progresso.setStyleSheet("""
            QProgressBar { border: 1px solid #bbb; border-radius: 5px; text-align: right; margin-right: 30px; }
            QProgressBar::chunk { background-color: #2b78e4; border-radius: 4px; }
        """)
        layout.addWidget(self.barra_progresso)

        self.tabela_log = QTableWidget(0, 2)
        self.tabela_log.setHorizontalHeaderLabels(["Time", "Description"])
        self.tabela_log.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.tabela_log.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabela_log.verticalHeader().setVisible(False)
        self.tabela_log.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabela_log.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.tabela_log.setStyleSheet("QTableWidget { font-family: monospace; font-size: 12px; background-color: #f9f9f9; }")
        layout.addWidget(self.tabela_log)

    def validar_botao(self):
        ligantes_ok = self.no_todos.checkState(0) != Qt.CheckState.Unchecked
        self.btn_acao.setEnabled(ligantes_ok)

    def obter_parametros(self):
        ligantes_selecionados = []
        for i in range(self.no_todos.childCount()):
            if self.no_todos.child(i).checkState(0) == Qt.CheckState.Checked:
                ligantes_selecionados.append(self.no_todos.child(i).text(0))

        preserve_charges = (self.combo_cargas.currentIndex() == 1)
        return {
            "ligantes": ligantes_selecionados,
            "add_h": True,
            "rigid_amides": self.chk_amides.isChecked(),
            "rigid_macro": self.chk_macro.isChecked(),
            "preserve_charges": preserve_charges,
        }

    def gerenciar_clique(self):
        if self.fase_atual == "Start":
            self.fase_atual = "Cancel"
            self.iniciar_interface_processamento()
            if self.callback_calculo:
                QTimer.singleShot(100, lambda: self.callback_calculo(self))
        elif self.fase_atual == "Cancel":
            if hasattr(self, 'worker') and self.worker.isRunning():
                self.worker.cancelar()
            self.fase_atual = "CONCLUIDO"
            self.lbl_passo_atual.setText("Aborted.")
            self.adicionar_log("Process aborted by user.", "#d32f2f")
            self.btn_acao.setText("Close")
            self.btn_acao.setStyleSheet("QPushButton { font-weight: bold; font-size: 14px; background-color: #2b78e4; color: white; border-radius: 5px; }")
        elif self.fase_atual == "CONCLUIDO":
            self.accept()

    def iniciar_interface_processamento(self):
        self.stacked_widget.setCurrentIndex(1)
        self.btn_acao.setText("Cancel")
        self.btn_acao.setStyleSheet("""
            QPushButton { font-weight: bold; font-size: 14px; background-color: #d32f2f; color: white; border-radius: 5px; }
            QPushButton:hover { background-color: #b71c1c; }
        """)
        self.tempo_inicio = QDateTime.currentDateTime()
        self.lbl_iniciado.setText(f"<b>Started:</b> {self.tempo_inicio.toString('hh:mm:ss')}")
        self.barra_progresso.setValue(0)

    def atualizar_progresso(self, porcentagem, texto_passo):
        self.barra_progresso.setValue(porcentagem)
        self.lbl_passo_atual.setText(texto_passo)
        agora = QDateTime.currentDateTime()
        segundos = self.tempo_inicio.secsTo(agora)
        self.lbl_decorrido.setText(f"<b>Elapsed:</b> {QTime(0, 0).addSecs(segundos).toString('hh:mm:ss')}")

    def adicionar_log(self, mensagem, cor_hex="black"):
        linha = self.tabela_log.rowCount()
        self.tabela_log.insertRow(linha)
        item_tempo = QTableWidgetItem(QDateTime.currentDateTime().toString("hh:mm:ss"))
        item_msg = QTableWidgetItem(mensagem)
        item_tempo.setForeground(QColor(cor_hex))
        item_msg.setForeground(QColor(cor_hex))
        self.tabela_log.setItem(linha, 0, item_tempo)
        self.tabela_log.setItem(linha, 1, item_msg)
        self.tabela_log.scrollToBottom()

    def finalizar_sucesso(self):
        self.fase_atual = "CONCLUIDO"
        self.lbl_passo_atual.setText("Completed.")
        total_preparados = len(getattr(self, 'resultados_finais', []))
        self.adicionar_log(f"{total_preparados} ligand(s) successfully prepared.", "#388e3c")
        self.btn_acao.setText("Return to Workspace")
        self.btn_acao.setStyleSheet("""
            QPushButton { font-weight: bold; font-size: 14px; background-color: #2196F3; color: white; border-radius: 5px; }
            QPushButton:hover { background-color: #1976D2; }
        """)
