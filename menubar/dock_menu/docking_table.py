from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView
from PyQt6.QtCore import Qt

class NumericItem(QTableWidgetItem):
    """Item inteligente que ensina a tabela a ordenar números (ex: -10.5 é menor que -9.0)"""
    def __lt__(self, other):
        if isinstance(other, QTableWidgetItem):
            try:
                # Tenta converter os dois textos para Float e compara matematicamente
                return float(self.text()) < float(other.text())
            except ValueError:
                # Se falhar (ex: "Calc..."), compara como texto normal
                return self.text() < other.text()
        return super().__lt__(other)

class PosesTableWidget(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(0, 6, parent)
        
        self.setHorizontalHeaderLabels(["Ligand", "Run", "Pose", "Seed", "Affinity (kcal/mol)", "RMSD"])
        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 6):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Interactive)
            
        self.setColumnWidth(1, 100)   
        self.setColumnWidth(2, 100)   
        self.setColumnWidth(3, 120)   
        self.setColumnWidth(4, 150)   
        self.setColumnWidth(5, 120)   

        self.verticalHeader().setVisible(False)
        self.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.setStyleSheet("border: none; background-color: white;")
        
        # A MÁGICA: Habilita a ordenação clicando nos cabeçalhos!
        self.setSortingEnabled(True)

    def ajustar_colunas_rmsd(self, tem_referencia):
        if tem_referencia:
            self.setColumnCount(7)
            self.setHorizontalHeaderLabels(["Ligand", "Run", "Pose", "Seed", "Affinity (kcal/mol)", "Vina RMSD", "RMSD"])
            self.setColumnWidth(5, 100)
            self.setColumnWidth(6, 70)
        else:
            self.setColumnCount(6)
            self.setHorizontalHeaderLabels(["Ligand", "Run", "Pose", "Seed", "Affinity (kcal/mol)", "Vina RMSD"])
            self.setColumnWidth(5, 120)

    def adicionar_linha(self, ligante, run, pose, seed, afinidade, rmsd, tem_referencia=False):
        # DESLIGA a ordenação temporariamente durante a inserção para a tabela não piscar/bugar
        self.setSortingEnabled(False)
        
        linha = self.rowCount()
        self.insertRow(linha)
        
        nome_exibicao = str(ligante)
        if len(nome_exibicao) > 20: 
            nome_exibicao = nome_exibicao[:17] + "..."
            
        item_lig = QTableWidgetItem(nome_exibicao)
        item_lig.setToolTip(str(ligante))
        
        # Adiciona os itens (Usando o NumericItem para as colunas matemáticas)
        self.setItem(linha, 0, item_lig)
        self.setItem(linha, 1, NumericItem(str(run)))
        self.setItem(linha, 2, NumericItem(str(pose)))
        self.setItem(linha, 3, NumericItem(str(seed)))
        self.setItem(linha, 4, NumericItem(f"{afinidade:.2f}"))
        self.setItem(linha, 5, NumericItem(f"{rmsd:.2f}"))
        
        item_calc_true = None
        if tem_referencia:
            item_calc_true = NumericItem("Calc...")
            item_calc_true.setForeground(Qt.GlobalColor.gray)
            self.setItem(linha, 6, item_calc_true)
        
        # Centraliza tudo (menos o nome do ligante)
        for i in range(1, self.columnCount()):
            item = self.item(linha, i)
            if item:
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                
        # LIGA a ordenação novamente
        self.setSortingEnabled(True)
        self.scrollToBottom()
        
        # Retorna o objeto da célula de True RMSD para podermos editá-lo depois!
        return item_calc_true