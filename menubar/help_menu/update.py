import json
import urllib.request
import urllib.error
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QTextBrowser, QPushButton, QHBoxLayout, QMessageBox)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QUrl
from PyQt6.QtGui import QDesktopServices

VERSAO_ATUAL = "v0.0.2"

class WorkerChecarAtualizacao(QThread):
    sinal_concluido = pyqtSignal(dict)
    sinal_erro = pyqtSignal(str)

    def run(self):
        url = "https://api.github.com/repos/Rodrigo2488/MolPAS/releases/latest"
        try:
            req = urllib.request.Request(
                url,
                headers={'User-Agent': 'MolPAS-Desktop/1.0', 'Accept': 'application/vnd.github.v3+json'}
            )
            with urllib.request.urlopen(req, timeout=10) as resposta:
                dados = json.loads(resposta.read().decode('utf-8'))
                self.sinal_concluido.emit(dados)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                self.sinal_concluido.emit({"tag_name": VERSAO_ATUAL, "body": "No newer releases available on GitHub.", "html_url": "https://github.com/Rodrigo2488/MolPAS/releases"})
            else:
                self.sinal_erro.emit(f"Server returned status {e.code}.")
        except Exception as e:
            self.sinal_erro.emit(f"Could not connect to update service: {str(e)}")

class JanelaAtualizacao(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Check for Updates")
        self.setFixedSize(420, 360)
        self.setStyleSheet("background-color: #ffffff;")
        self.dados_release = None
        self._montar_ui()
        self._iniciar_checagem()

    def _montar_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(10)

        lbl_titulo = QLabel("Software Updates")
        lbl_titulo.setStyleSheet("font-family: 'Segoe UI Semibold', 'Segoe UI'; font-size: 16px; font-weight: 700; color: #12294d;")
        layout.addWidget(lbl_titulo)

        self.lbl_status = QLabel("Checking for newer versions on GitHub...")
        self.lbl_status.setWordWrap(True)
        self.lbl_status.setStyleSheet("font-family: 'Segoe UI'; font-size: 12px; color: #475569;")
        layout.addWidget(self.lbl_status)

        self.notas = QTextBrowser()
        self.notas.setStyleSheet("QTextBrowser { border: 1px solid #e2e8f0; border-radius: 6px; background-color: #f8fafc; font-family: 'Segoe UI'; font-size: 11px; padding: 8px; }")
        self.notas.setOpenExternalLinks(True)
        self.notas.hide()
        layout.addWidget(self.notas)

        layout.addStretch()

        btn_box = QHBoxLayout()
        btn_box.setSpacing(10)

        self.btn_fechar = QPushButton("Close")
        self.btn_fechar.setStyleSheet("QPushButton { background-color: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; border-radius: 6px; padding: 7px 20px; font-size: 12px; font-weight: 600; } QPushButton:hover { background-color: #e2e8f0; }")
        self.btn_fechar.clicked.connect(self.accept)
        btn_box.addWidget(self.btn_fechar)

        self.btn_download = QPushButton("Download Update")
        self.btn_download.setStyleSheet("QPushButton { background-color: #1e5aab; color: white; border: none; border-radius: 6px; padding: 7px 22px; font-size: 12px; font-weight: 600; } QPushButton:hover { background-color: #154589; }")
        self.btn_download.hide()
        self.btn_download.clicked.connect(self._abrir_download)
        btn_box.addWidget(self.btn_download)

        layout.addLayout(btn_box)

    def _iniciar_checagem(self):
        self.worker = WorkerChecarAtualizacao()
        self.worker.sinal_concluido.connect(self._ao_concluir)
        self.worker.sinal_erro.connect(self._ao_falhar)
        self.worker.start()

    def _ao_concluir(self, dados):
        self.dados_release = dados
        nova_tag = dados.get("tag_name", VERSAO_ATUAL).strip()
        tem_nova = nova_tag.lower().replace("v", "") > VERSAO_ATUAL.lower().replace("v", "")

        if tem_nova:
            self.lbl_status.setText(f"A new version <b>{nova_tag}</b> is available! (Current: {VERSAO_ATUAL})")
            self.lbl_status.setStyleSheet("font-size: 12px; color: #1e5aab;")
            body = dados.get("body", "No release notes provided.").strip()
            self.notas.setPlainText(body)
            self.notas.show()
            self.btn_download.show()
        else:
            self.lbl_status.setText(f"You are running the latest version of MolPAS (<b>{VERSAO_ATUAL}</b>).")
            self.lbl_status.setStyleSheet("font-size: 12px; color: #166534;")

    def _ao_falhar(self, erro_msg):
        self.lbl_status.setText(f"Could not verify updates at this time.\n\n{erro_msg}")
        self.lbl_status.setStyleSheet("font-size: 12px; color: #991b1b;")

    def _abrir_download(self):
        if self.dados_release and "html_url" in self.dados_release:
            QDesktopServices.openUrl(QUrl(self.dados_release["html_url"]))
            self.accept()

def verificar_atualizacoes(window):
    janela = JanelaAtualizacao(window)
    janela.exec()
