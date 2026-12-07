import os
import sys
import json
from PyQt6.QtGui import QColor
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtCore import QUrl, Qt, QTimer
from viewer.workspace import WorkspaceTree
from menubar.edit_menu import visualizacao

from viewer.view_enrich import _enriquecer_hidroxilas

class PaginaDebug(QWebEnginePage):
    def javaScriptConsoleMessage(self, nivel, mensagem, linha, fonte_id):
        try:
            if nivel == QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel:
                print(f"[WebEngine Error] L{linha}: {mensagem}")
        except Exception:
            pass

class Molecule3DViewer(QWebEngineView):
    def __init__(self, registros, status_carregando=None):
        super().__init__()
        self.registros = registros
        self.status_carregando = status_carregando
        self.mensagem_vazio_pendente = None
        self.arvore_lateral = WorkspaceTree(self.registros, view_widget=self)
        self.arvore_lateral.view_widget = self
        self._selecao_anterior = []
        self._timer_selecao = QTimer(self)
        self._timer_selecao.setSingleShot(True)
        self._timer_selecao.setInterval(50)
        self._timer_selecao.timeout.connect(self._registrar_mudanca_selecao_arvore)
        self.arvore_lateral.itemSelectionChanged.connect(self._ao_mudar_selecao)
        self.arvore_lateral.itemChanged.connect(self._on_workspace_item_changed)
        from menubar.edit_menu import edit_estrutura
        edit_estrutura.configurar_menu_contexto(self.arvore_lateral, self)
        
        self.pagina_debug = PaginaDebug(self)
        self.setPage(self.pagina_debug)
        self.page().setBackgroundColor(QColor(255, 255, 255))
        self.setStyleSheet("background-color: #ffffff;")
        self.html_carregado = False
        caminho_atual = os.path.dirname(os.path.abspath(__file__))
        caminho_raiz = os.path.dirname(caminho_atual)
        caminho_html = os.path.join(caminho_raiz, "view.html")
        self.loadFinished.connect(self._on_load_finished)
        self.load(QUrl.fromLocalFile(caminho_html))

    def showEvent(self, event):
        super().showEvent(event)
        self._agendar_redesenho(100)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.isVisible() and self.width() > 50 and self.height() > 50:
            self._agendar_redesenho(80)

    def _agendar_redesenho(self, atraso_ms=80):
        if not hasattr(self, '_timer_redesenho'):
            self._timer_redesenho = QTimer(self)
            self._timer_redesenho.setSingleShot(True)
            self._timer_redesenho.timeout.connect(self._executar_redesenho)
        self._timer_redesenho.start(atraso_ms)

    def _executar_redesenho(self):
        if not self.isVisible() or self.width() < 50 or self.height() < 50:
            return
        if getattr(self, 'html_carregado', False):
            self.page().runJavaScript(
                "(() => { try { if (typeof redimensionarSeguro === 'function') { redimensionarSeguro(); } "
                "else if (window.viewer) { window.viewer.resize(); window.viewer.render(); } } catch(e) {} return true; })()",
                lambda res: None
            )

    def _ao_mudar_selecao(self):
        visualizacao.atualizar_visual(self)
        if not getattr(self, '_bloquear_registro_selecao', False):
            self._timer_selecao.start()

    def _registrar_mudanca_selecao_arvore(self):
        if getattr(self, '_bloquear_registro_selecao', False):
            return
        itens_atuais = list(self.arvore_lateral.selectedItems())
        itens_antigos = getattr(self, '_selecao_anterior', [])
        if itens_atuais != itens_antigos:
            from menubar.edit_menu import historico
            historico.registrar_undo(self, 'selection', {
                'itens_antigos': itens_antigos,
                'itens_novos': itens_atuais,
                'aa_antigo': getattr(self, 'aminoacido_selecionado', None),
                'aa_novo': getattr(self, 'aminoacido_selecionado', None)
            })
            self._selecao_anterior = itens_atuais

    def _on_load_finished(self, ok):
        if ok:
            self.html_carregado = True
            if self.registros:
                self._renderizar_conteudo()
                QTimer.singleShot(60, lambda: visualizacao.atualizar_visual(self))
            elif self.status_carregando:
                self.mostrar_carregando(self.status_carregando)
            else:
                self.mostrar_mensagem_vazio(self.mensagem_vazio_pendente or "No structure loaded. Open a file or PDB to view.")
        else:
            print("[Error] Failed to load molecules")

    def _renderizar_conteudo(self):
        lista_dados = []
        for idx, r in enumerate(self.registros):
            conteudo_visual = r.conteudo
            if r.formato in ['pdb', 'pdbqt']:
                linhas_limpas = []
                for linha in conteudo_visual.splitlines():
                    if linha.startswith(("ATOM", "HETATM")):
                        nome_atomo = linha[12:16].strip()
                        if r.formato == 'pdb' and linha.startswith("ATOM") and nome_atomo.startswith('H'):
                            continue
                    linhas_limpas.append(linha)
                conteudo_visual = _enriquecer_hidroxilas("\n".join(linhas_limpas))
            fmt_visual = "pdb" if r.formato in ["pdb", "pdbqt"] else ("sdf" if r.formato == "mol" else r.formato)
            lista_dados.append({
                "conteudo": conteudo_visual, 
                "formato": fmt_visual,
                "molpas_id": getattr(r, 'id', idx)
            })
        texto_seguro = json.dumps(lista_dados)
        self.page().runJavaScript(f"carregarProteina({texto_seguro});", lambda res: None)

    def mostrar_carregando(self, mensagem="Loading structure..."):
        self.status_carregando = mensagem
        self.mensagem_vazio_pendente = None
        if getattr(self, 'html_carregado', False):
            msg_json = json.dumps(mensagem)
            self.page().runJavaScript(f"if (typeof atualizarStatus === 'function') {{ atualizarStatus({msg_json}); }}", lambda res: None)

    def mostrar_mensagem_vazio(self, mensagem="No structure loaded. Open a file or PDB to view."):
        self.status_carregando = None
        self.mensagem_vazio_pendente = mensagem
        if getattr(self, 'html_carregado', False):
            msg_json = json.dumps(mensagem)
            self.page().runJavaScript(f"if (typeof exibirMensagemVazio === 'function') {{ exibirMensagemVazio({msg_json}); }}", lambda res: None)

    def recarregar_estrutura(self):
        self.arvore_lateral.blockSignals(True)
        self.arvore_lateral.reconstruir_arvore()
        self.arvore_lateral.blockSignals(False)
        win = self.window()
        if hasattr(win, '_update_workspace') and hasattr(win, 'central_tabs'):
            win._update_workspace(win.central_tabs.currentIndex())
        if getattr(self, 'html_carregado', False):
            self._renderizar_conteudo()
            QTimer.singleShot(60, self._sincronizar_visibilidade_js)

    def inserir_moleculas(self, novas_moleculas=None):
        if novas_moleculas:
            self.mostrar_carregando("Rendering 3D model...")
            self.registros.extend(novas_moleculas)
        self.recarregar_estrutura()

    def _sincronizar_visibilidade_js(self):
        self.status_carregando = None
        visualizacao.atualizar_visual(self)
        self.page().runJavaScript(
            "(() => { const t = document.getElementById('tela-carregamento'); "
            "if (t) { t.style.opacity = '0'; setTimeout(() => { t.style.display = 'none'; }, 200); } return true; })()",
            lambda res: None
        )

    def aplicar_selecao(self, filtro_dict):
        texto_filtro = json.dumps(filtro_dict)
        self.page().runJavaScript(f"selecionarAtomos({texto_filtro});", lambda res: None)

    def _atualizar_superficies_cavidades(self):
        visualizacao.atualizar_visual(self)

    def _on_workspace_item_changed(self, item, col):
        visualizacao.alternar_visibilidade(item, self)

