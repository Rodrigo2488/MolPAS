import math
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, 
    QTableWidgetItem, QHeaderView, QPushButton, QCheckBox, QWidget
)
from PyQt6.QtCore import Qt

AMINOACIDOS_FLEXIVEIS = {
    "ARG", "LYS", "MET", "GLU", "GLN", "LEU", "ILE", "VAL",
    "THR", "SER", "CYS", "TYR", "PHE", "TRP", "HIS", "ASP", "ASN"
}

class DialogFlexibleResidues(QDialog):
    def __init__(self, receptor_conteudo, box_center=(0.0, 0.0, 0.0), selecionados_iniciais=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Flexible Residues")
        self.resize(580, 500)
        self.box_center = box_center
        self.selecionados_iniciais = set(selecionados_iniciais or [])
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)
        
        cx, cy, cz = self.box_center
        origem_info = f"<b>Grid Box Center ({cx:.2f}, {cy:.2f}, {cz:.2f}) Å</b>"
        if abs(cx) < 1e-3 and abs(cy) < 1e-3 and abs(cz) < 1e-3:
            origem_info += "<br><span style='color: #b71c1c;'>⚠️ Grid Box is at Cartesian origin (0, 0, 0). To evaluate distances relative to the binding pocket, select a Cavity in step 2.</span>"
            
        lbl_info = QLabel(
            "<b>Select sidechains to remain flexible during docking:</b><br>"
            f"<small style='color: #444;'>Distances measured relative to: {origem_info}<br>"
            "Sorted by proximity. Recommended: 1 to 5 residues.</small>"
        )
        layout.addWidget(lbl_info)
        
        self.tabela = QTableWidget()
        self.tabela.setColumnCount(5)
        self.tabela.setHorizontalHeaderLabels(["Select", "Chain", "Residue", "Number", "Distance (Å)"])
        self.tabela.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        for i in range(1, 5):
            self.tabela.horizontalHeader().setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabela.setStyleSheet("""
            QTableWidget {
                background-color: white;
                gridline-color: #e8e8e8;
                selection-background-color: #e8f0fe;
                selection-color: #202124;
                border: 1px solid #d0d0d0;
                border-radius: 4px;
            }
            QHeaderView::section {
                background-color: #f1f3f4;
                font-weight: bold;
                border: 1px solid #d8d8d8;
                padding: 4px;
            }
        """)
        layout.addWidget(self.tabela)
        
        self.residuos_dados = self._extrair_residuos(receptor_conteudo)
        self._preencher_tabela()
        
        self.tabela.cellClicked.connect(self._on_cell_clicked)
        
        self.lbl_status = QLabel()
        self._atualizar_contador()
        layout.addWidget(self.lbl_status)
        
        layout_acoes = QHBoxLayout()
        btn_auto = QPushButton("Select Pocket (< 5 Å)")
        btn_auto.setToolTip("Auto-select up to 5 flexible residues closest to the Grid Box center")
        btn_auto.clicked.connect(self._auto_selecionar_bolso)
        layout_acoes.addWidget(btn_auto)
        
        btn_limpar = QPushButton("Clear Selection")
        btn_limpar.clicked.connect(self._limpar_selecao)
        layout_acoes.addWidget(btn_limpar)
        layout_acoes.addStretch()
        layout.addLayout(layout_acoes)
        
        layout_botoes = QHBoxLayout()
        layout_botoes.addStretch()
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        layout_botoes.addWidget(btn_cancel)
        
        btn_ok = QPushButton("OK")
        btn_ok.setStyleSheet("background-color: #2b78e4; color: white; font-weight: bold; padding: 6px 20px; border-radius: 4px;")
        btn_ok.clicked.connect(self.accept)
        layout_botoes.addWidget(btn_ok)
        layout.addLayout(layout_botoes)

    def _extrair_residuos(self, conteudo):
        residuos = {}
        for linha in (conteudo or "").splitlines():
            if linha.startswith("ATOM") and len(linha) >= 54:
                resn = linha[17:20].strip().upper()
                if resn not in AMINOACIDOS_FLEXIVEIS:
                    continue
                cad = linha[21].strip() or "A"
                resi_str = linha[22:26].strip()
                try: resi_num = int(resi_str)
                except ValueError: resi_num = resi_str
                chave = (cad, resn, resi_str, resi_num)
                nome_at = linha[12:16].strip().upper()
                try:
                    x, y, z = float(linha[30:38]), float(linha[38:46]), float(linha[46:54])
                    if chave not in residuos:
                        residuos[chave] = {"ca": None, "coords": []}
                    residuos[chave]["coords"].append((x, y, z))
                    if nome_at == "CA":
                        residuos[chave]["ca"] = (x, y, z)
                except ValueError:
                    pass
        
        lista = []
        cx, cy, cz = self.box_center
        for (cad, resn, resi_str, resi_num), dados in residuos.items():
            ref_coord = dados["ca"]
            if not ref_coord and dados["coords"]:
                ref_coord = dados["coords"][0]
            dist = 999.0
            if ref_coord:
                dist = math.sqrt((ref_coord[0]-cx)**2 + (ref_coord[1]-cy)**2 + (ref_coord[2]-cz)**2)
            lista.append({
                "chain": cad, "resn": resn, "resi": resi_str, 
                "resi_num": resi_num, "dist": dist, "meeko_id": f"{cad}:{resi_str}"
            })
        
        lista.sort(key=lambda item: item["dist"])
        return lista

    def _preencher_tabela(self):
        self.tabela.setRowCount(len(self.residuos_dados))
        for row, res in enumerate(self.residuos_dados):
            container = QWidget()
            box_layout = QHBoxLayout(container)
            box_layout.setContentsMargins(8, 0, 8, 0)
            box_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            chk = QCheckBox()
            esta_marcado = res["meeko_id"] in self.selecionados_iniciais
            chk.setChecked(esta_marcado)
            chk.toggled.connect(lambda _, r=row: self._atualizar_contador())
            box_layout.addWidget(chk)
            self.tabela.setCellWidget(row, 0, container)
            
            for col, val in enumerate([res["chain"], res["resn"], str(res["resi"]), f"{res['dist']:.2f}"], 1):
                it = QTableWidgetItem(val)
                it.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tabela.setItem(row, col, it)

    def _on_cell_clicked(self, row, col):
        if col > 0:
            w = self.tabela.cellWidget(row, 0)
            if w:
                chk = w.findChild(QCheckBox)
                if chk:
                    chk.toggle()

    def _auto_selecionar_bolso(self):
        selecionados_auto = 0
        for r in range(self.tabela.rowCount()):
            w = self.tabela.cellWidget(r, 0)
            if w:
                chk = w.findChild(QCheckBox)
                res = self.residuos_dados[r]
                if chk:
                    if res["dist"] <= 5.0 and selecionados_auto < 5:
                        chk.setChecked(True)
                        selecionados_auto += 1
                    else:
                        chk.setChecked(False)
        self._atualizar_contador()

    def _limpar_selecao(self):
        for r in range(self.tabela.rowCount()):
            w = self.tabela.cellWidget(r, 0)
            if w:
                chk = w.findChild(QCheckBox)
                if chk:
                    chk.setChecked(False)
        self._atualizar_contador()

    def _atualizar_contador(self):
        qtd = len(self.obter_residuos_selecionados())
        if qtd == 0:
            self.lbl_status.setText("Selected: <b>0</b> residues")
            self.lbl_status.setStyleSheet("color: #555;")
        elif qtd <= 5:
            self.lbl_status.setText(f"Selected: <b style='color: #2b78e4;'>{qtd}</b> residues (Recommended: max 5)")
            self.lbl_status.setStyleSheet("color: black;")
        else:
            self.lbl_status.setText(f"Selected: <b style='color: #d32f2f;'>{qtd}</b> residues — <i>Warning: >5 residues may drastically slow down search</i>")
            self.lbl_status.setStyleSheet("color: #d32f2f;")

    def obter_residuos_selecionados(self):
        selecionados = []
        for r in range(self.tabela.rowCount()):
            w = self.tabela.cellWidget(r, 0)
            if w:
                chk = w.findChild(QCheckBox)
                if chk and chk.isChecked():
                    selecionados.append(self.residuos_dados[r]["meeko_id"])
        return selecionados
