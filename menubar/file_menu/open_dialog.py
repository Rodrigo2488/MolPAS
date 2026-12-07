import os
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTreeWidget, QTreeWidgetItem, QComboBox)
from PyQt6.QtCore import Qt

_CAMINHO_CHECK = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "viewer", "check.svg")).replace("\\", "/")

ESTILO_BASE = f"""
QDialog {{ background-color: #ffffff; }}
QTreeWidget {{ border: 1px solid #cbd5e1; border-radius: 6px; padding: 4px; background-color: #ffffff; font-size: 12px; color: #1e293b; outline: none; }}
QTreeWidget::item {{ padding: 4px 6px; border-radius: 4px; outline: none; border: none; }}
QTreeWidget::item:focus {{ outline: none; border: none; }}
QTreeWidget::item:hover {{ background-color: #f1f5f9; }}
QTreeWidget::item:selected {{ background-color: #ffffff; color: #1e293b; outline: none; border: none; }}
QTreeWidget::indicator {{ width: 17px; height: 17px; border: 1px solid #94a3b8; border-radius: 4px; background-color: #ffffff; margin-right: 6px; }}
QTreeWidget::indicator:hover {{ border-color: #1e5aab; }}
QTreeWidget::indicator:checked {{ background-color: #1e5aab; border-color: #1e5aab; image: url('{_CAMINHO_CHECK}'); }}
QComboBox {{ border: 1px solid #cbd5e1; border-radius: 6px; padding: 5px 10px; background-color: #ffffff; font-size: 12px; color: #1e293b; min-height: 20px; }}
QComboBox:hover {{ border-color: #1e5aab; }}
QComboBox::drop-down {{ border: none; width: 20px; }}
"""
_BTN_IMP = "QPushButton { background-color: #1e5aab; color: white; border: none; border-radius: 6px; padding: 7px 22px; font-size: 12px; font-weight: 600; min-width: 75px; } QPushButton:hover { background-color: #154589; }"
_BTN_CANC = "QPushButton { background-color: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; border-radius: 6px; padding: 7px 18px; font-size: 12px; font-weight: 600; min-width: 75px; } QPushButton:hover { background-color: #e2e8f0; }"
_BTN_ATALHO = "QPushButton { background-color: #f8fafc; border: 1px solid #cbd5e1; border-radius: 4px; padding: 4px 10px; font-size: 11px; font-weight: 600; color: #334155; } QPushButton:hover { background-color: #edf2f7; }"

