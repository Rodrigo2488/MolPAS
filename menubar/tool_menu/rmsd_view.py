from PyQt6.QtCore import Qt
from viewer.view import Simple3DViewer
from menubar.tool_menu.rmsd import RMSDResult
from menubar.tool_menu.rmsd_widgets import (RMSDScaleBar, criar_celula_checkbox, copiar_resultado_rmsd)
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,QFileDialog, QMessageBox, 
                             QSplitter, QFrame, QTableWidget, QTableWidgetItem, QHeaderView)

class RMSDResultTab(QWidget):

    def __init__(self, resultado: RMSDResult, ref_nome: str, prb_nome: str, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.resultado = resultado
        self.ref_nome = ref_nome
        self.prb_nome = prb_nome

        self.chk_ref = None
        self.chk_prb = None

        layout_principal = QVBoxLayout(self)
        layout_principal.setContentsMargins(5, 5, 5, 5)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ── Painel Esquerdo (Controles e Métricas) ──────────────────────────
        painel_esq = QWidget()
        painel_esq.setObjectName("painelEsquerdo")
        painel_esq.setFixedWidth(380)
        painel_esq.setStyleSheet(
            "#painelEsquerdo { background-color: #f8f9fa; border-right: 1px solid #ddd; }"
        )

        layout_esq = QVBoxLayout(painel_esq)
        layout_esq.setContentsMargins(14, 15, 14, 14)
        layout_esq.setSpacing(10)

        header_row = QHBoxLayout()
        header_row.setSpacing(8)
        mode_label = "SUPERPOSITION (KABSCH)" if self.resultado.is_aligned else "IN-SITU (DOCKING POSE)"
        mode_bg = "#2b78e4" if self.resultado.is_aligned else "#6f42c1"

        badge = QLabel(mode_label)
        badge.setStyleSheet(
            f"background-color: {mode_bg}; color: white; font-size: 9px; font-weight: bold; "
            f"padding: 2px 7px; border-radius: 3px; border: none;"
        )
        badge.setFixedHeight(18)
        header_row.addWidget(badge)

        lbl_titulo = QLabel("<b>MOLECULAR RMSD RESULT</b>")
        lbl_titulo.setStyleSheet("color: #2b78e4; font-size: 13px; border: none;")
        header_row.addWidget(lbl_titulo)
        header_row.addStretch()
        layout_esq.addLayout(header_row)

        # Card RMSD
        card_rmsd = QFrame()
        card_rmsd.setStyleSheet(
            "QFrame { background-color: #ffffff; border: 1px solid #e0e0e0; border-radius: 7px; }"
        )
        layout_card = QVBoxLayout(card_rmsd)
        layout_card.setContentsMargins(12, 10, 12, 10)
        layout_card.setSpacing(5)

        lbl_score_label = QLabel("RMSD (Root-Mean-Square Deviation)")
        lbl_score_label.setStyleSheet("color: #666; font-size: 10px; font-weight: bold; border: none;")
        layout_card.addWidget(lbl_score_label)

        self.lbl_rmsd_valor = QLabel(f"{self.resultado.rmsd:.4f} Å")
        self.lbl_rmsd_valor.setStyleSheet(
            f"font-size: 32px; font-weight: bold; color: {self.resultado.status_color}; border: none;"
        )
        layout_card.addWidget(self.lbl_rmsd_valor)

        interp_badge = QLabel(self.resultado.interpretation)
        interp_badge.setStyleSheet(
            f"font-size: 11px; color: #ffffff; background: {self.resultado.status_color}; "
            f"padding: 4px 8px; border-radius: 4px; border: none; font-weight: bold;"
        )
        interp_badge.setWordWrap(True)
        layout_card.addWidget(interp_badge)

        layout_card.addWidget(RMSDScaleBar(self.resultado.rmsd))
        layout_esq.addWidget(card_rmsd)

        # Card Detalhes
        lbl_detalhes = QLabel("<b>CALCULATION DETAILS</b>")
        lbl_detalhes.setStyleSheet("color: #2b78e4; font-size: 11px; margin-top: 4px; border: none;")
        layout_esq.addWidget(lbl_detalhes)

        card_detalhes = QFrame()
        card_detalhes.setStyleSheet(
            "background-color: #ffffff; border: 1px solid #e0e0e0; border-radius: 7px;"
        )
        layout_det = QVBoxLayout(card_detalhes)
        layout_det.setContentsMargins(12, 8, 12, 8)
        layout_det.setSpacing(0)

        def _add_row(label: str, valor: str, divider: bool = True, cor: str = "#222"):
            h_lay = QHBoxLayout()
            h_lay.setContentsMargins(0, 5, 0, 5)
            lbl_k = QLabel(label)
            lbl_k.setStyleSheet("color: #777; font-size: 11px; border: none;")
            lbl_v = QLabel(valor)
            lbl_v.setStyleSheet(f"color: {cor}; font-size: 11px; font-weight: bold; border: none;")
            lbl_v.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            lbl_v.setWordWrap(True)
            h_lay.addWidget(lbl_k, stretch=2)
            h_lay.addWidget(lbl_v, stretch=3)
            layout_det.addLayout(h_lay)

            if divider:
                div = QFrame()
                div.setFrameShape(QFrame.Shape.HLine)
                div.setStyleSheet("color: #f0f0f0; border: none; background: #f0f0f0;")
                div.setFixedHeight(1)
                layout_det.addWidget(div)

        _add_row("Method:", self.resultado.method_used)
        _add_row("Max Drift (d_max):", f"{self.resultado.max_deviation:.4f} Å")
        _add_row("Atoms Evaluated:", f"{self.resultado.aligned_atoms} / {self.resultado.total_atoms}")

        raw = getattr(self.resultado, 'total_atoms_raw', 0)
        tipo = "Heavy Atoms Only" if raw > 0 and self.resultado.total_atoms < raw else "All Atoms"
        _add_row("Atom Types:", tipo, divider=self.resultado.chiral_inverted)

        if self.resultado.chiral_inverted:
            _add_row("Chirality:", "Stereocenter Inverted ⚠", divider=False, cor="#dc3545")

        layout_esq.addWidget(card_detalhes)

        # Tabela Camadas
        lbl_camadas = QLabel("<b>STRUCTURE LAYERS</b>")
        lbl_camadas.setStyleSheet("color: #2b78e4; font-size: 11px; margin-top: 4px; border: none;")
        layout_esq.addWidget(lbl_camadas)

        self.tabela_estruturas = QTableWidget(2, 3)
        self.tabela_estruturas.setHorizontalHeaderLabels(["", "Role", "Structure Name"])
        self.tabela_estruturas.verticalHeader().setVisible(False)
        self.tabela_estruturas.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.tabela_estruturas.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabela_estruturas.setShowGrid(False)
        self.tabela_estruturas.setStyleSheet("""
            QTableWidget { background-color: #ffffff; border: 1px solid #e0e0e0; border-radius: 7px; font-size: 11px; }
            QHeaderView::section { background-color: #f1f3f5; color: #555555; font-weight: bold; border: none; border-bottom: 1px solid #e0e0e0; padding: 4px; }
            QTableWidget::item { border-bottom: 1px solid #f4f4f4; padding: 4px; }
        """)

        header = self.tabela_estruturas.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.tabela_estruturas.setColumnWidth(0, 36)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)

        self._popular_tabela_estruturas()
        self.tabela_estruturas.cellClicked.connect(self._ao_clicar_celula)
        layout_esq.addWidget(self.tabela_estruturas)

        rotulo_target = "Target (Aligned)" if self.resultado.is_aligned else "Target (In-Situ Pose)"
        lbl_legenda = QLabel(f"● Cyan: Reference  |  ● Magenta: {rotulo_target}")
        lbl_legenda.setStyleSheet("color: #555; font-size: 10px; font-style: italic; border: none;")
        lbl_legenda.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_esq.addWidget(lbl_legenda)

        layout_esq.addStretch()

        # Botões de Ação
        self.btn_copy = QPushButton("Copy Result to Clipboard")
        self.btn_copy.setStyleSheet("""
            QPushButton { font-weight: bold; background-color: #f1f3f5; color: #333; border: 1px solid #ccc; border-radius: 4px; padding: 7px; font-size: 11px; }
            QPushButton:hover { background-color: #e2e6ea; }
        """)
        self.btn_copy.clicked.connect(lambda: copiar_resultado_rmsd(self.resultado, self.ref_nome, self.prb_nome, self))
        layout_esq.addWidget(self.btn_copy)

        btn_exp_txt = "Export Aligned Target…" if self.resultado.is_aligned else "Export Target…"
        self.btn_export = QPushButton(btn_exp_txt)
        self.btn_export.setStyleSheet("""
            QPushButton { font-weight: bold; background-color: #2b78e4; color: white; border-radius: 4px; padding: 8px; font-size: 12px; }
            QPushButton:hover { background-color: #1e5aab; }
        """)
        self.btn_export.clicked.connect(self.exportar_alinhada)
        layout_esq.addWidget(self.btn_export)

        self.btn_novo = QPushButton("New Calculation")
        self.btn_novo.setStyleSheet("""
            QPushButton { font-weight: bold; background-color: #e0e0e0; color: #333; border: 1px solid #ccc; border-radius: 4px; padding: 7px; font-size: 11px; }
            QPushButton:hover { background-color: #d6d6d6; }
        """)
        self.btn_novo.clicked.connect(self.abrir_novo_calculo)
        layout_esq.addWidget(self.btn_novo)

        # ── Painel Direito (Visualizador 3D) ───────────────────────────────
        painel_dir = QWidget()
        layout_dir = QVBoxLayout(painel_dir)
        layout_dir.setContentsMargins(0, 0, 0, 0)
        self.viewer = Simple3DViewer()
        layout_dir.addWidget(self.viewer)

        splitter.addWidget(painel_esq)
        splitter.addWidget(painel_dir)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        layout_principal.addWidget(splitter)
        self._renderizar_sobreposicao()

    def _popular_tabela_estruturas(self):
        w_ref, self.chk_ref = criar_celula_checkbox(0, self._ao_alternar_visibilidade)
        self.tabela_estruturas.setCellWidget(0, 0, w_ref)
        it_ref = QTableWidgetItem("Ref")
        it_ref.setForeground(Qt.GlobalColor.darkCyan)
        self.tabela_estruturas.setItem(0, 1, it_ref)
        self.tabela_estruturas.setItem(0, 2, QTableWidgetItem(f"🧬 {self.ref_nome}"))

        w_prb, self.chk_prb = criar_celula_checkbox(1, self._ao_alternar_visibilidade)
        self.tabela_estruturas.setCellWidget(1, 0, w_prb)
        it_prb = QTableWidgetItem("Target")
        it_prb.setForeground(Qt.GlobalColor.magenta)
        self.tabela_estruturas.setItem(1, 1, it_prb)
        sufixo = "(Aligned)" if self.resultado.is_aligned else "(In-Situ)"
        self.tabela_estruturas.setItem(1, 2, QTableWidgetItem(f"🎯 {self.prb_nome} {sufixo}"))

    def _ao_clicar_celula(self, row: int, col: int):
        if col != 0:
            chk = self.chk_ref if row == 0 else self.chk_prb
            if chk:
                chk.setChecked(not chk.isChecked())

    def _renderizar_sobreposicao(self):
        class DummyMol:
            def __init__(self, c, f, mid):
                self.conteudo, self.formato, self.id = c, f, mid

        mol_ref = DummyMol(self.resultado.ref_block, self.resultado.ref_format, 0)
        mol_prb = DummyMol(self.resultado.aligned_prb_block, self.resultado.prb_format, 1)
        estilos = [
            {"sel": {"model": 0}, "style": {"stick": {"colorscheme": {"prop": "elem", "map": {"C": "#00d2d3"}}, "radius": 0.22}}},
            {"sel": {"model": 1}, "style": {"stick": {"colorscheme": {"prop": "elem", "map": {"C": "#e040fb"}}, "radius": 0.22}}}
        ]
        self.viewer.carregar_moleculas([mol_ref, mol_prb], estilos_customizados=estilos)

    def _ao_alternar_visibilidade(self, model_idx: int, visivel: bool):
        cor_carbon = '#00d2d3' if model_idx == 0 else '#e040fb'
        if visivel:
            js = f"visualizador.setStyle({{model: {model_idx}}}, {{stick: {{colorscheme: {{prop: 'elem', map: {{C: '{cor_carbon}'}}}}, radius: 0.22}}}}); visualizador.render();"
        else:
            js = f"visualizador.setStyle({{model: {model_idx}}}, {{}}); visualizador.render();"
        self.viewer.page().runJavaScript(js)

    def exportar_alinhada(self):
        sufixo = "_aligned" if self.resultado.is_aligned else "_evaluated"
        nome_sug = f"{self.prb_nome}{sufixo}.{self.resultado.prb_format}"
        caminho, _ = QFileDialog.getSaveFileName(self, "Save Target Structure", nome_sug, f"Molecular Structure (*.{self.resultado.prb_format});;All Files (*)")
        if caminho:
            try:
                with open(caminho, 'w', encoding='utf-8') as f:
                    f.write(self.resultado.aligned_prb_block)
                QMessageBox.information(self, "Success", f"Structure successfully saved to:\n{caminho}")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", f"Failed to save structure:\n{str(e)}")

    def abrir_novo_calculo(self):
        if self.parent_window:
            from menubar.tool_menu.rmsd_ui import iniciar_calculo_rmsd
            iniciar_calculo_rmsd(self.parent_window)

    def page(self):
        return self.viewer.page()
