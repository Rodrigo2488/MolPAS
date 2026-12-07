from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QAbstractItemView, QLabel, QApplication, QToolTip)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import (QKeySequence, QColor, QCursor)
import re

class TabelaCopiavel(QTableWidget):
    def keyPressEvent(self, event):
        # Captura o atalho de copiar (Ctrl+C ou Cmd+C no Mac)
        if event.matches(QKeySequence.StandardKey.Copy):
            self.copiar_selecao()
        else:
            super().keyPressEvent(event)

    def copiar_selecao(self):
        selecao = self.selectedIndexes()
        if not selecao:
            return
            
        # Encontra os limites do bloco selecionado (primeira e última linha/coluna)
        min_row = min(index.row() for index in selecao)
        max_row = max(index.row() for index in selecao)
        min_col = min(index.column() for index in selecao)
        max_col = max(index.column() for index in selecao)
        
        texto_copiado = ""
        for linha in range(min_row, max_row + 1):
            linha_dados = []
            for coluna in range(min_col, max_col + 1):
                item = self.item(linha, coluna)
                # Verifica se a célula específica está dentro da seleção atual
                if item and item.isSelected():
                    linha_dados.append(item.text())
                else:
                    linha_dados.append("") # Célula vazia se não foi selecionada
                    
            # Junta as colunas com "Tab" e pula a linha no final
            texto_copiado += "\t".join(linha_dados) + "\n"
        
        # Envia o texto formatado para a área de transferência do Windows/Linux/Mac
        QApplication.clipboard().setText(texto_copiado)

# =====================================================================
# FUNÇÕES AUXILIARES E CONSTRUÇÃO DA ABA
# =====================================================================
def extrair_sigla(nome_feature):
    """Extrai a sigla entre parênteses para os cabeçalhos."""
    match = re.search(r'\((.*?)\)', nome_feature)
    if match:
        return match.group(1)
    return nome_feature

def formatar_nome_ligante(nome):
    """Limpa extensões, detecta IDs do PubChem e trunca nomes muito longos."""
    nome_limpo = re.sub(r'\.(sdf|mol2|mol|pdbqt|pdb)$', '', nome, flags=re.IGNORECASE)
    
    match_cid = re.search(r'CID_(\d+)', nome_limpo, re.IGNORECASE)
    if match_cid:
        return f"CID_{match_cid.group(1)}"
        
    if len(nome_limpo) > 20:
        return nome_limpo[:17] + "..."
        
    return nome_limpo

def exibir_tabela_resultados(janela_principal, titulo_aba, dados_dict):
    """Cria uma nova aba contendo uma tabela com design perfeito estilo artigo científico."""
    if not dados_dict:
        return
        
    ligantes = list(dados_dict.keys())
    primeiro_ligante = ligantes[0]
    features_completas = list(dados_dict[primeiro_ligante].keys())
    
    cabecalhos = ["Ligands"] + [extrair_sigla(f) for f in features_completas]
    
    aba_resultados = QWidget()
    layout = QVBoxLayout(aba_resultados)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(0)
    
    # 1. Título Principal
    lbl_titulo = QLabel(titulo_aba)
    lbl_titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl_titulo.setStyleSheet("""
        QLabel {
            background-color: #4472c4; 
            color: white;
            font-weight: bold;
            font-family: 'Times New Roman';
            font-size: 16px;
            border: 1px solid black;
            border-bottom: none; 
            padding: 5px;
        }
    """)
    layout.addWidget(lbl_titulo)
    
    # 2. Cria a Tabela 
    tabela = TabelaCopiavel(len(ligantes), len(cabecalhos))
    tabela.setHorizontalHeaderLabels(cabecalhos)
    
    tabela.verticalHeader().setVisible(False)
    tabela.setShowGrid(False) 
    
    # Adicionamos a estilização global do QToolTip para a caixa flutuante ficar bonita
    tabela.setStyleSheet("""
        QToolTip {
            background-color: #ffffe0; 
            color: black; 
            border: 1px solid black; 
            font-family: 'Times New Roman'; 
            font-size: 14px; 
            padding: 2px;
        }
        
        QTableWidget {
            background-color: white;
            color: black;
            font-family: 'Times New Roman';
            font-size: 14px;
            border: 1px solid black; 
            border-right: none;
            border-bottom: none;
            outline: none; 
        }
        
        QTableWidget::item {
            border-right: 1px solid black;
            border-bottom: 1px solid black;
            padding: 4px;
        }
        
        QTableWidget::item:selected {
            background-color: #D9E2F3; 
            color: black;
        }
        
        QHeaderView::section {
            background-color: white;
            color: black;
            font-weight: bold;
            font-family: 'Times New Roman';
            font-size: 14px;
            border: none;
            border-right: 1px solid black;
            border-bottom: 1px solid black;
            padding: 4px;
        }
    """)
    
    tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    tabela.setAlternatingRowColors(False) 
    tabela.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    
    # 3. Preenche os Dados
    for linha, ligante in enumerate(ligantes):
        nome_formatado = formatar_nome_ligante(ligante)
        item_ligante = QTableWidgetItem(nome_formatado)
        item_ligante.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        tabela.setItem(linha, 0, item_ligante)
        
        for coluna, feature in enumerate(features_completas, start=1):
            dado_bruto = dados_dict[ligante].get(feature, ("N/A", ""))
            
            if isinstance(dado_bruto, tuple):
                texto_exibicao, tooltip = dado_bruto
            else:
                texto_exibicao, tooltip = str(dado_bruto), ""
                
            item_valor = QTableWidgetItem(str(texto_exibicao))
            item_valor.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            # --- FORMATAÇÃO INTELIGENTE (Só colore Fail e Warning) ---
            if texto_exibicao == "Fail":
                item_valor.setForeground(QColor("#d32f2f")) # Vermelho
                fonte = item_valor.font()
                fonte.setBold(True)
                item_valor.setFont(fonte)
                item_valor.setToolTip(tooltip) # Só adiciona tooltip onde tem falha
                
            elif texto_exibicao == "Warning":
                item_valor.setForeground(QColor("#ff9800")) # Laranja
                fonte = item_valor.font()
                fonte.setBold(True)
                item_valor.setFont(fonte)
                item_valor.setToolTip(tooltip)
                
            # O "Pass" ou números comuns caem no comportamento padrão do PyQt: 
            # Preto, sem negrito, sem tooltip.
                
            tabela.setItem(linha, coluna, item_valor)
            
    # --- A MÁGICA DO CLIQUE ---
    def mostrar_tooltip_ao_clicar(linha, coluna):
        """Força a caixa flutuante a aparecer instantaneamente onde o mouse clicou."""
        item = tabela.item(linha, coluna)
        if item and item.toolTip():
            # Mostra o texto do ToolTip na exata posição (X, Y) do cursor do mouse
            QToolTip.showText(QCursor.pos(), item.toolTip(), tabela)

    # Conecta o evento de clique na célula com a nossa função
    tabela.cellClicked.connect(mostrar_tooltip_ao_clicar)

    # 4. Ajusta a largura e Barras de Rolagem   
    tabela.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
    
    for i in range(1, len(cabecalhos)):
        tabela.horizontalHeader().setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
        
    tabela.horizontalHeader().setMinimumSectionSize(80)
    tabela.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    tabela.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
    layout.addWidget(tabela)
    
    index = janela_principal.central_tabs.addTab(aba_resultados, "Predictions")
    janela_principal.central_tabs.setCurrentIndex(index)