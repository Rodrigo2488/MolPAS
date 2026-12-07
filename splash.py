import os
import sys
import importlib
from PyQt6.QtGui import (QPixmap, QColor)
from PyQt6.QtCore import (Qt, QPropertyAnimation, QEasingCurve, QThread, pyqtSignal, QTimer)
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar, 
                             QGraphicsDropShadowEffect, QFrame)

class ImportWorker(QThread):
    novo_alvo = pyqtSignal(int, str)
    concluido = pyqtSignal()

    ETAPAS = [
        (0, 30, "Loading numerical libraries...", ["numpy", "pandas", "scipy"]),
        (30, 50, "Loading core molecular modules...", ["rdkit", "rdkit.Chem", "meeko"]),
        (50, 70, "Loading interface modules...",
            ["menubar.filemenu", "menubar.editmenu", "menubar.viewmenu",
             "menubar.predmenu", "menubar.dockmenu", "menubar.toolmenu"]),
    ]

    def run(self):
        for ini, fim, texto, mods in self.ETAPAS:
            self.novo_alvo.emit(ini, texto)
            for i, nome in enumerate(mods, 1):
                try:
                    importlib.import_module(nome)
                except ImportError as e:
                    print(f"[splash] falha ao importar {nome}: {e}", file=sys.stderr)
                self.novo_alvo.emit(ini + (fim - ini) * i // len(mods), texto)
        self.concluido.emit()


class MolpasSplash(QWidget):
    imports_concluidos = pyqtSignal()      
    carregamento_concluido = pyqtSignal()  

    LARGURA = 500
    ALTURA = 350
    MARGEM = 24  

    def __init__(self, versao="v0.0.2"):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint |
                            Qt.WindowType.WindowStaysOnTopHint |
                            Qt.WindowType.SplashScreen)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(self.LARGURA, self.ALTURA)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(self.MARGEM, self.MARGEM, self.MARGEM, self.MARGEM)
        self.card = QFrame()
        self.card.setObjectName("card")
        self.card.setStyleSheet("""
            QFrame#card {
                background-color: #ffffff;
                border: 1px solid #dfe5ee;
                border-radius: 16px;
            }
            QLabel { background: transparent; }
        """)
        raiz.addWidget(self.card)
        sombra = QGraphicsDropShadowEffect(self)
        sombra.setBlurRadius(32)
        sombra.setColor(QColor(10, 40, 90, 70))
        sombra.setOffset(0, 6)
        self.card.setGraphicsEffect(sombra)
        layout = QVBoxLayout(self.card)
        layout.setContentsMargins(40, 28, 40, 26)
        layout.setSpacing(0)
        self.lbl_logo = QLabel()
        self.lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._carregar_logo(150)
        layout.addWidget(self.lbl_logo)
        layout.addSpacing(6)
        lbl_titulo = QLabel("MolPAS")
        lbl_titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_titulo.setStyleSheet(
            "font-family: 'Segoe UI Semibold', 'Segoe UI'; font-size: 28px;"
            "font-weight: 600; color: #12294d; letter-spacing: 2px;")
        layout.addWidget(lbl_titulo)
        lbl_sub = QLabel("Molecular Prediction & Analysis Studio")
        lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_sub.setStyleSheet(
            "font-family: 'Segoe UI'; font-size: 13px; color: #5b6b86; letter-spacing: 1px;")
        layout.addWidget(lbl_sub)
        layout.addStretch()
        linha = QHBoxLayout()
        linha.setContentsMargins(0, 0, 0, 8)
        self.lbl_status = QLabel("Initializing runtime environment...")
        self.lbl_status.setStyleSheet(
            "font-family: 'Segoe UI'; font-size: 12px; color: #5b6b86;")
        linha.addWidget(self.lbl_status, 1)
        self.lbl_pct = QLabel("0%")
        self.lbl_pct.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.lbl_pct.setStyleSheet(
            "font-family: 'Segoe UI Semibold', 'Segoe UI'; font-size: 12px;"
            "font-weight: 600; color: #0a6cf0;")
        linha.addWidget(self.lbl_pct)
        layout.addLayout(linha)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        self.progress.setStyleSheet("""
            QProgressBar {
                background-color: #e6ecf5;
                border: none;
                border-radius: 3px;
            }
            QProgressBar::chunk {
                border-radius: 3px;
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0a4fd6, stop:0.6 #1e90ff, stop:1 #3fd0ff);
            }
        """)
        layout.addWidget(self.progress)
        layout.addSpacing(12)
        lbl_versao = QLabel(versao)
        lbl_versao.setAlignment(Qt.AlignmentFlag.AlignRight)
        lbl_versao.setStyleSheet(
            "font-family: 'Segoe UI'; font-size: 10px; color: #9aa7bd;")
        layout.addWidget(lbl_versao)
        self._centralizar()
        self._anim = None
        self.valor_atual = 0
        self.valor_alvo = 0
        self._pronto = False
        self.timer_fluidez = QTimer(self)
        self.timer_fluidez.timeout.connect(self._animar_barra)
        self.worker = ImportWorker()
        self.worker.novo_alvo.connect(self.definir_alvo)
        self.worker.concluido.connect(self.imports_concluidos)

    def _carregar_logo(self, tamanho):
        base = os.path.dirname(os.path.abspath(__file__))
        candidatos = [os.path.join(base, "logo.png")]
        caminho = next((c for c in candidatos if os.path.exists(c)), None)
        if caminho:
            dpr = self.devicePixelRatioF() if hasattr(self, "devicePixelRatioF") else 1.0
            pix = QPixmap(caminho).scaled(
                int(tamanho * dpr), int(tamanho * dpr),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation)
            pix.setDevicePixelRatio(dpr)
            self.lbl_logo.setPixmap(pix)
        else:
            self.lbl_logo.setText("M")
            self.lbl_logo.setStyleSheet("font-size: 80px; font-weight: bold; color: #0a6cf0; font-family: 'Segoe UI';")

    def _centralizar(self):
        tela = QApplication.primaryScreen()
        if tela:
            geo = tela.availableGeometry()
            self.move(geo.center().x() - self.width() // 2, geo.center().y() - self.height() // 2)

    def show(self):
        self.setWindowOpacity(0.0)
        super().show()
        self._anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._anim.setDuration(350)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.start()
        QApplication.processEvents()

    def fechar(self, janela_principal=None):
        self._anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._anim.setDuration(300)
        self._anim.setStartValue(self.windowOpacity())
        self._anim.setEndValue(0.0)
        self._anim.finished.connect(self.close)
        self._anim.start()

    def iniciar_carregamento(self):
        self.timer_fluidez.start(20)
        self.worker.start()

    def definir_alvo(self, alvo, texto):
        self.valor_alvo = alvo
        self.lbl_status.setText(texto)
        QApplication.processEvents()

    def finalizar(self):
        self._pronto = True

    def _animar_barra(self):
        diff = self.valor_alvo - self.valor_atual
        if diff > 0:
            self.valor_atual += max(1, diff // 6) 
            self.progress.setValue(self.valor_atual)
            self.lbl_pct.setText(f"{self.valor_atual}%")
        elif self._pronto and self.valor_atual >= 100:
            self.timer_fluidez.stop()
            self.carregamento_concluido.emit()