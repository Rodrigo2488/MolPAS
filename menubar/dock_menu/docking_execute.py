from PyQt6.QtGui import QColor, QFont
from PyQt6.QtCore import Qt, QTimer, QDateTime, QTime
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QWidget, 
                             QLabel, QProgressBar, QTableWidget, QTableWidgetItem, 
                             QHeaderView, QStackedWidget, QTextEdit, QButtonGroup, QScrollArea)
from menubar.dock_menu.vina_core import DockingWorker
from menubar.dock_menu.docking_table import PosesTableWidget
from menubar.dock_menu.docking_save import exportar_resultados

class JanelaExecucaoDocking(QDialog):
    def __init__(self, config_docking, callback_iniciar=None, parent=None):
        super().__init__(parent)
        self.dados_poses_memoria, self.texto_log_completo = {}, ""
        self.setWindowTitle("Molecular Docking - Execution & Monitoring")
        self.resize(850, 600)
        self.config = config_docking
        
        self.layout_principal = QVBoxLayout(self)
        self.layout_principal.setContentsMargins(15, 15, 15, 15)

        layout_header = QHBoxLayout()
        self.lbl_iniciado = QLabel("<b>Started:</b> --:--:--")
        self.lbl_decorrido = QLabel("<b>Elapsed:</b> 00:00:00")
        self.lbl_estimado = QLabel("<b>Estimated:</b> Calculating...")
        for w in (self.lbl_iniciado, self.lbl_decorrido, self.lbl_estimado):
            layout_header.addWidget(w)
            if w != self.lbl_estimado: layout_header.addStretch()
        self.layout_principal.addLayout(layout_header)
        
        self.lbl_passo_atual = QLabel("Initializing engine...")
        self.lbl_passo_atual.setStyleSheet("color: #333; font-weight: bold;")
        self.layout_principal.addWidget(self.lbl_passo_atual)
        
        self.barra_progresso = QProgressBar()
        self.barra_progresso.setValue(0)
        self.barra_progresso.setStyleSheet("QProgressBar { border: 1px solid #bbb; border-radius: 5px; text-align: right; margin-right: 30px; } QProgressBar::chunk { background-color: #2b78e4; border-radius: 4px; }")
        self.layout_principal.addWidget(self.barra_progresso)
        
        layout_abas = QHBoxLayout()
        layout_abas.setSpacing(0)
        self.grupo_abas, self.botoes_abas = QButtonGroup(self), {}
        estilo_aba = ("QPushButton { background-color: #e0e0e0; border: 1px solid #ccc; border-bottom: none; padding: 8px 16px; margin-right: 2px; border-top-left-radius: 5px; border-top-right-radius: 5px; color: #555; font-size: 13px; min-width: 110px; } "
                      "QPushButton:checked { background-color: #ffffff; border-top: 3px solid #2b78e4; font-weight: bold; color: #000; } QPushButton:hover:!checked { background-color: #d6d6d6; }")
        
        def adicionar_aba(nome, id_stack):
            btn = QPushButton(nome)
            btn.setCheckable(True)
            btn.setStyleSheet(estilo_aba)
            self.grupo_abas.addButton(btn, id_stack)
            layout_abas.addWidget(btn)
            self.botoes_abas[nome] = btn
            
        if self.config.get("concurrent_batch", False):
            adicionar_aba("Batch Monitor", 0)
            adicionar_aba("System Log", 1)
        else:
            adicionar_aba("System Log", 1)
            
        adicionar_aba("Poses & Affinity", 2)
        adicionar_aba("Raw Terminal", 3)
        adicionar_aba("Vina Script", 4)
        layout_abas.addStretch()
        self.layout_principal.addLayout(layout_abas)
        
        self.stacked_dados = QStackedWidget()
        self.stacked_dados.setStyleSheet("QStackedWidget { background-color: #ffffff; border: 1px solid #ccc; }")
        self.layout_principal.addWidget(self.stacked_dados)
        
        self.painel_batch = QScrollArea()
        self.painel_batch.setWidgetResizable(True)
        self.painel_batch.setStyleSheet("border: none; background-color: white;")
        container_batch = QWidget()
        container_batch.setStyleSheet("background-color: white;")
        self.layout_batch = QVBoxLayout(container_batch)
        self.layout_batch.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.layout_batch.setSpacing(12)
        self.lbl_aviso_batch = QLabel("<i>Awaiting execution data...</i>")
        self.layout_batch.addWidget(self.lbl_aviso_batch)
        self.painel_batch.setWidget(container_batch)
        
        self.tabela_log = QTableWidget(0, 2)
        self.tabela_log.setHorizontalHeaderLabels(["Time", "Description"])
        h = self.tabela_log.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabela_log.verticalHeader().setVisible(False)
        self.tabela_log.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabela_log.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.tabela_log.setStyleSheet("QTableWidget { font-family: monospace; font-size: 12px; border: none; }")
        
        self.tabela_poses = PosesTableWidget()
        fonte_mono = QFont("Consolas", 10)
        fonte_mono.setStyleHint(QFont.StyleHint.Monospace)
        style_term = "background-color: #000000; color: #00ff00; padding: 10px; border: none;"
        
        def _criar_term(placeholder):
            txt = QTextEdit()
            txt.setReadOnly(True)
            txt.setFont(fonte_mono)
            txt.setStyleSheet(style_term)
            txt.setPlaceholderText(placeholder)
            return txt
        self.texto_terminal = _criar_term("Waiting for Vina raw output...")
        self.texto_script = _criar_term("Vina commands and config will appear here...")
        
        for i, w in enumerate([self.painel_batch, self.tabela_log, self.tabela_poses, self.texto_terminal, self.texto_script]):
            self.stacked_dados.insertWidget(i, w)
        self.grupo_abas.idClicked.connect(self.stacked_dados.setCurrentIndex)
        
        aba_ativa = "Batch Monitor" if self.config.get("concurrent_batch", False) else "System Log"
        self.botoes_abas[aba_ativa].setChecked(True)
        self.stacked_dados.setCurrentIndex(0 if self.config.get("concurrent_batch", False) else 1)
        
        layout_botao = QHBoxLayout()
        self.btn_acao = QPushButton()
        self.btn_acao.setMinimumHeight(40)
        self.btn_acao.setFixedWidth(250)
        self._configurar_btn_acao("Cancel Execution", "#d32f2f", "#b71c1c")
        layout_botao.addStretch()
        layout_botao.addWidget(self.btn_acao)
        layout_botao.addStretch()
        self.layout_principal.addLayout(layout_botao)

        self.fase_atual = "RODANDO" 
        self.btn_acao.clicked.connect(self.gerenciar_clique)
        QTimer.singleShot(200, self.iniciar_calculo)
        self.timer_relogio = QTimer(self)
        self.timer_relogio.timeout.connect(self.atualizar_relogio)

    def _configurar_btn_acao(self, texto, bg, hover):
        self.btn_acao.setText(texto)
        self.btn_acao.setStyleSheet(f"QPushButton {{ font-weight: bold; font-size: 14px; background-color: {bg}; color: white; border-radius: 5px; }} QPushButton:hover {{ background-color: {hover}; }}")

    def iniciar_calculo(self):
        self.tempo_inicio = QDateTime.currentDateTime()
        self.lbl_iniciado.setText(f"<b>Started:</b> {self.tempo_inicio.toString('hh:mm:ss')}")
        self.adicionar_log("Initialization complete. Preparing docking engines...", "#1e5aab")
        self.timer_relogio.start(1000)
        self.ref_rmsd = self.pacote_docking.get("referencia_rmsd", "None")
        self.tabela_poses.ajustar_colunas_rmsd(self.ref_rmsd != "None")

        if hasattr(self, 'pacote_docking'):
            self.lbl_aviso_batch.hide()
            self.barras_ligantes = {}
            self.labels_ligantes = {}
            ligantes = self.pacote_docking.get("ligantes_selecionados", [])
            total_runs = self.pacote_docking.get("config", {}).get("runs", 1)
            
            for lig in ligantes:
                linha = QHBoxLayout()
                nome_exibicao = lig if len(lig) <= 15 else lig[:12] + "..."
                lbl = QLabel(f"<b>{nome_exibicao}</b> (0/{total_runs} runs)")
                lbl.setFixedWidth(170)
                lbl.setToolTip(lig) 
                linha.addWidget(lbl)
                
                barra = QProgressBar()
                barra.setValue(0)
                barra.setStyleSheet("QProgressBar { border: 1px solid #bbb; border-radius: 5px; text-align: right; margin-right: 30px; font-weight: normal; color: black; } QProgressBar::chunk { background-color: #2b78e4; border-radius: 4px; }")
                linha.addWidget(barra)
                self.layout_batch.addLayout(linha)
                self.labels_ligantes[lig] = lbl
                self.barras_ligantes[lig] = barra

            self.worker = DockingWorker(self.pacote_docking)
            self.worker.sinal_log.connect(self.adicionar_log)
            self.worker.sinal_progresso_geral.connect(self.atualizar_progresso)
            self.worker.sinal_progresso_batch.connect(self.atualizar_progresso_batch)
            self.worker.sinal_nova_pose.connect(self.adicionar_pose)
            self.worker.sinal_terminal_raw.connect(self.adicionar_terminal_raw)
            self.worker.sinal_script.connect(self.exibir_script)
            self.worker.sinal_finalizado.connect(self._tratar_finalizacao)
            self.worker.start()

    def _tratar_finalizacao(self, sucesso):
        if hasattr(self, 'timer_relogio'):
            self.timer_relogio.stop()
        if sucesso:
            self.finalizar_sucesso()
        else:
            self.fase_atual = "CANCELADO"
            self.lbl_passo_atual.setText("Execution Failed.")
            self._configurar_btn_acao("Close", "#757575", "#616161")

    def atualizar_progresso_batch(self, nome_ligante, run_atual, total_runs, porcentagem):
        if hasattr(self, 'barras_ligantes') and nome_ligante in self.barras_ligantes:
            nome_exibicao = nome_ligante if len(nome_ligante) <= 15 else nome_ligante[:12] + "..."
            self.labels_ligantes[nome_ligante].setText(f"<b>{nome_exibicao}</b> ({run_atual}/{total_runs} runs)")
            self.barras_ligantes[nome_ligante].setValue(porcentagem)

    def atualizar_progresso(self, porcentagem, texto_passo):
        self.barra_progresso.setValue(porcentagem)
        self.lbl_passo_atual.setText(texto_passo)
        
    def atualizar_relogio(self):
        if hasattr(self, 'tempo_inicio'):
            agora = QDateTime.currentDateTime()
            segundos_decorridos = self.tempo_inicio.secsTo(agora)
            self.lbl_decorrido.setText(f"<b>Elapsed:</b> {QTime(0, 0).addSecs(segundos_decorridos).toString('hh:mm:ss')}")
            pct = self.barra_progresso.value()
            if 0 < pct < 100:
                segundos_totais = segundos_decorridos * (100.0 / pct)
                segundos_restantes = max(0, int(segundos_totais - segundos_decorridos))
                self.lbl_estimado.setText(f"<b>Estimated:</b> {QTime(0, 0).addSecs(segundos_restantes).toString('hh:mm:ss')}")
            elif pct == 100:
                self.lbl_estimado.setText("<b>Estimated:</b> 00:00:00")

    def adicionar_log(self, mensagem, cor_hex="black"):
        hora = QDateTime.currentDateTime().toString("hh:mm:ss")
        linha = self.tabela_log.rowCount()
        self.tabela_log.insertRow(linha)
        it_t, it_m = QTableWidgetItem(hora), QTableWidgetItem(mensagem)
        it_t.setForeground(QColor(cor_hex))
        it_m.setForeground(QColor(cor_hex))
        self.texto_log_completo += f"[{hora}] {mensagem}\n"
        self.tabela_log.setItem(linha, 0, it_t)
        self.tabela_log.setItem(linha, 1, it_m)
        self.tabela_log.scrollToBottom()
        
    def exibir_script(self, conteudo):
        self.texto_script.setPlainText(conteudo)

    def adicionar_pose(self, ligante, run, pose, seed, afinidade, rmsd, pdbqt_text=""):
        if ligante not in self.dados_poses_memoria:
            self.dados_poses_memoria[ligante] = {}
        if run not in self.dados_poses_memoria[ligante]:
            self.dados_poses_memoria[ligante][run] = []
        tem_ref = getattr(self, 'ref_rmsd', 'None') != "None"
        caixa_rmsd = self.tabela_poses.adicionar_linha(ligante, run, pose, seed, afinidade, rmsd, tem_ref)
        self.dados_poses_memoria[ligante][run].append({
            "pose": pose, "seed": seed, "affinity": afinidade, "rmsd": rmsd, "pdbqt_text": pdbqt_text,
            "caixa_ui": caixa_rmsd 
        })

    def finalizar_sucesso(self):
        self.fase_atual = "CONCLUIDO"
        self.lbl_passo_atual.setText("Completed.")
        self.lbl_estimado.setText("<b>Estimated:</b> 00:00:00")
        if hasattr(self, 'timer_relogio'):
            self.timer_relogio.stop()
        self.adicionar_log("Calculation finished! Auto-saving results...", "#388e3c")
        
        try:
            resultados = exportar_resultados(
                self.pacote_docking, self.dados_poses_memoria, 
                self.texto_log_completo, self.texto_terminal.toPlainText(), self.texto_script.toPlainText()
            )
            self.caminho_salvo = resultados["pasta"]
            self.caminho_complexo = resultados["complexo_mpas"]
            
            for aviso in resultados.get("avisos_ui", []):
                if aviso:
                    self.adicionar_log(aviso, "#ff9800")

            if getattr(self, 'ref_rmsd', 'None') != "None":
                for _, runs in self.dados_poses_memoria.items():
                    for _, lista_poses in runs.items():
                        for p in lista_poses:
                            if p.get("caixa_ui") is not None:
                                p["caixa_ui"].setText(p.get("true_rmsd_str", "N/A"))
                                p["caixa_ui"].setForeground(QColor("black"))
            
            self.adicionar_log(f"All data securely saved at: {self.caminho_salvo}", "#388e3c")
            self._configurar_btn_acao("Open in Build Complex", "#ff9800", "#f57c00")
        except Exception as e:
            self.adicionar_log(f"Error saving results: {str(e)}", "#d32f2f")

    def gerenciar_clique(self):
        if self.fase_atual == "RODANDO":
            if hasattr(self, 'worker') and self.worker.isRunning():
                try:
                    if hasattr(self.worker, 'cancelar'):
                        self.worker.cancelar()
                    elif hasattr(self.worker, 'parar'):
                        self.worker.parar()
                except Exception:
                    pass
            if hasattr(self, 'timer_relogio'):
                self.timer_relogio.stop()
            self.fase_atual = "CANCELADO"
            self.adicionar_log("Process aborted by user.", "#d32f2f")
            self.lbl_passo_atual.setText("Aborted.")
            self._configurar_btn_acao("Close", "#757575", "#616161")
        elif self.fase_atual in ("CONCLUIDO", "CANCELADO"):
            if self.fase_atual == "CONCLUIDO":
                janela_principal = self.parent()
                if hasattr(janela_principal, 'protein_view'):
                    from menubar.tool_menu.build_complex_ui import BuildComplexTab
                    aba_complexo = BuildComplexTab(janela_principal)
                    janela_principal.protein_view("Build Complex", aba_complexo)
                    aba_complexo.importar_arquivos([self.caminho_complexo])
            self.accept()

    def adicionar_terminal_raw(self, texto):
        cursor = self.texto_terminal.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText(texto)
        self.texto_terminal.setTextCursor(cursor)
        self.texto_terminal.ensureCursorVisible()