# Dialogo de selecao de componentes de um complexo PDB
class DialogoSelecaoComplexo(QDialog):
    def __init__(self, nome_arquivo, entidades, tem_workspace_ativo=False, destino_padrao="new", parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Import Complex - {nome_arquivo}")
        self.setFixedSize(460, 440)
        self.setStyleSheet(ESTILO_BASE)
        self.entidades = entidades
        self.tem_workspace_ativo = tem_workspace_ativo
        self.destino_padrao = destino_padrao
        self.selecao = {"cadeias": set(), "ligantes": set(), "aguas": False}
        self.destino = "new"
        self.no_prot = None
        self.no_lig = None
        self.no_wat = None
        self.qtd_aguas = self.entidades.get("qtd_aguas", 0)
        self._montar_ui()

    def _montar_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        lbl_tit = QLabel("Select which molecules to import.")
        lbl_tit.setStyleSheet("font-family: 'Segoe UI Semibold', 'Segoe UI'; font-size: 14px; font-weight: 700; color: #12294d;")
        layout.addWidget(lbl_tit)

        self.arvore = QTreeWidget()
        self.arvore.setHeaderHidden(True)
        self.arvore.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.arvore.blockSignals(True)
        layout.addWidget(self.arvore)

        # 1. Pasta de Proteínas
        cads = sorted(self.entidades.get("cadeias", []))
        if cads:
            self.no_prot = self._criar_pasta(f"Proteins [{len(cads)}/{len(cads)}]", checked=True)
            for c in cads:
                item_c = QTreeWidgetItem(self.no_prot, [f"Chain {c}"])
                item_c.setFlags(item_c.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item_c.setCheckState(0, Qt.CheckState.Checked)
                item_c.setData(0, Qt.ItemDataRole.UserRole, ("cadeia", c))

        # 2. Pasta de Ligantes
        ligs = sorted(self.entidades.get("ligantes", []))
        if ligs:
            self.no_lig = self._criar_pasta(f"Ligands [{len(ligs)}/{len(ligs)}]", checked=True)
            for l in ligs:
                item_l = QTreeWidgetItem(self.no_lig, [f"{l}"])
                item_l.setFlags(item_l.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item_l.setCheckState(0, Qt.CheckState.Checked)
                item_l.setData(0, Qt.ItemDataRole.UserRole, ("ligante", l))

        # 3. Pasta de Águas
        if self.qtd_aguas > 0:
            self.no_wat = self._criar_pasta(f"Water [0/{self.qtd_aguas}]", checked=False)
            item_w = QTreeWidgetItem(self.no_wat, [f"Crystallographic Waters ({self.qtd_aguas} molecules)"])
            item_w.setFlags(item_w.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item_w.setCheckState(0, Qt.CheckState.Unchecked)
            item_w.setData(0, Qt.ItemDataRole.UserRole, ("aguas", True))

        pastas = [p for p in (self.no_prot, self.no_lig, self.no_wat) if p is not None]
        for p in pastas:
            p.setExpanded(len(pastas) == 1)

        self._atualizar_labels()
        self.arvore.blockSignals(False)
        self.arvore.itemChanged.connect(self._ao_mudar_item)
        self.arvore.clearSelection()

        # Opcao de destino do workspace
        box_destino = QHBoxLayout()
        box_destino.setSpacing(10)
        lbl_dest = QLabel("Destination workspace:")
        lbl_dest.setStyleSheet("font-size: 12px; font-weight: 600; color: #334155;")
        box_destino.addWidget(lbl_dest)

        self.combo_destino = QComboBox()
        self.combo_destino.addItem("Create new workspace", "new")
        self.combo_destino.addItem("Add to current workspace", "current")
        if not self.tem_workspace_ativo:
            self.combo_destino.model().item(1).setEnabled(False)
            self.combo_destino.setToolTip("No active 3D workspace open to receive structures.")
        elif self.destino_padrao == "current":
            self.combo_destino.setCurrentIndex(1)
        box_destino.addWidget(self.combo_destino, stretch=1)
        layout.addLayout(box_destino)

        # Botoes de acao
        btn_box = QHBoxLayout()
        btn_box.setSpacing(10)
        btn_box.addStretch()

        btn_cancelar = QPushButton("Cancel")
        btn_cancelar.setStyleSheet(_BTN_CANC)
        btn_cancelar.clicked.connect(self.reject)
        btn_box.addWidget(btn_cancelar)

        btn_importar = QPushButton("Import")
        btn_importar.setStyleSheet(_BTN_IMP)
        btn_importar.clicked.connect(self._confirmar)
        btn_box.addWidget(btn_importar)

        layout.addLayout(btn_box)

    def _criar_pasta(self, titulo, checked=True):
        no = QTreeWidgetItem(self.arvore, [titulo])
        no.setFlags(no.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        no.setCheckState(0, Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
        return no

    def _ao_mudar_item(self, item, col):
        if col != 0: return
        self.arvore.blockSignals(True)
        if item.parent() is None:
            st = item.checkState(0)
            for i in range(item.childCount()): item.child(i).setCheckState(0, st)
        else:
            p = item.parent()
            tot = p.childCount()
            chk = sum(1 for i in range(tot) if p.child(i).checkState(0) == Qt.CheckState.Checked)
            p.setCheckState(0, Qt.CheckState.Checked if chk == tot else (Qt.CheckState.Unchecked if chk == 0 else Qt.CheckState.Checked))
        self._atualizar_labels()
        self.arvore.blockSignals(False)

    def _atualizar_labels(self):
        if self.no_prot:
            tot = self.no_prot.childCount()
            chk = sum(1 for i in range(tot) if self.no_prot.child(i).checkState(0) == Qt.CheckState.Checked)
            self.no_prot.setText(0, f"Proteins [{chk}/{tot}]")
        if self.no_lig:
            tot = self.no_lig.childCount()
            chk = sum(1 for i in range(tot) if self.no_lig.child(i).checkState(0) == Qt.CheckState.Checked)
            self.no_lig.setText(0, f"Ligands [{chk}/{tot}]")
        if self.no_wat:
            chk = (self.no_wat.child(0).checkState(0) == Qt.CheckState.Checked)
            self.no_wat.setText(0, f"Water [{self.qtd_aguas if chk else 0}/{self.qtd_aguas}]")

    def _confirmar(self):
        if self.no_prot:
            for i in range(self.no_prot.childCount()):
                it = self.no_prot.child(i)
                if it.checkState(0) == Qt.CheckState.Checked: self.selecao["cadeias"].add(it.data(0, Qt.ItemDataRole.UserRole)[1])
        if self.no_lig:
            for i in range(self.no_lig.childCount()):
                it = self.no_lig.child(i)
                if it.checkState(0) == Qt.CheckState.Checked: self.selecao["ligantes"].add(it.data(0, Qt.ItemDataRole.UserRole)[1])
        if self.no_wat and self.no_wat.childCount() > 0 and self.no_wat.child(0).checkState(0) == Qt.CheckState.Checked:
            self.selecao["aguas"] = True
        self.destino = self.combo_destino.currentData()
        self.accept()

# Dialogo de selecao de compostos de uma biblioteca SDF/CSV
class DialogoSelecaoBiblioteca(QDialog):
    def __init__(self, nome_arquivo, compostos, tem_workspace_ativo=False, destino_padrao="new", parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Import Compound Library - {nome_arquivo}")
        self.setFixedSize(480, 500)
        self.setStyleSheet(ESTILO_BASE)
        self.compostos = compostos
        self.tem_workspace_ativo = tem_workspace_ativo
        self.destino_padrao = destino_padrao
        self.compostos_selecionados = []
        self.destino = "new"
        self.no_raiz = None
        self._montar_ui()

    def _montar_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        lbl_tit = QLabel(f"Library Compounds ({len(self.compostos)} detected)")
        lbl_tit.setStyleSheet("font-family: 'Segoe UI Semibold', 'Segoe UI'; font-size: 14px; font-weight: 700; color: #12294d;")
        layout.addWidget(lbl_tit)

        box_atalhos = QHBoxLayout()
        box_atalhos.setSpacing(8)
        for txt, acao in [("Select First 10", lambda: self._marcar_faixa(10)), ("Select All", lambda: self._marcar_todos(True)), ("Clear Selection", lambda: self._marcar_todos(False))]:
            btn = QPushButton(txt)
            btn.setStyleSheet(_BTN_ATALHO)
            btn.clicked.connect(acao)
            box_atalhos.addWidget(btn)
        layout.addLayout(box_atalhos)

        self.arvore = QTreeWidget()
        self.arvore.setHeaderHidden(True)
        self.arvore.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.arvore.blockSignals(True)
        layout.addWidget(self.arvore)

        init_chk = min(10, len(self.compostos))
        self.no_raiz = QTreeWidgetItem(self.arvore, [f"Compounds [{init_chk}/{len(self.compostos)}]"])
        self.no_raiz.setFlags(self.no_raiz.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        self.no_raiz.setCheckState(0, Qt.CheckState.Checked if init_chk == len(self.compostos) else Qt.CheckState.Checked)

        for i, mol in enumerate(self.compostos):
            item = QTreeWidgetItem(self.no_raiz, [f"{i + 1}. {mol.nome}"])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(0, Qt.CheckState.Checked if i < 10 else Qt.CheckState.Unchecked)
            item.setData(0, Qt.ItemDataRole.UserRole, i)
        self.no_raiz.setExpanded(True)

        self._atualizar_label()
        self.arvore.blockSignals(False)
        self.arvore.itemChanged.connect(self._ao_mudar_item)
        self.arvore.clearSelection()

        box_destino = QHBoxLayout()
        box_destino.setSpacing(10)
        lbl_dest = QLabel("Destination workspace:")
        lbl_dest.setStyleSheet("font-size: 12px; font-weight: 600; color: #334155;")
        box_destino.addWidget(lbl_dest)

        self.combo_destino = QComboBox()
        self.combo_destino.addItem("Create new workspace", "new")
        self.combo_destino.addItem("Add to current workspace", "current")
        if not self.tem_workspace_ativo:
            self.combo_destino.model().item(1).setEnabled(False)
            self.combo_destino.setToolTip("No active 3D workspace open to receive structures.")
        elif self.destino_padrao == "current":
            self.combo_destino.setCurrentIndex(1)
        box_destino.addWidget(self.combo_destino, stretch=1)
        layout.addLayout(box_destino)

        btn_box = QHBoxLayout()
        btn_box.setSpacing(10)
        btn_box.addStretch()

        btn_cancelar = QPushButton("Cancel")
        btn_cancelar.setStyleSheet(_BTN_CANC)
        btn_cancelar.clicked.connect(self.reject)
        btn_box.addWidget(btn_cancelar)

        btn_importar = QPushButton("Import")
        btn_importar.setStyleSheet(_BTN_IMP)
        btn_importar.clicked.connect(self._confirmar)
        btn_box.addWidget(btn_importar)

        layout.addLayout(btn_box)

    def _ao_mudar_item(self, item, col):
        if col != 0: return
        self.arvore.blockSignals(True)
        if item == self.no_raiz:
            st = item.checkState(0)
            for i in range(self.no_raiz.childCount()): self.no_raiz.child(i).setCheckState(0, st)
        self._atualizar_label()
        self.arvore.blockSignals(False)

    def _atualizar_label(self):
        tot = self.no_raiz.childCount()
        chk = sum(1 for i in range(tot) if self.no_raiz.child(i).checkState(0) == Qt.CheckState.Checked)
        self.no_raiz.setText(0, f"Compounds [{chk}/{tot}]")

    def _marcar_todos(self, estado):
        self.arvore.blockSignals(True)
        st = Qt.CheckState.Checked if estado else Qt.CheckState.Unchecked
        self.no_raiz.setCheckState(0, st)
        for i in range(self.no_raiz.childCount()): self.no_raiz.child(i).setCheckState(0, st)
        self._atualizar_label()
        self.arvore.blockSignals(False)

    def _marcar_faixa(self, limite):
        self.arvore.blockSignals(True)
        for i in range(self.no_raiz.childCount()):
            self.no_raiz.child(i).setCheckState(0, Qt.CheckState.Checked if i < limite else Qt.CheckState.Unchecked)
        self._atualizar_label()
        self.arvore.blockSignals(False)

    def _confirmar(self):
        self.compostos_selecionados = [self.compostos[self.no_raiz.child(i).data(0, Qt.ItemDataRole.UserRole)] for i in range(self.no_raiz.childCount()) if self.no_raiz.child(i).checkState(0) == Qt.CheckState.Checked]
        self.destino = self.combo_destino.currentData()
        self.accept()
