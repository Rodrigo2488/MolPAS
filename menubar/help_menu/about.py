import os
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QPushButton, QFrame, QHBoxLayout)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap, QIcon
from menubar.help_menu.update import VERSAO_ATUAL
from menubar.help_menu.license_ui import abrir_licenca

def _obter_versao_pacote(pkg):
    try:
        import importlib.metadata
        return importlib.metadata.version(pkg)
    except Exception:
        try:
            mod = __import__(pkg)
            return getattr(mod, '__version__', None)
        except Exception:
            return None

def _obter_versao_vina(raiz_projeto):
    pasta_vina = os.path.join(raiz_projeto, "bin", "vina")
    if os.path.exists(pasta_vina):
        for arq in os.listdir(pasta_vina):
            if "vina" in arq.lower() and arq.lower().endswith(".exe"):
                for p in arq.split("_"):
                    if p.replace(".", "").isdigit():
                        return p
    return "1.2.7"

def _obter_versao_p2rank(raiz_projeto):
    readme = os.path.join(raiz_projeto, "bin", "p2rank", "README.md")
    if os.path.exists(readme):
        try:
            with open(readme, "r", encoding="utf-8") as f:
                for line in f:
                    if "release-" in line:
                        return line.split("release-")[1].split("-")[0].replace(".svg", "").strip()
        except Exception:
            pass
    return "2.5.1"

def obter_texto_engines(raiz_projeto):
    motores = [
        ("AutoDock Vina", _obter_versao_vina(raiz_projeto)),
        ("Meeko", _obter_versao_pacote("meeko")),
        ("P2Rank", _obter_versao_p2rank(raiz_projeto)),
        ("RDKit", _obter_versao_pacote("rdkit")),
        ("OpenMM", _obter_versao_pacote("openmm")),
        ("PDBFixer", _obter_versao_pacote("pdbfixer")),
        ("ProLIF", _obter_versao_pacote("prolif")),
        ("MDAnalysis", _obter_versao_pacote("MDAnalysis")),
        ("ProDy", _obter_versao_pacote("prody")),
        ("Biopython", _obter_versao_pacote("Bio")),
        ("3Dmol.js", "2.5.3")
    ]
    itens = [f"{nome} {ver}" if ver else nome for nome, ver in motores]
    return ", ".join(itens)

class JanelaSobre(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About MolPAS")
        self.setFixedSize(420, 520)
        self.setStyleSheet("background-color: #ffffff;")

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(10)

        raiz_projeto = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        caminho_logo = os.path.join(raiz_projeto, "logo.png")
        if os.path.exists(caminho_logo):
            lbl_logo = QLabel()
            lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pix = QPixmap(caminho_logo).scaled(85, 85, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            lbl_logo.setPixmap(pix)
            layout.addWidget(lbl_logo)

        lbl_titulo = QLabel("MolPAS")
        lbl_titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_titulo.setStyleSheet("font-family: 'Segoe UI Semibold', 'Segoe UI'; font-size: 24px; font-weight: 700; color: #12294d; margin-top: 4px;")
        layout.addWidget(lbl_titulo)

        lbl_sub = QLabel("Molecular Prediction & Analysis Studio")
        lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_sub.setStyleSheet("font-family: 'Segoe UI'; font-size: 12px; color: #5b6b86;")
        layout.addWidget(lbl_sub)

        lbl_versao = QLabel(f"{VERSAO_ATUAL} (Web Release)")
        lbl_versao.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_versao.setStyleSheet("font-family: 'Segoe UI'; font-size: 11px; font-weight: 600; color: #1e5aab; background-color: #edf4fe; border-radius: 10px; padding: 3px 12px; margin: 4px 0px;")
        layout.addWidget(lbl_versao)

        card = QFrame()
        card.setStyleSheet("background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 8px;")
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(5)
        card_layout.setContentsMargins(10, 8, 10, 8)

        lbl_autor = QLabel("<b>Developer:</b> Rodrigo Santos")
        lbl_autor.setStyleSheet("font-family: 'Segoe UI'; font-size: 12px; color: #334155; border: none;")
        card_layout.addWidget(lbl_autor)

        lbl_ano = QLabel("<b>Year:</b> 2026")
        lbl_ano.setStyleSheet("font-family: 'Segoe UI'; font-size: 12px; color: #334155; border: none;")
        card_layout.addWidget(lbl_ano)

        lbl_licenca = QLabel("<b>License:</b> GNU GPL v3.0+ (bundled binaries: GPL v3.0)")
        lbl_licenca.setWordWrap(True)
        lbl_licenca.setStyleSheet("font-family: 'Segoe UI'; font-size: 12px; color: #334155; border: none;")
        card_layout.addWidget(lbl_licenca)

        texto_engines = obter_texto_engines(raiz_projeto)
        lbl_stack = QLabel(f"<b>Integrated Engines:</b> {texto_engines}")
        lbl_stack.setWordWrap(True)
        lbl_stack.setStyleSheet("font-family: 'Segoe UI'; font-size: 11px; color: #64748b; border: none;")
        card_layout.addWidget(lbl_stack)

        layout.addWidget(card)

        btn_box = QHBoxLayout()
        btn_box.setSpacing(10)

        btn_licenca = QPushButton("License")
        btn_licenca.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_licenca.setStyleSheet(
            "QPushButton { background-color: #f1f5f9; color: #334155; font-family: 'Segoe UI'; font-size: 12px; font-weight: 600; border: 1px solid #cbd5e1; border-radius: 6px; padding: 7px 22px; }"
            "QPushButton:hover { background-color: #e2e8f0; }"
        )
        btn_licenca.clicked.connect(lambda: abrir_licenca(self))

        btn_fechar = QPushButton("Close")
        btn_fechar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_fechar.setStyleSheet(
            "QPushButton { background-color: #1e5aab; color: white; font-family: 'Segoe UI'; font-size: 12px; font-weight: 600; border: none; border-radius: 6px; padding: 7px 32px; }"
            "QPushButton:hover { background-color: #154589; }"
            "QPushButton:pressed { background-color: #0f3468; }"
        )
        btn_fechar.clicked.connect(self.accept)
        btn_box.addStretch()
        btn_box.addWidget(btn_licenca)
        btn_box.addWidget(btn_fechar)
        btn_box.addStretch()
        layout.addLayout(btn_box)

def exibir_sobre(window):
    janela = JanelaSobre(window)
    janela.exec()
