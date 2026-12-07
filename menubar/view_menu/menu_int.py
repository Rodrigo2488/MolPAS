import base64
from PyQt6.QtWidgets import QMenu
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtCore import Qt, QBuffer, QIODevice, QPoint
from PyQt6.QtGui import QColor, QKeySequence, QAction

from menubar.file_menu.save_image import JanelaExportarImagem

class InteractionsWebView(QWebEngineView):
    """Visualizador Web unificado para as telas de interações com menu de contexto via evento nativo e bridge."""

    def __init__(self, window, tipo_tela="3D", parent=None):
        super().__init__(parent)
        self.window_ref = window
        self.tipo_tela = tipo_tela
        self.eh_aba_interacoes = True
        self.tipo_aba = tipo_tela

        # Fundo branco nativo para evitar qualquer flicker
        self.page().setBackgroundColor(QColor(255, 255, 255))
        self.setStyleSheet("background-color: #ffffff;")
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.DefaultContextMenu)

        # Canal instantâneo de abertura de menu acionado pelo JavaScript
        self.titleChanged.connect(self._ao_mudar_titulo)

    def _ao_mudar_titulo(self, titulo):
        """Abre o menu de contexto instantaneamente ao receber notificação da página web."""
        if titulo and titulo.startswith("MOLPAS_CTX:"):
            try:
                partes = titulo.split(":")
                x = int(float(partes[1]))
                y = int(float(partes[2]))
                pos_global = self.mapToGlobal(QPoint(x, y))
                self.mostrar_menu_contexto(pos_global)
            except Exception:
                pass

    def mousePressEvent(self, event):
        """Intercepta o clique com botão direito no nível de widget Qt."""
        if event.button() == Qt.MouseButton.RightButton:
            self.mostrar_menu_contexto(event.globalPosition().toPoint())
            event.accept()
            return
        super().mousePressEvent(event)

    def contextMenuEvent(self, event):
        """Fallback para chamadas de menu de contexto nativo do Chromium."""
        self.mostrar_menu_contexto(event.globalPos())
        event.accept()

    def keyPressEvent(self, event):
        """Atalhos de teclado para Undo e Redo de posição da câmera/escala."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_Z:
                self.desfazer_posicao()
                event.accept()
                return
            elif event.key() == Qt.Key.Key_Y:
                self.refazer_posicao()
                event.accept()
                return
        super().keyPressEvent(event)

    def mostrar_menu_contexto(self, pos_global):
        """Exibe o menu de contexto padronizado para as 3 telas de interações."""
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #ffffff;
                color: #24292f;
                border: 1px solid #d0d7de;
                border-radius: 8px;
                padding: 4px;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
                font-size: 13px;
            }
            QMenu::item {
                padding: 6px 24px 6px 12px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #f3f4f6;
                color: #0969da;
            }
            QMenu::separator {
                height: 1px;
                background: #e1e4e8;
                margin: 4px 8px;
            }
        """)

        # 1. Undo
        acao_undo = QAction("Undo", self)
        acao_undo.setShortcut(QKeySequence("Ctrl+Z"))
        acao_undo.triggered.connect(self.desfazer_posicao)
        menu.addAction(acao_undo)

        # 2. Redo
        acao_redo = QAction("Redo", self)
        acao_redo.setShortcut(QKeySequence("Ctrl+Y"))
        acao_redo.triggered.connect(self.refazer_posicao)
        menu.addAction(acao_redo)

        menu.addSeparator()

        # 3. Reset View
        acao_reset = QAction("Reset View", self)
        acao_reset.triggered.connect(self.executar_reset_view)
        menu.addAction(acao_reset)

        menu.addSeparator()

        # 4. Save Image...
        acao_save = QAction("Save Image...", self)
        acao_save.triggered.connect(self.abrir_exportar_imagem)
        menu.addAction(acao_save)

        menu.exec(pos_global)

    def desfazer_posicao(self):
        """Desfaz a última alteração de rotação, nós, câmera ou escala."""
        self.page().runJavaScript("if (typeof window.desfazerPosicao === 'function') window.desfazerPosicao();")

    def refazer_posicao(self):
        """Refaz a alteração de rotação, nós, câmera ou escala."""
        self.page().runJavaScript("if (typeof window.refazerPosicao === 'function') window.refazerPosicao();")

    def executar_reset_view(self):
        """Restaura a visualização ao estado original e foco do ligante."""
        if self.tipo_tela == "3D":
            self.page().runJavaScript("""
                if (typeof window.resetarView === 'function') {
                    window.resetarView();
                } else if (typeof window.viewInicial !== 'undefined') {
                    window.viewer.setView(window.viewInicial);
                    window.viewer.render();
                }
            """)
        elif self.tipo_tela == "2DMap":
            self.page().runJavaScript("""
                if (typeof window.salvarEstadoPosicao === 'function') window.salvarEstadoPosicao();
                if (typeof resetZoom === 'function') { resetZoom(); }
            """)
        elif self.tipo_tela == "Diagram":
            self.page().runJavaScript("""
                if (typeof window.salvarEstadoPosicao === 'function') window.salvarEstadoPosicao();
                if (typeof window.network !== 'undefined') { window.network.fit(); }
                if (typeof window.salvarEstadoPosicao === 'function') setTimeout(window.salvarEstadoPosicao, 200);
            """)

    def abrir_exportar_imagem(self):
        """Abre a janela de salvar imagem conectada ao save_image.py."""
        dialogo = JanelaExportarImagem(self.window_ref, self, parent=self.window_ref)
        dialogo.exec()

    def capturar_imagem_com_legenda(self):
        """Captura o widget inteiro (incluindo o quadro descritivo de interações)."""
        pixmap = self.grab()
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        pixmap.save(buffer, "PNG")
        b64 = base64.b64encode(buffer.data().data()).decode('ascii')
        return f"data:image/png;base64,{b64}"
