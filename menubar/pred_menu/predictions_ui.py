from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, 
                             QTreeWidget, QTreeWidgetItem, QPushButton, 
                             QGroupBox, QStackedWidget, QWidget, QLabel, 
                             QProgressBar, QTableWidget, QTableWidgetItem, QHeaderView)
from PyQt6.QtCore import Qt, QTimer, QDateTime, QTime
from PyQt6.QtGui import QColor

class JanelaPredicoes(QDialog):
    def __init__(self, ligantes, titulo, label_dir, label_todos, texto_botao, lista_features, callback_calculo=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(titulo)
        self.resize(750, 500)
        
        self.layout_principal = QVBoxLayout(self)
        
        # 1. O Contêiner de Páginas (O "Caderno")
        self.stacked_widget = QStackedWidget()
        self.layout_principal.addWidget(self.stacked_widget)
        
        self.pagina_selecao = QWidget()
        self.pagina_progresso = QWidget()
        
        self._construir_pagina_selecao(ligantes, label_dir, label_todos, lista_features)
        self._construir_pagina_progresso()
        
        self.stacked_widget.addWidget(self.pagina_selecao)
        self.stacked_widget.addWidget(self.pagina_progresso)
        
        # 2. O Botão Fixo (Na base da janela)
        layout_botao = QHBoxLayout()
        self.btn_acao = QPushButton(texto_botao)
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
        self.fase_atual = "INICIAR" 
        self.btn_acao.clicked.connect(self.gerenciar_clique)

    def gerenciar_clique(self):
        """O cérebro do botão: decide a ação baseada na fase atual."""
        if self.fase_atual == "INICIAR":
            self.fase_atual = "CANCELAR"
            self.preparar_tela_rodando()

            if self.callback_calculo:
                QTimer.singleShot(100, lambda: self.callback_calculo(self))

        elif self.fase_atual == "CANCELAR":
            self.fase_atual = "CONCLUIDO"
            self.adicionar_log("Process aborted by user.", "#d32f2f")
            self.btn_acao.setText("Close")
            self._estilizar_botao_azul()
            
        elif self.fase_atual == "CONCLUIDO":
            self.accept()

    def _construir_pagina_selecao(self, ligantes, label_dir, label_todos, lista_features):
        layout = QHBoxLayout(self.pagina_selecao)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Painel Esquerdo
        grupo_ligantes = QGroupBox("Select Ligand(s)")
        layout_esq = QVBoxLayout(grupo_ligantes)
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
        layout_esq.addWidget(self.arvore_ligantes)
        layout.addWidget(grupo_ligantes)
        
        # Painel Direito
        grupo_features = QGroupBox(label_dir)
        layout_dir = QVBoxLayout(grupo_features)
        self.arvore_features = QTreeWidget()
        self.arvore_features.setHeaderHidden(True)
        
        self.no_todos_features = QTreeWidgetItem([label_todos])
        self.no_todos_features.setFlags(self.no_todos_features.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsAutoTristate)
        self.no_todos_features.setCheckState(0, Qt.CheckState.Checked)
        self.arvore_features.addTopLevelItem(self.no_todos_features)
        
        for feat in lista_features:
            no = QTreeWidgetItem(self.no_todos_features, [feat])
            no.setFlags(no.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            no.setCheckState(0, Qt.CheckState.Checked)
            
        self.no_todos_features.setExpanded(True)
        layout_dir.addWidget(self.arvore_features)
        layout.addWidget(grupo_features)
        
        self.arvore_ligantes.itemChanged.connect(self.validar_botao)
        self.arvore_features.itemChanged.connect(self.validar_botao)

    def _construir_pagina_progresso(self):
        layout = QVBoxLayout(self.pagina_progresso)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Cabeçalho
        layout_header = QHBoxLayout()
        self.lbl_iniciado = QLabel("<b>Started:</b> --:--:--")
        self.lbl_decorrido = QLabel("<b>Elapsed:</b> 00:00:00")
        self.lbl_estimado = QLabel("<b>Estimated:</b> Calculating...")
        
        layout_header.addWidget(self.lbl_iniciado)
        layout_header.addStretch()
        layout_header.addWidget(self.lbl_decorrido)
        layout_header.addStretch()
        layout_header.addWidget(self.lbl_estimado)
        layout.addLayout(layout_header)
        
        # Barra de Progresso
        self.lbl_passo_atual = QLabel("Initializing...")
        layout.addWidget(self.lbl_passo_atual)
        
        self.barra_progresso = QProgressBar()
        self.barra_progresso.setValue(0)
        self.barra_progresso.setStyleSheet("""
            QProgressBar {
                border: 1px solid #bbb;
                border-radius: 5px;
                text-align: right;
                margin-right: 30px; 
            }
            QProgressBar::chunk {
                background-color: #2b78e4;
                border-radius: 4px;
            }
        """)
        layout.addWidget(self.barra_progresso)
        
        # Tabela de Log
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
        ligantes_ok = self.no_todos_ligantes.checkState(0) != Qt.CheckState.Unchecked
        features_ok = self.no_todos_features.checkState(0) != Qt.CheckState.Unchecked
        self.btn_acao.setEnabled(ligantes_ok and features_ok)

    # ==========================================
    # CONTROLE EXTERNO DA UI (A Marionete)
    # ==========================================
    def obter_itens_selecionados(self):
        """Retorna duas listas com os nomes exatos do que o usuário marcou"""
        ligantes = []
        for i in range(self.no_todos_ligantes.childCount()):
            if self.no_todos_ligantes.child(i).checkState(0) == Qt.CheckState.Checked:
                ligantes.append(self.no_todos_ligantes.child(i).text(0))
                
        features = []
        for i in range(self.no_todos_features.childCount()):
            if self.no_todos_features.child(i).checkState(0) == Qt.CheckState.Checked:
                features.append(self.no_todos_features.child(i).text(0))
                
        return ligantes, features

    def preparar_tela_rodando(self):
        """Prepara o visual para o cálculo real"""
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
        """Move a barra e atualiza o texto (Chamado pelo RDKit)"""
        self.barra_progresso.setValue(porcentagem)
        self.lbl_passo_atual.setText(texto_passo)
        
        # Atualiza o relógio decorrido
        agora = QDateTime.currentDateTime()
        segundos = self.tempo_inicio.secsTo(agora)
        self.lbl_decorrido.setText(f"<b>Elapsed:</b> {QTime(0, 0).addSecs(segundos).toString('hh:mm:ss')}")

    def adicionar_log(self, mensagem, cor_hex="black"):
        """Adiciona uma linha na tabela de eventos"""
        linha = self.tabela_log.rowCount()
        self.tabela_log.insertRow(linha)
        
        item_tempo = QTableWidgetItem(QDateTime.currentDateTime().toString("hh:mm:ss.zzz"))
        item_msg = QTableWidgetItem(mensagem)
        
        item_tempo.setForeground(QColor(cor_hex))
        item_msg.setForeground(QColor(cor_hex))
        
        self.tabela_log.setItem(linha, 0, item_tempo)
        self.tabela_log.setItem(linha, 1, item_msg)
        self.tabela_log.scrollToBottom()

    def finalizar_sucesso(self):
        """Muda para 'View Results'"""
        self.fase_atual = "CONCLUIDO"
        self.lbl_passo_atual.setText("Completed.")
        self.lbl_estimado.setText("<b>Estimated:</b> 00:00:00")
        self.adicionar_log("Calculation finished successfully!", "#388e3c")
        
        self.btn_acao.setText("View Results")
        self.btn_acao.setStyleSheet("""
            QPushButton { font-weight: bold; font-size: 14px; background-color: #2b78e4; color: white; border-radius: 5px; }
            QPushButton:hover { background-color: #1e5aab; }
        """)