import csv
import base64
from typing import List
from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QColor, QAction
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, 
                             QCheckBox, QPushButton, QTableWidget, QTableWidgetItem, 
                             QHeaderView, QSplitter, QFrame, QMenu, QFileDialog, 
                             QMessageBox, QLineEdit)

from menubar.tool_menu.ramachandran_calc import ResiduoRamachandran, calcular_estatisticas
from menubar.tool_menu.ramachandran_html import gerar_html_ramachandran

class RamachandranTab(QWidget):
    def __init__(self, residuos: List[ResiduoRamachandran], nome_proteina: str, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.residuos = residuos
        self.nome_proteina = nome_proteina
        self.estatisticas = calcular_estatisticas(residuos)

        self.setObjectName("RamachandranTab")
        self.setStyleSheet("#RamachandranTab { background-color: #ffffff; }")
        self.layout_principal = QVBoxLayout(self)
        self.layout_principal.setContentsMargins(0, 0, 0, 0)
        self.layout_principal.setSpacing(0)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setHandleWidth(1)
        self.splitter.setStyleSheet("QSplitter::handle { background-color: #cbd5e1; }")
        self.layout_principal.addWidget(self.splitter)

        self._montar_painel_esquerdo()
        self._montar_painel_direito()

    def _montar_painel_esquerdo(self):
        self.painel_esq = QWidget()
        self.painel_esq.setObjectName("painelRamaEsq")
        self.painel_esq.setFixedWidth(380)
        self.painel_esq.setStyleSheet("#painelRamaEsq { background-color: #f8fafc; border-right: 1px solid #cbd5e1; }")

        layout = QVBoxLayout(self.painel_esq)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # 1. Header do Modulo
        header_row = QHBoxLayout()
        badge = QLabel("RAMACHANDRAN PLOT")
        badge.setStyleSheet("background-color: #1e5aab; color: white; font-size: 10px; font-weight: bold; padding: 3px 8px; border-radius: 4px;")
        header_row.addWidget(badge)

        lbl_tit = QLabel(f"<b>{self.nome_proteina}</b>")
        lbl_tit.setStyleSheet("color: #0f172a; font-size: 12px;")
        header_row.addWidget(lbl_tit)
        header_row.addStretch()
        layout.addLayout(header_row)

        # 2. Cards de Metricas Estatisticas
        box_cards = QHBoxLayout()
        box_cards.setSpacing(6)

        def criar_card(titulo, valor, cor, subtxt):
            card = QFrame()
            card.setStyleSheet(f"QFrame {{ background: white; border: 1px solid #e2e8f0; border-top: 3px solid {cor}; border-radius: 5px; padding: 6px; }}")
            l_card = QVBoxLayout(card)
            l_card.setContentsMargins(4, 4, 4, 4)
            l_card.setSpacing(2)
            lbl_v = QLabel(valor)
            lbl_v.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {cor};")
            lbl_t = QLabel(titulo)
            lbl_t.setStyleSheet("font-size: 9px; font-weight: bold; color: #64748b;")
            lbl_s = QLabel(subtxt)
            lbl_s.setStyleSheet("font-size: 9px; color: #94a3b8;")
            l_card.addWidget(lbl_t)
            l_card.addWidget(lbl_v)
            l_card.addWidget(lbl_s)
            return card

        c_fav = criar_card("FAVOURED", f"{self.estatisticas['favoured']}%", "#1e5aab", f"{self.estatisticas['favoured_count']} residues")
        c_allw = criar_card("ALLOWED", f"{self.estatisticas['allowed']}%", "#0d7a53", f"{self.estatisticas['allowed_count']} residues")
        c_out = criar_card("OUTLIERS", f"{self.estatisticas['outliers']}%", "#d9383a", f"{self.estatisticas['outliers_count']} residues")

        for c in [c_fav, c_allw, c_out]:
            box_cards.addWidget(c)
        layout.addLayout(box_cards)

        # 3. Filtros de Cadeia e Categoria
        box_filtros = QHBoxLayout()
        box_filtros.setSpacing(6)

        cadeias_unicas = sorted(list(set(r.chain for r in self.residuos)))
        self.combo_cadeia = QComboBox()
        self.combo_cadeia.addItem("All Chains", "ALL")
        for c in cadeias_unicas:
            self.combo_cadeia.addItem(f"Chain {c}", c)
        self.combo_cadeia.currentIndexChanged.connect(self._ao_filtrar)
        box_filtros.addWidget(self.combo_cadeia)

        self.combo_tipo = QComboBox()
        for txt, val in [("All Types", "ALL"), ("General Residues", "General"), ("Glycine (Gly)", "Glycine"), ("Proline (Pro)", "Proline")]:
            self.combo_tipo.addItem(txt, val)
        self.combo_tipo.currentIndexChanged.connect(self._ao_filtrar)
        box_filtros.addWidget(self.combo_tipo)
        layout.addLayout(box_filtros)

        # 4. Busca e Checkbox de Outliers
        box_busca = QHBoxLayout()
        self.txt_busca = QLineEdit()
        self.txt_busca.setPlaceholderText("Search residue (e.g. VAL, 45)...")
        self.txt_busca.setStyleSheet("padding: 4px 8px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 11px;")
        self.txt_busca.textChanged.connect(self._atualizar_tabela)
        box_busca.addWidget(self.txt_busca)

        self.chk_apenas_outliers = QCheckBox("Outliers Only")
        self.chk_apenas_outliers.setChecked(True)
        self.chk_apenas_outliers.setStyleSheet("font-size: 11px; font-weight: 600; color: #334155;")
        self.chk_apenas_outliers.stateChanged.connect(self._atualizar_tabela)
        box_busca.addWidget(self.chk_apenas_outliers)
        layout.addLayout(box_busca)

        # 5. Tabela de Residuos
        self.tabela = QTableWidget()
        self.tabela.setColumnCount(6)
        self.tabela.setHorizontalHeaderLabels(["Res", "No", "Chain", "Phi (φ)", "Psi (ψ)", "Status"])
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabela.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tabela.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.tabela.setStyleSheet(
            "QTableWidget { background-color: #ffffff; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 11px; outline: none; } "
            "QTableWidget::item { border: none; padding: 3px 4px; border-bottom: 1px solid #f1f5f9; } "
            "QTableWidget::item:hover { background-color: #f0f7ff; } "
            "QTableWidget::item:selected { background-color: #e0edff; color: #1e5aab; font-weight: bold; } "
            "QHeaderView::section { background: #f1f5f9; padding: 4px; font-weight: bold; border: none; font-size: 10px; color: #475569; }"
        )
        self.tabela.itemSelectionChanged.connect(self._ao_selecionar_tabela)
        layout.addWidget(self.tabela, stretch=1)

        # 6. Botao de Exportacao
        btn_export = QPushButton("Export ▼")
        btn_export.setStyleSheet("QPushButton { background-color: #1e5aab; color: white; border: none; border-radius: 5px; padding: 8px 16px; font-size: 12px; font-weight: bold; } QPushButton:hover { background-color: #154589; }")
        menu_export = QMenu(self)
        menu_export.setStyleSheet(
            "QMenu { background-color: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 4px; } "
            "QMenu::item { background-color: transparent; color: #1e293b; padding: 6px 16px; border-radius: 4px; font-size: 11px; } "
            "QMenu::item:selected, QMenu::item:hover { background-color: #1e5aab; color: #ffffff; font-weight: bold; }"
        )
        for txt, fn in [("Export Plot as PNG Image (*.png)", self._exportar_png),
                        ("Export Plot as SVG Vector (*.svg)", self._exportar_svg),
                        ("Export Residues Table as CSV (*.csv)", self._exportar_csv)]:
            menu_export.addAction(txt).triggered.connect(fn)
        btn_export.setMenu(menu_export)
        layout.addWidget(btn_export)

        self.splitter.addWidget(self.painel_esq)
        self._atualizar_tabela()

    def _montar_painel_direito(self):
        self.web_view = QWebEngineView()
        self.web_view.page().setBackgroundColor(QColor(255, 255, 255))
        self.web_view.setStyleSheet("background-color: #ffffff; border: none;")
        self.web_view.titleChanged.connect(self._ao_mudar_titulo_web)

        html_conteudo = gerar_html_ramachandran(self.residuos, self.nome_proteina)
        self.web_view.setHtml(html_conteudo)
        self.splitter.addWidget(self.web_view)
        self.splitter.setSizes([380, 800])

    def _ao_filtrar(self):
        cad = self.combo_cadeia.currentData()
        tipo = self.combo_tipo.currentData()
        self.web_view.page().runJavaScript(f"aplicarFiltro('{cad}', '{tipo}');")
        self._atualizar_tabela()

    def _atualizar_tabela(self):
        cad_filtro = self.combo_cadeia.currentData()
        tipo_filtro = self.combo_tipo.currentData()
        apenas_out = self.chk_apenas_outliers.isChecked()
        busca = self.txt_busca.text().strip().upper()

        filtrados = []
        for r in self.residuos:
            if cad_filtro != "ALL" and r.chain != cad_filtro: continue
            if tipo_filtro != "ALL" and r.tipo_res != tipo_filtro: continue
            if apenas_out and r.categoria != "Outlier": continue
            if busca:
                chave = f"{r.resn} {r.resi} {r.chain}".upper()
                if busca not in chave: continue
            filtrados.append(r)

        self.tabela.blockSignals(True)
        self.tabela.setRowCount(len(filtrados))
        for row, r in enumerate(filtrados):
            it_res = QTableWidgetItem(r.resn)
            it_num = QTableWidgetItem(str(r.resi))
            it_cad = QTableWidgetItem(r.chain)
            it_phi = QTableWidgetItem(f"{r.phi:.1f}°")
            it_psi = QTableWidgetItem(f"{r.psi:.1f}°")
            it_st = QTableWidgetItem(r.categoria)

            # Cores de status
            if r.categoria == "Outlier":
                it_st.setForeground(QColor("#d9383a"))
            elif r.categoria == "Allowed":
                it_st.setForeground(QColor("#0d7a53"))
            else:
                it_st.setForeground(QColor("#1e5aab"))

            for col, item in enumerate([it_res, it_num, it_cad, it_phi, it_psi, it_st]):
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setData(Qt.ItemDataRole.UserRole, (r.chain, r.resi))
                self.tabela.setItem(row, col, item)
        self.tabela.blockSignals(False)

    def _ao_selecionar_tabela(self):
        itens = self.tabela.selectedItems()
        if not itens: return
        chain, resi = itens[0].data(Qt.ItemDataRole.UserRole)
        self.web_view.page().runJavaScript(f"selecionarResiduo('{chain}', {resi});")

    def _ao_mudar_titulo_web(self, titulo):
        if titulo and titulo.startswith("MOLPAS_RAMA_SEL:"):
            _, chain, resi_str = titulo.split(":")
            resi = int(resi_str)
            for row in range(self.tabela.rowCount()):
                item = self.tabela.item(row, 0)
                if item and item.data(Qt.ItemDataRole.UserRole) == (chain, resi):
                    self.tabela.blockSignals(True)
                    self.tabela.selectRow(row)
                    self.tabela.scrollToItem(item)
                    self.tabela.blockSignals(False)
                    break

    def _exportar_csv(self):
        caminho, _ = QFileDialog.getSaveFileName(self, "Export Ramachandran Data", f"ramachandran_{self.nome_proteina}.csv", "CSV Files (*.csv)")
        if not caminho: return
        try:
            with open(caminho, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["Chain", "Residue", "ResSeq", "Phi", "Psi", "Category", "Region", "ResType"])
                for r in self.residuos:
                    writer.writerow([r.chain, r.resn, r.resi, r.phi, r.psi, r.categoria, r.regiao, r.tipo_res])
            QMessageBox.information(self, "Success", f"Ramachandran data exported successfully to:\n{caminho}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to export CSV: {e}")

    def _exportar_png(self):
        caminho, _ = QFileDialog.getSaveFileName(self, "Export Ramachandran Plot (PNG)", f"ramachandran_{self.nome_proteina}.png", "PNG Images (*.png)")
        if not caminho: return
        self.web_view.page().runJavaScript("exportarPNG();", lambda data_url: self._salvar_png(data_url, caminho))

    def _salvar_png(self, data_url, caminho):
        try:
            if data_url and "base64," in data_url:
                header, encoded = data_url.split("base64,", 1)
                dados_binarios = base64.b64decode(encoded)
                with open(caminho, 'wb') as f:
                    f.write(dados_binarios)
                QMessageBox.information(self, "Success", f"Plot image successfully exported to:\n{caminho}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save PNG: {e}")

    def _exportar_svg(self):
        caminho, _ = QFileDialog.getSaveFileName(self, "Export Ramachandran Plot (SVG)", f"ramachandran_{self.nome_proteina}.svg", "SVG Vector Images (*.svg)")
        if not caminho: return
        try:
            # Constrói o gráfico vetorial SVG puro
            w, h = 800, 800
            pad = 80
            svg_linhas = [
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
                '<rect width="100%" height="100%" fill="#ffffff"/>',
                f'<rect x="{pad}" y="{pad}" width="{w - 2*pad}" height="{h - 2*pad}" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>'
            ]
            # Linha central (0, 0)
            cx = pad + (w - 2*pad) / 2
            cy = pad + (h - 2*pad) / 2
            svg_linhas.append(f'<line x1="{cx}" y1="{pad}" x2="{cx}" y2="{h - pad}" stroke="#94a3b8" stroke-width="1.2"/>')
            svg_linhas.append(f'<line x1="{pad}" y1="{cy}" x2="{w - pad}" y2="{cy}" stroke="#94a3b8" stroke-width="1.2"/>')

            for r in self.residuos:
                px = pad + ((r.phi + 180) / 360) * (w - 2*pad)
                py = pad + ((180 - r.psi) / 360) * (h - 2*pad)
                if r.categoria == "Outlier":
                    svg_linhas.append(f'<rect x="{px - 4}" y="{py - 4}" width="8" height="8" fill="#d9383a" transform="rotate(45 {px} {py})"/>')
                elif r.categoria == "Allowed":
                    svg_linhas.append(f'<circle cx="{px}" cy="{py}" r="3.5" fill="#0d7a53"/>')
                else:
                    svg_linhas.append(f'<circle cx="{px}" cy="{py}" r="3" fill="#1e5aab" fill-opacity="0.8"/>')

            svg_linhas.append('</svg>')
            with open(caminho, 'w', encoding='utf-8') as f:
                f.write("\n".join(svg_linhas))
            QMessageBox.information(self, "Success", f"Vector SVG successfully exported to:\n{caminho}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save SVG: {e}")
