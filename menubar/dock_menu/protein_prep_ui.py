from PyQt6.QtGui import QColor
from PyQt6.QtCore import Qt, QTimer, QDateTime, QTime
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QGroupBox, QWidget, 
                             QLabel, QComboBox, QCheckBox, QFrame, QStackedWidget, QProgressBar, 
                             QTableWidget, QTableWidgetItem, QHeaderView, QListWidget, QListWidgetItem)


class DialogoSelecaoCofatores(QDialog):
    def __init__(self, lista_hetatms, selecionados_iniciais, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Cofactors to Retain")
        self.resize(360, 320)
        self.selecionados = set(selecionados_iniciais)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Select cofactors to rigidly integrate into the prepared receptor:"))

        self.lista_widget = QListWidget()
        for item_data in lista_hetatms:
            chain, resn, resi = item_data
            list_item = QListWidgetItem(f"{resn}  (Chain {chain}:{resi})")
            list_item.setData(Qt.ItemDataRole.UserRole, item_data)
            list_item.setFlags(list_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            estado = Qt.CheckState.Checked if item_data in self.selecionados else Qt.CheckState.Unchecked
            list_item.setCheckState(estado)
            self.lista_widget.addItem(list_item)
        layout.addWidget(self.lista_widget)

        layout_btns_rapidos = QHBoxLayout()
        btn_todos, btn_nenhum = QPushButton("Select All"), QPushButton("Clear All")
        btn_todos.clicked.connect(self._marcar_todos)
        btn_nenhum.clicked.connect(self._desmarcar_todos)
        layout_btns_rapidos.addWidget(btn_todos)
        layout_btns_rapidos.addWidget(btn_nenhum)
        layout.addLayout(layout_btns_rapidos)

        layout_rodape = QHBoxLayout()
        btn_ok, btn_cancelar = QPushButton("OK"), QPushButton("Cancel")
        btn_ok.setStyleSheet("font-weight: bold; background-color: #2b78e4; color: white;")
        btn_ok.clicked.connect(self._confirmar)
        btn_cancelar.clicked.connect(self.reject)
        layout_rodape.addStretch()
        layout_rodape.addWidget(btn_cancelar)
        layout_rodape.addWidget(btn_ok)
        layout.addLayout(layout_rodape)

    def _marcar_todos(self):
        for i in range(self.lista_widget.count()):
            self.lista_widget.item(i).setCheckState(Qt.CheckState.Checked)

    def _desmarcar_todos(self):
        for i in range(self.lista_widget.count()):
            self.lista_widget.item(i).setCheckState(Qt.CheckState.Unchecked)

    def _confirmar(self):
        self.selecionados.clear()
        for i in range(self.lista_widget.count()):
            item = self.lista_widget.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                self.selecionados.add(item.data(Qt.ItemDataRole.UserRole))
        self.accept()


class JanelaPreparacaoProteina(QDialog):
    def __init__(self, proteina_alvo, callback_calculo=None, parent=None):
        super().__init__(parent)
        self.proteina_alvo = proteina_alvo
        self.callback_calculo = callback_calculo
        self.lista_hetatms = self._extrair_hetatms_pdb(self.proteina_alvo.conteudo)
        self.cofatores_selecionados = set()

        self.setWindowTitle(f"Protein Preparation (Receptor) - {self.proteina_alvo.nome}")
        self.resize(1000, 600)

        self.layout_principal = QVBoxLayout(self)
        layout_superior = QHBoxLayout()

        painel_esq = QGroupBox("Target Viewer")
        layout_esq = QVBoxLayout(painel_esq)
        self.frame_3d = QFrame()
        self.frame_3d.setStyleSheet("background-color: #eaeaea; border: 1px solid #ccc;")
        self.layout_esq_interno = QVBoxLayout(self.frame_3d)
        self.layout_esq_interno.setContentsMargins(0, 0, 0, 0)
        layout_esq.addWidget(self.frame_3d)
        layout_superior.addWidget(painel_esq, stretch=5)

        painel_dir = QWidget()
        layout_dir = QVBoxLayout(painel_dir)
        layout_dir.setContentsMargins(10, 0, 0, 0)
        self.stacked_widget = QStackedWidget()
        self.pagina_opcoes = QWidget()
        self.pagina_logs = QWidget()

        self._construir_pagina_opcoes()
        self._construir_pagina_logs()

        self.stacked_widget.addWidget(self.pagina_opcoes)
        self.stacked_widget.addWidget(self.pagina_logs)
        layout_dir.addWidget(self.stacked_widget)
        layout_superior.addWidget(painel_dir, stretch=4)
        self.layout_principal.addLayout(layout_superior)

        layout_botao = QHBoxLayout()
        self.btn_acao = QPushButton("Prepare Protein")
        self.btn_acao.setMinimumHeight(40)
        self.btn_acao.setFixedWidth(300)
        self.btn_acao.setStyleSheet("font-weight: bold; font-size: 14px; background-color: #2b78e4; color: white; border-radius: 5px;")
        layout_botao.addStretch()
        layout_botao.addWidget(self.btn_acao)
        layout_botao.addStretch()
        self.layout_principal.addLayout(layout_botao)

        self.fase_atual = "INICIAR"
        self.btn_acao.clicked.connect(self.gerenciar_clique)

    def _extrair_cadeias_pdb(self, conteudo_pdb):
        cadeias = {l[21] for l in conteudo_pdb.splitlines() if l.startswith("ATOM  ") and l[21].strip()}
        return sorted(list(cadeias))

    def _extrair_hetatms_pdb(self, conteudo_pdb):
        hetatms, vistos = [], set()
        for l in conteudo_pdb.splitlines():
            if l.startswith("HETATM") and len(l) >= 26:
                resn = l[17:20].strip()
                if resn not in ["HOH", "WAT", "H2O", "DOD"]:
                    c, r = l[21].strip() or "A", l[22:26].strip()
                    chave = (c, resn, r)
                    if chave not in vistos:
                        vistos.add(chave)
                        hetatms.append(chave)
        return hetatms

    def _construir_pagina_opcoes(self):
        layout = QVBoxLayout(self.pagina_opcoes)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(15)

        grupo_limpeza = QGroupBox("1. Structure Clean-up")
        layout_limpeza = QVBoxLayout(grupo_limpeza)

        layout_cadeia = QHBoxLayout()
        layout_cadeia.addWidget(QLabel("Chain to Keep:"))
        self.combo_cadeia = QComboBox()
        self.combo_cadeia.addItem("All Chains (Keep intact)")
        for c in self._extrair_cadeias_pdb(self.proteina_alvo.conteudo):
            self.combo_cadeia.addItem(f"Chain {c}")
        layout_cadeia.addWidget(self.combo_cadeia)
        layout_cadeia.addStretch()
        layout_limpeza.addLayout(layout_cadeia)

        self.chk_water = QCheckBox("Remove Water molecules")
        self.chk_water.setChecked(True)
        layout_limpeza.addWidget(self.chk_water)

        self.chk_manter_cofatores = QCheckBox("Select Cofactors (Retain in Receptor)")
        self.chk_manter_cofatores.setChecked(False)
        layout_limpeza.addWidget(self.chk_manter_cofatores)

        self.btn_selecionar_cofatores = QPushButton("Select Cofactors (0 selected)...")
        self.btn_selecionar_cofatores.setStyleSheet("QPushButton { font-size: 11px; padding: 4px; background: #e0e0e0; border: 1px solid #bbb; border-radius: 4px; text-align: left; }")
        self.btn_selecionar_cofatores.hide()
        self.btn_selecionar_cofatores.clicked.connect(self._abrir_dialogo_cofatores)
        layout_limpeza.addWidget(self.btn_selecionar_cofatores)

        if not self.lista_hetatms:
            self.chk_manter_cofatores.setEnabled(False)
            self.chk_manter_cofatores.setText("Select Cofactors (No cofactors/ligands detected)")

        self.chk_manter_cofatores.toggled.connect(self._ao_alternar_cofatores)
        layout.addWidget(grupo_limpeza)

        grupo_h = QGroupBox("2. Protonation (PDBFixer)")
        layout_h = QVBoxLayout(grupo_h)
        self.chk_add_h = QCheckBox("Repair Atoms & Add Polar Hydrogens (pH 7.4)")
        self.chk_add_h.setChecked(True)
        self.chk_add_h.setEnabled(False)
        self.chk_add_h.setStyleSheet("color: #555555;")
        layout_h.addWidget(self.chk_add_h)
        layout.addWidget(grupo_h)

        grupo_cargas = QGroupBox("3. Partial Charges (Meeko)")
        layout_cargas = QVBoxLayout(grupo_cargas)
        self.combo_cargas = QComboBox()
        self.combo_cargas.addItem("Standard Receptor Charges (Gasteiger)")
        layout_cargas.addWidget(QLabel("Method:"))
        layout_cargas.addWidget(self.combo_cargas)
        layout.addWidget(grupo_cargas)
        layout.addStretch()

    def _ao_alternar_cofatores(self, marcado):
        if marcado:
            self.btn_selecionar_cofatores.show()
        else:
            self.btn_selecionar_cofatores.hide()
            self.cofatores_selecionados.clear()
            self.btn_selecionar_cofatores.setText("Select Cofactors (0 selected)...")

    def _abrir_dialogo_cofatores(self):
        diag = DialogoSelecaoCofatores(self.lista_hetatms, self.cofatores_selecionados, self)
        if diag.exec() == QDialog.DialogCode.Accepted:
            self.cofatores_selecionados = diag.selecionados
            self.btn_selecionar_cofatores.setText(f"Select Cofactors ({len(self.cofatores_selecionados)} selected)...")

    def obter_parametros(self):
        texto_cadeia = self.combo_cadeia.currentText()
        id_cadeia = texto_cadeia.split(" ")[1] if " " in texto_cadeia and texto_cadeia != "All Chains (Keep intact)" else "ALL"
        cof_ativos = list(self.cofatores_selecionados) if self.chk_manter_cofatores.isChecked() else []
        return {
            "chain": id_cadeia,
            "remove_water": self.chk_water.isChecked(),
            "cofatores_selecionados": cof_ativos,
            "add_h": True
        }

    def _construir_pagina_logs(self):
        layout = QVBoxLayout(self.pagina_logs)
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
        self.barra_progresso.setStyleSheet("QProgressBar { border: 1px solid #bbb; border-radius: 5px; text-align: center; } QProgressBar::chunk { background-color: #2b78e4; border-radius: 4px; }")
        layout.addWidget(self.barra_progresso)

        self.tabela_log = QTableWidget(0, 2)
        self.tabela_log.setHorizontalHeaderLabels(["Time", "Description"])
        self.tabela_log.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.tabela_log.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabela_log.verticalHeader().setVisible(False)
        self.tabela_log.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabela_log.setStyleSheet("QTableWidget { font-family: monospace; font-size: 11px; background-color: #f9f9f9; }")
        layout.addWidget(self.tabela_log)

    def set_3d_viewer(self, widget_viewer):
        self.viewer_3d = widget_viewer
        self.layout_esq_interno.addWidget(widget_viewer)

    def gerenciar_clique(self):
        if self.fase_atual == "INICIAR":
            self.fase_atual = "CANCELAR"
            self.iniciar_interface_processamento()
            if self.callback_calculo:
                QTimer.singleShot(100, lambda: self.callback_calculo(self))
        elif self.fase_atual == "CANCELAR":
            if hasattr(self, 'worker') and self.worker.isRunning():
                self.worker.cancelar()
            self.fase_atual = "CONCLUIDO"
            self.lbl_passo_atual.setText("Aborted.")
            self.adicionar_log("Process aborted by user.", "#d32f2f")
            self.btn_acao.setText("Close")
        elif self.fase_atual == "CONCLUIDO":
            self.accept()

    def iniciar_interface_processamento(self):
        self.stacked_widget.setCurrentIndex(1)
        self.btn_acao.setText("Cancel")
        self.btn_acao.setStyleSheet("QPushButton { font-weight: bold; font-size: 14px; background-color: #d32f2f; color: white; border-radius: 5px; }")
        self.tempo_inicio = QDateTime.currentDateTime()
        self.lbl_iniciado.setText(f"<b>Started:</b> {self.tempo_inicio.toString('hh:mm:ss')}")
        self.barra_progresso.setValue(0)
        self.tabela_log.setRowCount(0)

    def atualizar_progresso(self, porcentagem, texto):
        self.barra_progresso.setValue(porcentagem)
        self.lbl_passo_atual.setText(texto)
        segundos = self.tempo_inicio.secsTo(QDateTime.currentDateTime())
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
        self.adicionar_log("Protein prepared successfully!", "#388e3c")
        self.btn_acao.setText("Return to Workspace")
        self.btn_acao.setStyleSheet("QPushButton { font-weight: bold; font-size: 14px; background-color: #2196F3; color: white; border-radius: 5px; }")
