import sys
import json
import platform
import webbrowser
import urllib.request
import urllib.error
from urllib.parse import quote
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QLineEdit, QTextEdit, QComboBox, QPushButton, QHBoxLayout, QMessageBox)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

WEBHOOK_URL = "https://script.google.com/macros/s/AKfycbwSiWCI6Uh5dbCB3VARwNqJKsZpyC4uYUYsY9OM8kQfyMQSwz9PEZdjMnSZySRoxFeSYw/exec"

# Worker assincrono para envio do report ao Google Apps Script
class WorkerEnviarReport(QThread):
    sinal_sucesso = pyqtSignal(str)
    sinal_erro = pyqtSignal(str)

    def __init__(self, email, nome, categoria, mensagem):
        super().__init__()
        self.email = email
        self.nome = nome
        self.categoria = categoria
        self.mensagem = mensagem

    def run(self):
        dados = {
            "email": self.email,
            "name": self.nome,
            "category": self.categoria,
            "subject": f"Feedback from {self.nome}",
            "message": self.mensagem,
            "system_info": f"OS: {platform.system()} {platform.release()} | Python: {sys.version.split()[0]}"
        }
        try:
            payload = json.dumps(dados).encode('utf-8')
            req = urllib.request.Request(
                WEBHOOK_URL,
                data=payload,
                headers={
                    'Content-Type': 'application/json',
                    'Accept': 'application/json',
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
                }
            )
            with urllib.request.urlopen(req, timeout=15) as resposta:
                res_body = resposta.read().decode('utf-8', errors='replace')
                if resposta.status in (200, 201) or "success" in res_body.lower():
                    self.sinal_sucesso.emit("Thank you! Your feedback has been successfully submitted.")
                else:
                    self.sinal_erro.emit("The feedback server returned an unexpected response. Please try again later.")
        except urllib.error.URLError as e:
            self.sinal_erro.emit(f"Could not connect to server ({e.reason}).")
        except Exception as e:
            self.sinal_erro.emit(f"Failed to deliver message: {str(e)}")

