from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, 
                             QRadioButton, QGroupBox, QComboBox, QPushButton, QLabel)

class JanelaSpinMovie(QDialog):
    def __init__(self, parent, view_widget):
        super().__init__(parent)
        self.setWindowTitle("Spin Movie Control")
        self.view_widget = view_widget
        
        # setModal(False) permite que você clique na tela do programa enquanto esta janela está aberta!
        self.setModal(False) 
        self.setFixedSize(250, 260) 

        layout = QVBoxLayout(self)

        # === CAIXA DE DIREÇÃO (Direction) ===
        grupo_direcao = QGroupBox("Direction")
        layout_direcao = QVBoxLayout()
        
        self.rb_random = QRadioButton("Random")
        self.rb_right = QRadioButton("Right")
        self.rb_left = QRadioButton("Left")
        self.rb_up = QRadioButton("Up")
        self.rb_down = QRadioButton("Down")

        self.rb_random.setChecked(True) # Random vem marcado por padrão!

        layout_direcao.addWidget(self.rb_random)
        layout_direcao.addWidget(self.rb_right)
        layout_direcao.addWidget(self.rb_left)
        layout_direcao.addWidget(self.rb_up)
        layout_direcao.addWidget(self.rb_down)
        grupo_direcao.setLayout(layout_direcao)
        layout.addWidget(grupo_direcao)

        # === CAIXA DE VELOCIDADE (Speed) ===
        layout_speed = QHBoxLayout()
        label_speed = QLabel("Speed:")
        self.cb_speed = QComboBox()
        self.cb_speed.addItems(["0.25x", "0.75x", "1x", "1.5x", "2x"])
        self.cb_speed.setCurrentText("1x") # 1x vem como padrão!
        
        layout_speed.addWidget(label_speed)
        layout_speed.addWidget(self.cb_speed)
        layout.addLayout(layout_speed)

        # === BOTÕES PLAY E STOP ===
        layout_botoes = QHBoxLayout()
        self.btn_play = QPushButton("Play")
        self.btn_stop = QPushButton("Stop")

        self.btn_play.clicked.connect(self.iniciar_spin)
        self.btn_stop.clicked.connect(self.parar_spin)

        layout_botoes.addWidget(self.btn_play)
        layout_botoes.addWidget(self.btn_stop)
        
        layout.addLayout(layout_botoes)

    def iniciar_spin(self):
        # Calcula a velocidade baseando-se no multiplicador da caixinha
        texto_velocidade = self.cb_speed.currentText().replace("x", "")
        multiplicador = float(texto_velocidade)
        velocidade_base = 0.5 # A velocidade padrão ideal do 3Dmol
        velocidade_final = velocidade_base * multiplicador

        # Define o eixo de rotação dependendo do que estiver marcado
        if self.rb_right.isChecked():
            eixo = "'y'"
            velocidade_final = velocidade_final 
        elif self.rb_left.isChecked():
            eixo = "'y'"
            velocidade_final = -velocidade_final 
        elif self.rb_up.isChecked():
            eixo = "'x'"
            velocidade_final = -velocidade_final 
        elif self.rb_down.isChecked():
            eixo = "'x'"
            velocidade_final = velocidade_final 
        else:
            # Eixo Aleatório (Random)
            eixo = "[Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5]"

        # Envia a ordem para o 3Dmol
        codigo_js = f"""
        if (typeof viewer !== 'undefined') {{
            viewer.spin({eixo}, {velocidade_final});
        }}
        """
        self.view_widget.page().runJavaScript(codigo_js)

    def parar_spin(self):
        codigo_js = "if (typeof viewer !== 'undefined') { viewer.spin(false); }"
        self.view_widget.page().runJavaScript(codigo_js)

    def closeEvent(self, event):
        # Se fechar no X vermelho, a molécula para de girar
        self.parar_spin()
        super().closeEvent(event)


def abrir_janela_spin(app):
    """Função auxiliar para abrir a janela a partir do menu."""
    if not hasattr(app, 'central_tabs') or app.central_tabs.count() == 0:
        return
    view_widget = app.central_tabs.currentWidget()
    if not hasattr(view_widget, 'page'):
        return
        
    # Impede que o usuário abra várias janelas de Spin ao mesmo tempo
    if hasattr(app, 'janela_spin') and app.janela_spin.isVisible():
        app.janela_spin.raise_()
        app.janela_spin.activateWindow()
        return

    # Cria e exibe a janelinha flutuante
    app.janela_spin = JanelaSpinMovie(app, view_widget)
    app.janela_spin.show()