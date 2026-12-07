import os
from PyQt6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QListWidget, QListWidgetItem, QLabel, QSplitter, QPushButton, QStackedWidget, QFrame)
from PyQt6.QtCore import Qt, QUrl, QMargins
from PyQt6.QtGui import QDesktopServices, QPalette, QColor
from PyQt6.QtPdf import QPdfDocument
from PyQt6.QtPdfWidgets import QPdfView

# Retorna a pasta local de tutoriais
def obter_pasta_tutoriais():
    pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tutorials")
    os.makedirs(pasta, exist_ok=True)
    return pasta

class TutorialsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.pasta_tutoriais = obter_pasta_tutoriais()
        self._montar_ui()
        self._carregar_lista_tutoriais()

    def _montar_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        divisor = QSplitter(Qt.Orientation.Horizontal)
        divisor.setStyleSheet("QSplitter::handle { background-color: #e2e8f0; width: 1px; }")

        # Painel esquerdo: Sumario e controle
        painel_esquerdo = QWidget()
        painel_esquerdo.setStyleSheet("background-color: #f8fafc; border-right: 1px solid #e2e8f0;")
        layout_esq = QVBoxLayout(painel_esquerdo)
        layout_esq.setContentsMargins(12, 16, 12, 16)
        layout_esq.setSpacing(10)

        lbl_sumario = QLabel("Table of Contents")
        lbl_sumario.setStyleSheet("font-family: 'Segoe UI Semibold', 'Segoe UI'; font-size: 14px; font-weight: 700; color: #12294d;")
        layout_esq.addWidget(lbl_sumario)

        self.lista_topicos = QListWidget()
        self.lista_topicos.setStyleSheet(
            "QListWidget { background: transparent; border: none; font-family: 'Segoe UI'; font-size: 12px; color: #334155; }"
            "QListWidget::item { padding: 8px 10px; border-radius: 6px; margin-bottom: 2px; }"
            "QListWidget::item:hover { background-color: #edf2f7; color: #1e5aab; }"
            "QListWidget::item:selected { background-color: #1e5aab; color: #ffffff; font-weight: 600; }"
        )
        self.lista_topicos.currentRowChanged.connect(self._ao_selecionar_topico)
        layout_esq.addWidget(self.lista_topicos)

        # Botao para abrir a pasta local de tutoriais
        btn_abrir_pasta = QPushButton("Open Tutorials Folder")
        btn_abrir_pasta.setStyleSheet(
            "QPushButton { background-color: #ffffff; color: #334155; border: 1px solid #cbd5e1; border-radius: 6px; padding: 6px 10px; font-size: 11px; font-weight: 600; }"
            "QPushButton:hover { background-color: #f1f5f9; border-color: #94a3b8; }"
        )
        btn_abrir_pasta.clicked.connect(self._abrir_pasta_explorador)
        layout_esq.addWidget(btn_abrir_pasta)

        divisor.addWidget(painel_esquerdo)

        # Painel direito: Leitor de PDF nativo Qt (sem barras pretas ou botoes de leitor externo)
        self.pilha_direita = QStackedWidget()

        self.documento = QPdfDocument(self)
        self.pdf_view = QPdfView(self)
        self.pdf_view.setDocument(self.documento)
        self.pdf_view.setPageMode(QPdfView.PageMode.MultiPage)
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
        self.pdf_view.setDocumentMargins(QMargins(0, 0, 0, 0))
        self.pdf_view.setPageSpacing(0)
        self.pdf_view.setFrameShape(QFrame.Shape.NoFrame)
        
        # Paleta 100% branca para eliminar bordas escuras e fundir as paginas com o app
        pal = self.pdf_view.palette()
        pal.setColor(QPalette.ColorRole.Dark, QColor("#ffffff"))
        pal.setColor(QPalette.ColorRole.Window, QColor("#ffffff"))
        pal.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
        pal.setColor(QPalette.ColorRole.Mid, QColor("#ffffff"))
        self.pdf_view.setPalette(pal)
        self.pdf_view.viewport().setPalette(pal)
        self.pdf_view.setStyleSheet("QPdfView { background-color: #ffffff; border: none; }")
        self.pdf_view.viewport().setStyleSheet("background-color: #ffffff; border: none;")
        self.pilha_direita.addWidget(self.pdf_view)

        # Tela de estado vazio
        self.widget_vazio = QWidget()
        self.widget_vazio.setStyleSheet("background-color: #ffffff;")
        layout_vazio = QVBoxLayout(self.widget_vazio)
        layout_vazio.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_vazio.setSpacing(8)

        lbl_vazio_titulo = QLabel("No Tutorial PDFs Found")
        lbl_vazio_titulo.setStyleSheet("font-family: 'Segoe UI Semibold', 'Segoe UI'; font-size: 16px; font-weight: 700; color: #1e293b;")
        lbl_vazio_titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_vazio.addWidget(lbl_vazio_titulo)

        lbl_vazio_sub = QLabel("Place your tutorial <b>.pdf</b> files inside:<br><span style='color: #1e5aab;'>menubar/help_menu/tutorials/</span>")
        lbl_vazio_sub.setStyleSheet("font-family: 'Segoe UI'; font-size: 12px; color: #64748b; line-height: 1.4;")
        lbl_vazio_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_vazio.addWidget(lbl_vazio_sub)

        self.pilha_direita.addWidget(self.widget_vazio)
        divisor.addWidget(self.pilha_direita)

        divisor.setSizes([240, 760])
        layout.addWidget(divisor)

    def _abrir_pasta_explorador(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.pasta_tutoriais))

    def _carregar_lista_tutoriais(self):
        self.lista_topicos.blockSignals(True)
        self.lista_topicos.clear()
        
        arquivos = []
        if os.path.exists(self.pasta_tutoriais):
            arquivos = [f for f in os.listdir(self.pasta_tutoriais) if f.lower().endswith(".pdf")]
            arquivos.sort()

        if not arquivos:
            self.lista_topicos.blockSignals(False)
            self.pilha_direita.setCurrentWidget(self.widget_vazio)
            return

        for arq in arquivos:
            caminho_completo = os.path.join(self.pasta_tutoriais, arq)
            nome_base = os.path.splitext(arq)[0]
            partes = nome_base.split('.', 1)
            if len(partes) == 2 and partes[0].strip().isdigit():
                rotulo = f"{int(partes[0].strip())}. {partes[1].strip()}"
            else:
                rotulo = nome_base
            
            item = QListWidgetItem(rotulo)
            item.setData(Qt.ItemDataRole.UserRole, caminho_completo)
            self.lista_topicos.addItem(item)

        self.lista_topicos.blockSignals(False)
        self.pilha_direita.setCurrentWidget(self.pdf_view)
        self.lista_topicos.setCurrentRow(0)

    def _ao_selecionar_topico(self, linha):
        if linha < 0:
            return
        item = self.lista_topicos.item(linha)
        if item:
            caminho_pdf = item.data(Qt.ItemDataRole.UserRole)
            if caminho_pdf and os.path.exists(caminho_pdf):
                self.documento.load(caminho_pdf)
                self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
                self.pilha_direita.setCurrentWidget(self.pdf_view)

def abrir_tutoriais(window):
    if not hasattr(window, 'central_tabs'):
        return
    for i in range(window.central_tabs.count()):
        if window.central_tabs.tabText(i) == "Tutorials":
            window.central_tabs.setCurrentIndex(i)
            widget = window.central_tabs.widget(i)
            if hasattr(widget, '_carregar_lista_tutoriais'):
                widget._carregar_lista_tutoriais()
            return
    tab = TutorialsTab(window)
    era_welcome = (window.central_tabs.count() == 1 and window.central_tabs.tabText(0) == "Welcome")
    window.central_tabs.blockSignals(True)
    if era_welcome:
        window.central_tabs.removeTab(0)
    idx = window.central_tabs.addTab(tab, "Tutorials")
    window.central_tabs.setCurrentIndex(idx)
    window.central_tabs.blockSignals(False)
    if hasattr(window, '_update_workspace'):
        window._update_workspace(idx)
