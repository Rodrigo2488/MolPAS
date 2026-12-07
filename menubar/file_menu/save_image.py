import base64
import io
from PIL import Image
from menubar.file_menu.save_image_js import obter_script_captura_viewer
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QComboBox, QFileDialog, QMessageBox,
                             QSpinBox, QFrame, QGridLayout)   

def obter_aba_atual(app):
    if not hasattr(app, 'central_tabs') or app.central_tabs.count() == 0: return None
    aba = app.central_tabs.currentWidget()
    if hasattr(aba, 'page') or (hasattr(aba, 'viewer') and hasattr(aba.viewer, 'page')): return aba
    return None

class JanelaExportarImagem(QDialog):
    def __init__(self, app, aba_atual, parent=None):
        super().__init__(parent)
        self.app = app
        self.aba_atual = aba_atual
        self.setWindowTitle("Save Image")
        self.setFixedSize(400, 400) 

        self.setStyleSheet("""
            QDialog { background-color: #fafafa; }
            QLabel { color: #444444; font-family: 'Segoe UI', Arial; font-size: 13px; }
            QLabel#secao { font-size: 11px; font-weight: 600; color: #888888; 
                            letter-spacing: 0.5px; }
            QComboBox, QSpinBox {
                background-color: #ffffff; color: #333333;
                border: 1px solid #d8d8d8; border-radius: 6px; padding: 6px 8px;
                min-height: 22px;
            }
            QComboBox:focus, QSpinBox:focus { border: 1px solid #0078d4; }
            QComboBox::drop-down { border: 0px; }
            QFrame#card {
                background-color: #ffffff; border: 1px solid #e8e8e8;
                border-radius: 8px;
            }
            QPushButton {
                background-color: #0078d4; color: white; border: none;
                border-radius: 6px; padding: 8px 18px; font-weight: 600;
            }
            QPushButton:hover { background-color: #1084d9; }
            QPushButton#btn_cancelar { background-color: transparent; color: #555555; 
                                         border: 1px solid #d8d8d8; }
            QPushButton#btn_cancelar:hover { background-color: #f0f0f0; }
            QPushButton#btn_link {
                background-color: transparent; border: none; padding: 2px;
                min-width: 22px; max-width: 22px;
            }
            QPushButton#btn_link:hover { background-color: #eef4fb; border-radius: 4px; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # --- Subtítulo ---
        subtitulo = QLabel("Configure the output before saving.")
        subtitulo.setStyleSheet("color: #999999; font-size: 12px;")
        layout.addWidget(subtitulo)

        # --- Card com as configurações ---
        card = QFrame()
        card.setObjectName("card")
        layout_card = QVBoxLayout(card)
        layout_card.setContentsMargins(18, 16, 18, 16)
        layout_card.setSpacing(14)

        # Qualidade
        label_secao_qualidade = QLabel("QUALITY")
        label_secao_qualidade.setObjectName("secao")
        layout_card.addWidget(label_secao_qualidade)

        self.combo_qualidade = QComboBox()
        self.combo_qualidade.addItems(["High (Publication)", "Medium", "Low (Draft)"])
        layout_card.addWidget(self.combo_qualidade)

        # Dimensões base obtidas do visualizador real (mesmo em abas compostas com painel lateral)
        widget_alvo = getattr(self.aba_atual, 'viewer', self.aba_atual)
        self.largura_base = widget_alvo.size().width()
        self.altura_base = widget_alvo.size().height()
        if self.largura_base <= 0 or self.altura_base <= 0:
            self.largura_base = self.aba_atual.size().width()
            self.altura_base = self.aba_atual.size().height()
        self._proporcao = self.altura_base / self.largura_base if self.largura_base > 0 else 1

        # Dimensões
        label_secao_dims = QLabel("DIMENSIONS")
        label_secao_dims.setObjectName("secao")
        layout_card.addWidget(label_secao_dims)

        layout_dims = QGridLayout()
        layout_dims.setHorizontalSpacing(8)
        layout_dims.setVerticalSpacing(4)

        label_width = QLabel("Width")
        label_height = QLabel("Height")
        layout_dims.addWidget(label_width, 0, 0)
        layout_dims.addWidget(label_height, 0, 2)

        self.spin_width = QSpinBox()
        self.spin_width.setRange(100, 15000)
        self.spin_width.setSuffix(" px")
        self.spin_width.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.spin_width.setMinimumWidth(110)
        layout_dims.addWidget(self.spin_width, 1, 0)

        self.btn_link = QPushButton("🔗")
        self.btn_link.setObjectName("btn_link")
        self.btn_link.setCheckable(True)
        self.btn_link.setChecked(True)
        self.btn_link.setToolTip("Keep aspect ratio")
        layout_dims.addWidget(self.btn_link, 1, 1)

        self.spin_height = QSpinBox()
        self.spin_height.setRange(100, 15000)
        self.spin_height.setSuffix(" px")
        self.spin_height.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.spin_height.setMinimumWidth(110)
        layout_dims.addWidget(self.spin_height, 1, 2)

        layout_card.addLayout(layout_dims)

        # Resolução
        label_secao_res = QLabel("RESOLUTION")
        label_secao_res.setObjectName("secao")
        layout_card.addWidget(label_secao_res)

        layout_res = QHBoxLayout()
        self.spin_dpi = QSpinBox()
        self.spin_dpi.setRange(72, 1200)
        self.spin_dpi.setSuffix(" dpi")
        self.spin_dpi.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.spin_dpi.setMinimumWidth(110)
        layout_res.addWidget(self.spin_dpi)
        layout_res.addStretch()
        layout_card.addLayout(layout_res)

        layout.addWidget(card)
        layout.addStretch()

        # Configura os valores iniciais baseados na seleção padrão (High)
        self._atualizar_qualidade(self.combo_qualidade.currentIndex())

        # Conecta os sinais APÓS configurar os valores iniciais
        self.combo_qualidade.currentIndexChanged.connect(self._atualizar_qualidade)
        self.spin_width.valueChanged.connect(self._sincronizar_altura)
        self.spin_height.valueChanged.connect(self._sincronizar_largura)

        # --- Botões de ação ---
        layout_botoes = QHBoxLayout()
        layout_botoes.addStretch()

        btn_cancelar = QPushButton("Cancel")
        btn_cancelar.setObjectName("btn_cancelar")
        btn_cancelar.clicked.connect(self.reject)

        btn_exportar = QPushButton("Save")
        btn_exportar.clicked.connect(self.processar_exportacao)

        layout_botoes.addWidget(btn_cancelar)
        layout_botoes.addWidget(btn_exportar)
        layout.addLayout(layout_botoes)

    def _atualizar_qualidade(self, index):
        """Atualiza as dimensões e DPI automaticamente ao mudar a qualidade no ComboBox"""
        if self.largura_base <= 0:
            return

        if index == 0:  # High (Publication) ~ 3000px
            fator_escala = 3000 / self.largura_base
            dpi_padrao = 300
        elif index == 1:  # Medium ~ 1920px (Full HD)
            fator_escala = 1920 / self.largura_base
            dpi_padrao = 150
        else:  # Low (Draft) ~ Tamanho real da tela (1x)
            fator_escala = 1.0
            dpi_padrao = 72

        nova_largura = int(self.largura_base * fator_escala)
        nova_altura = int(self.altura_base * fator_escala)

        # Bloqueia temporariamente os sinais para evitar loop infinito com os eventos de sincronização
        self.spin_width.blockSignals(True)
        self.spin_height.blockSignals(True)
        self.spin_dpi.blockSignals(True)

        self.spin_width.setValue(nova_largura)
        self.spin_height.setValue(nova_altura)
        self.spin_dpi.setValue(dpi_padrao)

        self.spin_width.blockSignals(False)
        self.spin_height.blockSignals(False)
        self.spin_dpi.blockSignals(False)

    def _sincronizar_altura(self, valor):
        if self.btn_link.isChecked():
            self.spin_height.blockSignals(True)
            self.spin_height.setValue(int(valor * self._proporcao))
            self.spin_height.blockSignals(False)

    def _sincronizar_largura(self, valor):
        if self.btn_link.isChecked() and self._proporcao > 0:
            self.spin_width.blockSignals(True)
            self.spin_width.setValue(int(valor / self._proporcao))
            self.spin_width.blockSignals(False)

    def processar_exportacao(self):
        caminho_arquivo, _ = QFileDialog.getSaveFileName(
            self, "Save Image", "", "PNG Images (*.png);;All Files (*)"
        )
        if not caminho_arquivo: return 
        self.accept() 
        
        # Coleta os valores escolhidos pelo usuário na interface
        largura_desejada = self.spin_width.value()
        altura_desejada = self.spin_height.value()
        dpi_desejado = self.spin_dpi.value()
        
        def callback_js(base64_string):
            if not base64_string or "," not in base64_string:
                QMessageBox.critical(None, "Error", "Failed to capture the image.")
                return
            try:
                # 1. Pega o arquivo cru
                dados_puros = base64_string.split(",")[1]
                binario = base64.b64decode(dados_puros)
                
                # 2. Abre a imagem na memória usando o Pillow
                imagem = Image.open(io.BytesIO(binario))
                orig_w, orig_h = imagem.size

                # 3. Preserva a geometria molecular original expandindo o fundo sem distorção
                razao_orig = orig_w / orig_h if orig_h > 0 else 1.0
                razao_alvo = largura_desejada / altura_desejada if altura_desejada > 0 else 1.0

                if abs(razao_orig - razao_alvo) < 0.005:
                    imagem_final = imagem.resize((largura_desejada, altura_desejada), Image.Resampling.LANCZOS)
                else:
                    escala = min(largura_desejada / orig_w, altura_desejada / orig_h)
                    novo_w = max(1, int(orig_w * escala))
                    novo_h = max(1, int(orig_h * escala))
                    img_escalada = imagem.resize((novo_w, novo_h), Image.Resampling.LANCZOS)

                    cor_fundo = (255, 255, 255, 255) if imagem.mode == 'RGBA' else (255, 255, 255)
                    try:
                        px = imagem.getpixel((0, 0))
                        if isinstance(px, (tuple, list, int)):
                            cor_fundo = px
                    except Exception:
                        pass

                    imagem_final = Image.new(imagem.mode, (largura_desejada, altura_desejada), cor_fundo)
                    offset_x = (largura_desejada - novo_w) // 2
                    offset_y = (altura_desejada - novo_h) // 2
                    imagem_final.paste(img_escalada, (offset_x, offset_y))

                # 4. Salva o arquivo final injetando o metadado de DPI
                imagem_final.save(
                    caminho_arquivo, 
                    format="PNG", 
                    dpi=(dpi_desejado, dpi_desejado)
                )
                
                QMessageBox.information(None, "Success", "Image saved successfully")
            except Exception as e:
                QMessageBox.critical(None, "Error", f"Error processing the image:\n{str(e)}")

        # Verifica se a aba atual tem a etiqueta "2D" que criamos no diagram.py
        # Abas de interacoes capturam o widget completo com quadro descritivo incluso
        if hasattr(self.aba_atual, 'capturar_imagem_com_legenda'):
            base64_legenda = self.aba_atual.capturar_imagem_com_legenda()
            callback_js(base64_legenda)
            return

        tipo = getattr(self.aba_atual, 'tipo_aba', '3D')
        js = obter_script_captura_viewer(tipo)
        self.aba_atual.page().runJavaScript(js, callback_js)

def abrir_dialogo_salvar(app):
    aba = obter_aba_atual(app)
    if aba:
        dialogo = JanelaExportarImagem(app, aba)
        dialogo.exec()