class JanelaReport(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Reports & Feedback")
        self.setFixedSize(450, 480)
        self.setStyleSheet("background-color: #ffffff;")
        self._montar_ui()

    def _montar_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(10)

        lbl_titulo = QLabel("Submit Feedback or Bug Report")
        lbl_titulo.setStyleSheet("font-family: 'Segoe UI Semibold', 'Segoe UI'; font-size: 16px; font-weight: 700; color: #12294d;")
        layout.addWidget(lbl_titulo)

        lbl_sub = QLabel("Fill in the fields below. Your message will be delivered directly to the developer.")
        lbl_sub.setWordWrap(True)
        lbl_sub.setStyleSheet("font-family: 'Segoe UI'; font-size: 11px; color: #64748b; margin-bottom: 4px;")
        layout.addWidget(lbl_sub)

        lbl_email = QLabel("Your Email:")
        lbl_email.setStyleSheet("font-family: 'Segoe UI'; font-size: 12px; font-weight: 600; color: #334155;")
        layout.addWidget(lbl_email)

        self.input_email = QLineEdit()
        self.input_email.setPlaceholderText("name@example.com")
        self.input_email.setStyleSheet("QLineEdit { border: 1px solid #cbd5e1; border-radius: 6px; padding: 6px 10px; font-size: 12px; } QLineEdit:focus { border-color: #1e5aab; }")
        layout.addWidget(self.input_email)

        lbl_nome = QLabel("Your Name:")
        lbl_nome.setStyleSheet("font-family: 'Segoe UI'; font-size: 12px; font-weight: 600; color: #334155;")
        layout.addWidget(lbl_nome)

        self.input_nome = QLineEdit()
        self.input_nome.setPlaceholderText("Your name")
        self.input_nome.setStyleSheet("QLineEdit { border: 1px solid #cbd5e1; border-radius: 6px; padding: 6px 10px; font-size: 12px; } QLineEdit:focus { border-color: #1e5aab; }")
        layout.addWidget(self.input_nome)

        lbl_cat = QLabel("Category:")
        lbl_cat.setStyleSheet("font-family: 'Segoe UI'; font-size: 12px; font-weight: 600; color: #334155;")
        layout.addWidget(lbl_cat)

        self.combo_cat = QComboBox()
        self.combo_cat.addItems(["Bug Report", "Feature Suggestion", "Docking / Preparation Issue", "Visualization Question", "Other"])
        self.combo_cat.setStyleSheet("QComboBox { border: 1px solid #cbd5e1; border-radius: 6px; padding: 5px 10px; font-size: 12px; }")
        layout.addWidget(self.combo_cat)

        lbl_msg = QLabel("Message:")
        lbl_msg.setStyleSheet("font-family: 'Segoe UI'; font-size: 12px; font-weight: 600; color: #334155;")
        layout.addWidget(lbl_msg)

        self.input_msg = QTextEdit()
        self.input_msg.setPlaceholderText("Describe what happened or what feature you'd like to see...")
        self.input_msg.setStyleSheet("QTextEdit { border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px; font-size: 12px; } QTextEdit:focus { border-color: #1e5aab; }")
        layout.addWidget(self.input_msg)

        self.lbl_status = QLabel("")
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status.setStyleSheet("font-size: 11px; font-weight: 600; color: #64748b;")
        layout.addWidget(self.lbl_status)

        btn_box = QHBoxLayout()
        btn_box.setSpacing(10)

        self.btn_cancelar = QPushButton("Cancel")
        self.btn_cancelar.setStyleSheet("QPushButton { background-color: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; border-radius: 6px; padding: 7px 18px; font-size: 12px; font-weight: 600; } QPushButton:hover { background-color: #e2e8f0; }")
        self.btn_cancelar.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_cancelar)

        self.btn_enviar = QPushButton("Send Report")
        self.btn_enviar.setStyleSheet("QPushButton { background-color: #1e5aab; color: white; border: none; border-radius: 6px; padding: 7px 22px; font-size: 12px; font-weight: 600; } QPushButton:hover { background-color: #154589; }")
        self.btn_enviar.clicked.connect(self._enviar)
        btn_box.addWidget(self.btn_enviar)

        layout.addLayout(btn_box)

    def _enviar(self):
        email = self.input_email.text().strip()
        nome = self.input_nome.text().strip()
        msg = self.input_msg.toPlainText().strip()
        if not email or "@" not in email:
            QMessageBox.warning(self, "Invalid Email", "Please enter a valid email address so we can reply if needed.")
            return
        if not nome:
            QMessageBox.warning(self, "Missing Name", "Please enter your name.")
            return
        if not msg:
            QMessageBox.warning(self, "Empty Message", "Please enter your message before sending.")
            return

        self.btn_enviar.setEnabled(False)
        self.btn_cancelar.setEnabled(False)
        self.lbl_status.setText("Sending report...")
        self.lbl_status.setStyleSheet("font-size: 11px; font-weight: 600; color: #1e5aab;")

        self.worker = WorkerEnviarReport(email, nome, self.combo_cat.currentText(), msg)
        self.worker.sinal_sucesso.connect(self._ao_sucesso)
        self.worker.sinal_erro.connect(self._ao_erro)
        self.worker.start()

    def _ao_sucesso(self, msg):
        QMessageBox.information(self, "Feedback Submitted", msg)
        self.accept()

    def _ao_erro(self, erro_msg):
        self.btn_enviar.setEnabled(True)
        self.btn_cancelar.setEnabled(True)
        self.lbl_status.setText("Failed to send.")
        self.lbl_status.setStyleSheet("font-size: 11px; font-weight: 600; color: #d32f2f;")
        
        caixa = QMessageBox(self)
        caixa.setIcon(QMessageBox.Icon.Warning)
        caixa.setWindowTitle("Delivery Error")
        caixa.setText(f"{erro_msg}\n\nWould you like to open your email client instead?")
        btn_abrir_email = caixa.addButton("Open Email Client", QMessageBox.ButtonRole.ActionRole)
        caixa.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        caixa.exec()

        if caixa.clickedButton() == btn_abrir_email:
            self._abrir_email_cliente()

    def _abrir_email_cliente(self):
        email = self.input_email.text().strip()
        nome = self.input_nome.text().strip()
        cat = self.combo_cat.currentText()
        msg = self.input_msg.toPlainText().strip()
        corpo = f"Category: {cat}\nName: {nome}\nUser Email: {email}\nOS: {platform.system()} {platform.release()}\n\nMessage:\n{msg}"
        url_mailto = f"mailto:rodrigo2488.884@gmail.com?subject={quote(f'[MolPAS {cat}] Feedback from {nome}')}&body={quote(corpo)}"
        webbrowser.open(url_mailto)

def abrir_report(window):
    janela = JanelaReport(window)
    janela.exec()
