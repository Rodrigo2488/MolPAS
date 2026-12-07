import os
import sys
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QPlainTextEdit, QTextBrowser, QPushButton)
from PyQt6.QtCore import Qt

# Localiza arquivo de licença em execução normal ou empacotada
def _ler_doc(nome):
    raizes = []
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            raizes.append(meipass)
        raizes.append(os.path.dirname(sys.executable))
    raizes.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

    for base in raizes:
        caminho = os.path.join(base, nome)
        if os.path.isfile(caminho):
            with open(caminho, "r", encoding="utf-8") as f:
                return f.read()
    return f"File '{nome}' not found."

class JanelaLicenca(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("MolPAS — License & Third-Party Notices")
        self.resize(680, 520)
        self.setStyleSheet("background-color: #ffffff;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 14)
        layout.setSpacing(10)

        abas = QTabWidget()
        abas.setStyleSheet(
            "QTabWidget::pane { border: 1px solid #e2e8f0; border-radius: 6px; }"
            "QTabBar::tab { font-family: 'Segoe UI'; font-size: 12px; padding: 6px 14px; color: #334155; }"
            "QTabBar::tab:selected { color: #1e5aab; font-weight: 600; }"
        )

        # Aba da licença principal GPL v3.0
        txt_gpl = QPlainTextEdit()
        txt_gpl.setReadOnly(True)
        txt_gpl.setPlainText(_ler_doc("LICENSE"))
        txt_gpl.setStyleSheet("QPlainTextEdit { font-family: 'Consolas', 'Courier New', monospace; font-size: 11px; color: #1e293b; border: none; padding: 8px; }")
        abas.addTab(txt_gpl, "GNU GPL v3.0")

        # Aba de avisos de terceiros
        txt_terceiros = QTextBrowser()
        txt_terceiros.setOpenExternalLinks(True)
        txt_terceiros.setMarkdown(_ler_doc("THIRD_PARTY_LICENSES.md"))
        txt_terceiros.setStyleSheet("QTextBrowser { font-family: 'Segoe UI'; font-size: 12px; color: #1e293b; border: none; padding: 8px; }")
        abas.addTab(txt_terceiros, "Third-Party Notices")

        layout.addWidget(abas)

        btn_box = QHBoxLayout()
        btn_fechar = QPushButton("Close")
        btn_fechar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_fechar.setStyleSheet(
            "QPushButton { background-color: #1e5aab; color: white; font-family: 'Segoe UI'; font-size: 12px; font-weight: 600; border: none; border-radius: 6px; padding: 7px 28px; }"
            "QPushButton:hover { background-color: #154589; }"
        )
        btn_fechar.clicked.connect(self.accept)
        btn_box.addStretch()
        btn_box.addWidget(btn_fechar)
        layout.addLayout(btn_box)

def abrir_licenca(parent=None):
    JanelaLicenca(parent).exec()
