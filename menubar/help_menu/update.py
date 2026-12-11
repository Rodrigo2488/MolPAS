from PyQt6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QLabel, QTextBrowser,
    QPushButton, QHBoxLayout, QProgressBar, QMessageBox
)
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices
from menubar.help_menu.update_worker import (
    WorkerChecarAtualizacao, WorkerBaixarAtualizacao,
    parse_versao, achar_asset_exe, executar_instalador
)

VERSAO_ATUAL = "v0.0.3"

class JanelaAtualizacao(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Check for Updates")
        self.setFixedSize(460, 410)
        self.setStyleSheet("background-color: #ffffff;")
        self.dados_release = None
        self.asset_exe = None
        self.etapa_atual = ""
        self.worker_download = None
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

        # Barra de progresso para download do instalador e dependencias
        self.barra_progresso = QProgressBar()
        self.barra_progresso.setFixedHeight(14)
        self.barra_progresso.setTextVisible(False)
        self.barra_progresso.setStyleSheet(
            "QProgressBar { border: 1px solid #cbd5e1; border-radius: 6px; background-color: #f1f5f9; }"
            "QProgressBar::chunk { background-color: #1e5aab; border-radius: 5px; }"
        )
        self.barra_progresso.hide()
        layout.addWidget(self.barra_progresso)

        layout.addStretch()

        btn_box = QHBoxLayout()
        btn_box.setSpacing(10)

        self.btn_fechar = QPushButton("Close")
        self.btn_fechar.setStyleSheet("QPushButton { background-color: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; border-radius: 6px; padding: 7px 20px; font-size: 12px; font-weight: 600; } QPushButton:hover { background-color: #e2e8f0; }")
        self.btn_fechar.clicked.connect(self._ao_clicar_fechar)
        btn_box.addWidget(self.btn_fechar)

        self.btn_atualizar = QPushButton("Update Now")
        self.btn_atualizar.setStyleSheet("QPushButton { background-color: #1e5aab; color: white; border: none; border-radius: 6px; padding: 7px 22px; font-size: 12px; font-weight: 600; } QPushButton:hover { background-color: #154589; } QPushButton:disabled { background-color: #94a3b8; }")
        self.btn_atualizar.hide()
        self.btn_atualizar.clicked.connect(self._iniciar_atualizacao)
        btn_box.addWidget(self.btn_atualizar)

        layout.addLayout(btn_box)

    def _iniciar_checagem(self):
        self.worker = WorkerChecarAtualizacao(VERSAO_ATUAL)
        self.worker.sinal_concluido.connect(self._ao_concluir)
        self.worker.sinal_erro.connect(self._ao_falhar)
        self.worker.start()

    def _ao_concluir(self, dados):
        self.dados_release = dados
        nova_tag = str(dados.get("tag_name", VERSAO_ATUAL)).strip()
        tem_nova = parse_versao(nova_tag) > parse_versao(VERSAO_ATUAL)

        if tem_nova:
            self.asset_exe = achar_asset_exe(dados)
            self.lbl_status.setText(f"A new version <b>{nova_tag}</b> is available! (Installed: {VERSAO_ATUAL})")
            self.lbl_status.setStyleSheet("font-size: 12px; color: #1e5aab;")
            body = (dados.get("body") or "No release notes provided.").strip()
            self.notas.setMarkdown(body)
            self.notas.show()
            self.btn_atualizar.setText("Update Now" if self.asset_exe else "Open Release Page")
            self.btn_atualizar.show()
        else:
            self.lbl_status.setText(f"You are running the latest version of MolPAS (<b>{VERSAO_ATUAL}</b>).")
            self.lbl_status.setStyleSheet("font-size: 12px; color: #166534;")

    def _ao_falhar(self, erro_msg):
        self.lbl_status.setText(f"Could not verify updates at this time.\n\n{erro_msg}")
        self.lbl_status.setStyleSheet("font-size: 12px; color: #991b1b;")

    def _iniciar_atualizacao(self):
        if not self.asset_exe:
            if self.dados_release and self.dados_release.get("html_url"):
                QDesktopServices.openUrl(QUrl(self.dados_release["html_url"]))
                self.accept()
            return

        nova_tag = str(self.dados_release.get("tag_name", "")).strip()
        self.btn_atualizar.setEnabled(False)
        self.btn_fechar.setText("Cancel")
        self.barra_progresso.setRange(0, 100)
        self.barra_progresso.setValue(0)
        self.barra_progresso.show()
        self.etapa_atual = "Preparing update"
        self.lbl_status.setText("Starting download...")
        self.lbl_status.setStyleSheet("font-size: 12px; color: #1e5aab;")

        self.worker_download = WorkerBaixarAtualizacao(
            self.asset_exe["browser_download_url"],
            self.asset_exe["name"],
            nova_tag,
            self.asset_exe.get("size", 0),
        )
        self.worker_download.sinal_etapa.connect(self._ao_etapa)
        self.worker_download.sinal_progresso.connect(self._ao_progresso)
        self.worker_download.sinal_concluido.connect(self._ao_baixar)
        self.worker_download.sinal_cancelado.connect(self._ao_cancelar)
        self.worker_download.sinal_erro.connect(self._ao_erro_download)
        self.worker_download.start()

    def _ao_etapa(self, texto):
        self.etapa_atual = texto
        self.lbl_status.setText(f"{texto}...")

    def _ao_progresso(self, baixado, total):
        mb_atual = baixado / 1048576.0
        if total > 0:
            pct = min(100, int((baixado * 100) / total))
            self.barra_progresso.setRange(0, 100)
            self.barra_progresso.setValue(pct)
            self.lbl_status.setText(f"{self.etapa_atual}: {mb_atual:.1f} MB / {total / 1048576.0:.1f} MB ({pct}%)")
        else:
            self.barra_progresso.setRange(0, 0)
            self.lbl_status.setText(f"{self.etapa_atual}: {mb_atual:.1f} MB...")

    def _ao_baixar(self, caminho_exe, caminho_payload):
        self.barra_progresso.setRange(0, 100)
        self.barra_progresso.setValue(100)
        self.lbl_status.setText("Download complete. Extracting and installing update...")
        if executar_instalador(caminho_exe, caminho_payload or None):
            self.accept()
            app = QApplication.instance()
            if app:
                app.quit()
        else:
            self._ao_erro_download("Installer could not be launched (elevation cancelled or blocked).")

    def _ao_cancelar(self):
        self.barra_progresso.hide()
        self.btn_atualizar.setEnabled(True)
        self.btn_fechar.setEnabled(True)
        self.btn_fechar.setText("Close")
        self.lbl_status.setText("Update download cancelled.")
        self.lbl_status.setStyleSheet("font-size: 12px; color: #475569;")

    def _ao_erro_download(self, msg):
        self.barra_progresso.hide()
        self.btn_atualizar.setEnabled(True)
        self.btn_fechar.setEnabled(True)
        self.btn_fechar.setText("Close")
        self.lbl_status.setText(msg)
        self.lbl_status.setStyleSheet("font-size: 12px; color: #991b1b;")
        if self.dados_release and self.dados_release.get("html_url"):
            resp = QMessageBox.question(
                self, "Download Failed",
                f"{msg}\n\nOpen the GitHub release page in your browser instead?",
            )
            if resp == QMessageBox.StandardButton.Yes:
                QDesktopServices.openUrl(QUrl(self.dados_release["html_url"]))
                self.accept()

    def _ao_clicar_fechar(self):
        if self.worker_download and self.worker_download.isRunning():
            self.worker_download.cancelar()
            self.btn_fechar.setEnabled(False)
            self.lbl_status.setText("Cancelling download...")
        else:
            self.accept()

    def closeEvent(self, event):
        if self.worker_download and self.worker_download.isRunning():
            self.worker_download.cancelar()
            self.worker_download.wait(3000)
        super().closeEvent(event)

def verificar_atualizacoes(window):
    JanelaAtualizacao(window).exec()
