from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QTreeWidget, QTreeWidgetItem)

class BuildComplexTree(QTreeWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHeaderLabel("Build Complex Workspace")
        self.reconstruir_arvore()

    def reconstruir_arvore(self, proteina=None, ligantes=None):
        self.clear()
        
        # Pasta de Receptores/Proteínas
        self.no_prot = QTreeWidgetItem(self, ["Receptor"])
        self.no_prot.setExpanded(True)
        if proteina:
            item_p = QTreeWidgetItem(self.no_prot, [proteina.get('nome', 'Protein')])
            item_p.setFlags(item_p.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item_p.setCheckState(0, Qt.CheckState.Checked)

        # Pasta de Ligantes (com afinidade se houver)
        self.no_lig = QTreeWidgetItem(self, ["Ligands"])
        self.no_lig.setExpanded(True)
        if ligantes:
            for lig in ligantes:
                nome_exibicao = f"{lig['nome']} ({lig.get('affinity', 'N/A')} kcal/mol)"
                item_l = QTreeWidgetItem(self.no_lig, [nome_exibicao])
                item_l.setFlags(item_l.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item_l.setCheckState(0, Qt.CheckState.Checked)

    def possui_moleculas_calculaveis(self):
        return True