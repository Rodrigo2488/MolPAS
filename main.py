import os
import sys
from PyQt6.QtGui import QIcon
from splash import MolpasSplash
from PyQt6.QtCore import (Qt, QUrl, QTimer, QEvent)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import (QApplication, QMainWindow, QDockWidget, QTabWidget, QLabel)

class MolPASMain(QMainWindow):
    def __init__(self):
        super().__init__()
        self.pilha_undo = []
        self.pilha_redo = []
        self.setWindowTitle("MolPAS - Molecular Prediction & Analysis Studio")
        self.resize(1200, 800)
        caminho_atual = os.path.dirname(os.path.abspath(__file__))
        self.caminho_icone = os.path.join(caminho_atual, "logo.png")
        self.setWindowIcon(QIcon(self.caminho_icone))
        self._main_menu()
        self._main_layout()
        QApplication.instance().installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress:
            mods = event.modifiers()
            key = event.key()
            if mods & Qt.KeyboardModifier.ControlModifier:
                if key == Qt.Key.Key_Z and not (mods & Qt.KeyboardModifier.ShiftModifier):
                    from menubar.edit_menu import historico
                    historico.executar_undo(self)
                    return True
                elif key == Qt.Key.Key_Y or (key == Qt.Key.Key_Z and (mods & Qt.KeyboardModifier.ShiftModifier)):
                    from menubar.edit_menu import historico
                    historico.executar_redo(self)
                    return True
                elif key == Qt.Key.Key_W:
                    idx = self.central_tabs.currentIndex()
                    if idx >= 0:
                        self._close_tab(idx)
                        return True
            elif key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
                from PyQt6.QtWidgets import (QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox)
                foco = QApplication.focusWidget()
                if isinstance(obj, (QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox)) or \
                   isinstance(foco, (QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox)):
                    return False
                from menubar.edit_menu import edit_estrutura
                edit_estrutura.acao_global_delete(self)
                return True
        return super().eventFilter(obj, event)

    def _main_menu(self):
        from menubar import (filemenu, editmenu, viewmenu, predmenu, dockmenu, toolmenu, helpmenu)
        menu_bar = self.menuBar()
        self.file_menu = filemenu.configurar_menu_file(self, menu_bar)
        self.edit_menu = editmenu.configurar_menu_edit(self, menu_bar)
        self.view_menu = viewmenu.configurar_menu_view(self, menu_bar)
        self.pred_menu = predmenu.configurar_menu_pred(self, menu_bar)
        self.dock_menu = dockmenu.configurar_menu_dock(self, menu_bar)
        self.tool_menu = toolmenu.configurar_menu_tool(self, menu_bar)
        self.help_menu = helpmenu.configurar_menu_help(self, menu_bar)
        
    def _main_layout(self):
        self.workspace = QDockWidget("Workspace", self)
        self.workspace.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.workspace)
        self.workspace.hide() 
        self.central_tabs = QTabWidget()
        self.central_tabs.setTabsClosable(True) 
        self.central_tabs.tabCloseRequested.connect(self._close_tab)
        self.central_tabs.currentChanged.connect(self._update_workspace)
        self.setCentralWidget(self.central_tabs)
        self._add_demo_tab()

    def _update_workspace(self, index):
        if index == -1:
            if self.workspace.isVisible():
                self.workspace.hide() 
            return
        aba_atual = self.central_tabs.widget(index)
        tem_arvore = hasattr(aba_atual, 'arvore_lateral') and aba_atual.arvore_lateral
        if tem_arvore:
            self.set_sidebar_widget(aba_atual.arvore_lateral)
            if not self.workspace.isVisible():
                self.workspace.show()
        else:
            if self.workspace.isVisible():
                self.workspace.hide()

    def _close_tab(self, index):
        if index < 0 or index >= self.central_tabs.count():
            return
        widget = self.central_tabs.widget(index)
        titulo = self.central_tabs.tabText(index)
        icone = self.central_tabs.tabIcon(index)
        self.central_tabs.removeTab(index)
        if widget and titulo != "Welcome":
            from menubar.edit_menu import historico
            historico.registrar_fechamento_aba(self, widget, titulo, icone, index)
        if self.central_tabs.count() == 0:
            self._add_demo_tab()

    def restaurar_aba_fechada(self, widget, titulo, icone, index):
        era_welcome = (self.central_tabs.count() == 1 and self.central_tabs.tabText(0) == "Welcome")
        self.central_tabs.blockSignals(True)
        if era_welcome:
            self.central_tabs.removeTab(0)
        idx = min(index, self.central_tabs.count())
        if icone and not icone.isNull():
            self.central_tabs.insertTab(idx, widget, icone, titulo)
        else:
            self.central_tabs.insertTab(idx, widget, titulo)
        self.central_tabs.setCurrentIndex(idx)
        self.central_tabs.blockSignals(False)
        self._update_workspace(self.central_tabs.currentIndex())
        if hasattr(widget, 'recarregar_estrutura'):
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(50, widget.recarregar_estrutura)

    def fechar_aba_especifica(self, widget):
        idx = self.central_tabs.indexOf(widget)
        if idx >= 0:
            self.central_tabs.removeTab(idx)
            if self.central_tabs.count() == 0:
                self._add_demo_tab()
            self._update_workspace(self.central_tabs.currentIndex())
            
    def _add_demo_tab(self):
        from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
        from PyQt6.QtGui import QPixmap
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(6)

        caminho_logo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.png")
        if os.path.exists(caminho_logo):
            lbl_logo = QLabel()
            lbl_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pix = QPixmap(caminho_logo).scaled(110, 110, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            lbl_logo.setPixmap(pix)
            layout.addWidget(lbl_logo)

        lbl_titulo = QLabel("MolPAS")
        lbl_titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_titulo.setStyleSheet("font-family: 'Segoe UI Semibold', 'Segoe UI'; font-size: 26px; font-weight: 600; color: #12294d; letter-spacing: 1px;")
        layout.addWidget(lbl_titulo)

        lbl_sub = QLabel("Molecular Prediction & Analysis Studio")
        lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_sub.setStyleSheet("font-family: 'Segoe UI'; font-size: 13px; color: #5b6b86;")
        layout.addWidget(lbl_sub)

        lbl_dica = QLabel("No structure loaded. Open a file (Ctrl+O) or import from RCSB PDB to view.")
        lbl_dica.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_dica.setStyleSheet("font-family: 'Segoe UI'; font-size: 12px; color: #8898aa; margin-top: 10px;")
        layout.addWidget(lbl_dica)

        self.central_tabs.addTab(widget, "Welcome")
    
    def set_sidebar_widget(self, custom_widget):
        if self.workspace.widget() != custom_widget:
            self.workspace.setWidget(custom_widget)

    def protein_view(self, title, view_widget):
        era_welcome = (self.central_tabs.count() == 1 and self.central_tabs.tabText(0) == "Welcome")
        self.central_tabs.blockSignals(True)
        if era_welcome:
            self.central_tabs.removeTab(0)
        idx = self.central_tabs.addTab(view_widget, title)
        self.central_tabs.setCurrentIndex(idx)
        self.central_tabs.blockSignals(False)
        self._update_workspace(self.central_tabs.currentIndex())

def configurar_excepthook():
    def excepthook(tipo, valor, tb):
        import traceback
        erro_formatado = "".join(traceback.format_exception(tipo, valor, tb))
        print(erro_formatado, file=sys.stderr)
        try:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.critical(None, "MolPAS - Erro Crítico", f"Erro inesperado durante a execução:\n\n{valor}\n\nDetalhes:\n{erro_formatado}")
        except Exception:
            pass
        sys.__excepthook__(tipo, valor, tb)
    sys.excepthook = excepthook

def main():
    configurar_excepthook()
    # Aceleração por hardware para WebGL sem sobrecarga de rasterização em VRAM
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--ignore-gpu-blocklist"
    
    from menubar.help_menu.update import VERSAO_ATUAL
    app = QApplication(sys.argv)
    app.setApplicationName("MolPAS")
    app.setApplicationVersion(VERSAO_ATUAL)
    splash = MolpasSplash(versao=VERSAO_ATUAL)
    janela = [None]

    def construir_janela():
        splash.definir_alvo(85, "Building graphical user interface...")
        janela[0] = MolPASMain()
        splash.definir_alvo(95, "Pre-warming 3D rendering engine...")
        caminho_html = os.path.join(os.path.dirname(os.path.abspath(__file__)), "view.html")
        pre_view = QWebEngineView(janela[0])
        pre_view.setGeometry(-20, -20, 1, 1)
        pre_view.load(QUrl.fromLocalFile(caminho_html))
        pre_view.show()
        QApplication.processEvents()
        QTimer.singleShot(1000, pre_view.deleteLater)
        splash.definir_alvo(100, "System ready.")
        splash.finalizar()

    def mostrar_janela():
        janela[0].show()
        splash.fechar()

    splash.imports_concluidos.connect(lambda: QTimer.singleShot(0, construir_janela))
    splash.carregamento_concluido.connect(mostrar_janela)
    splash.show()
    splash.iniciar_carregamento()
    sys.exit(app.exec())

if __name__ == '__main__':
    main()