class Simple3DViewer(QWebEngineView):
    def __init__(self, mensagem_padrao_vazio=None):
        super().__init__()
        self.pagina_debug = PaginaDebug(self)
        self.setPage(self.pagina_debug)
        self.page().setBackgroundColor(QColor(255, 255, 255))
        self.setStyleSheet("background-color: #ffffff;")
        caminho_atual = os.path.dirname(os.path.abspath(__file__))
        caminho_raiz = os.path.dirname(caminho_atual)
        caminho_html = os.path.join(caminho_raiz, "view.html")
        self.moleculas_pendentes = []
        self.estilos_pendentes = None
        self.html_carregado = False
        self.mensagem_vazio_pendente = mensagem_padrao_vazio
        self.loadFinished.connect(self._on_load_finished)
        self.load(QUrl.fromLocalFile(caminho_html))

    def showEvent(self, event):
        super().showEvent(event)
        self._agendar_redesenho(100)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.isVisible() and self.width() > 50 and self.height() > 50:
            self._agendar_redesenho(80)

    def _agendar_redesenho(self, atraso_ms=80):
        if not hasattr(self, '_timer_redesenho'):
            self._timer_redesenho = QTimer(self)
            self._timer_redesenho.setSingleShot(True)
            self._timer_redesenho.timeout.connect(self._executar_redesenho)
        self._timer_redesenho.start(atraso_ms)

    def _executar_redesenho(self):
        if not self.isVisible() or self.width() < 50 or self.height() < 50:
            return
        if getattr(self, 'html_carregado', False):
            self.page().runJavaScript(
                "(() => { try { if (typeof redimensionarSeguro === 'function') { redimensionarSeguro(); } "
                "else if (window.viewer) { window.viewer.resize(); window.viewer.render(); } } catch(e) {} return true; })()",
                lambda res: None
            )

    def _on_load_finished(self, ok):
        if ok:
            self.html_carregado = True
            if self.moleculas_pendentes:
                self.carregar_moleculas(self.moleculas_pendentes, self.estilos_pendentes)
            elif self.mensagem_vazio_pendente is not None:
                self.mostrar_mensagem_vazio(self.mensagem_vazio_pendente)
        else:
            print("[Simple3DViewer] Failed to load view.html")

    def mostrar_mensagem_vazio(self, mensagem="No structure loaded. Import a complex to view."):
        self.mensagem_vazio_pendente = mensagem
        if not self.html_carregado:
            return
        msg_json = json.dumps(mensagem)
        self.page().runJavaScript(f"exibirMensagemVazio({msg_json});", lambda res: None)

    def carregar_moleculas(self, registros, estilos_customizados=None):
        self.mensagem_vazio_pendente = None
        self.estilos_pendentes = estilos_customizados
        if not self.html_carregado:
            self.moleculas_pendentes = registros
            return
        lista_dados = []
        for r in registros:
            conteudo_visual = r.conteudo
            if r.formato in ['pdb', 'pdbqt']:
                linhas_limpas = []
                for linha in conteudo_visual.splitlines():
                    if linha.startswith(("ATOM", "HETATM")):
                        nome_atomo = linha[12:16].strip()
                        if r.formato == 'pdb' and linha.startswith("ATOM") and nome_atomo.startswith('H'):
                            continue
                    linhas_limpas.append(linha)
                conteudo_visual = _enriquecer_hidroxilas("\n".join(linhas_limpas))
            fmt_visual = "pdb" if r.formato in ["pdb", "pdbqt"] else ("sdf" if r.formato == "mol" else r.formato)
            lista_dados.append({
                "conteudo": conteudo_visual,
                "formato": fmt_visual,
                "molpas_id": getattr(r, 'id', -1)
            })
        texto_seguro = json.dumps(lista_dados)
        if estilos_customizados:
            estilos_seguro = json.dumps(estilos_customizados)
            comando_js = f"carregarProteina({texto_seguro}, {estilos_seguro});"
        else:
            comando_js = f"carregarProteina({texto_seguro});"
        self.page().runJavaScript(comando_js, lambda res: None)
