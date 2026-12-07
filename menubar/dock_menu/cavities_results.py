from PyQt6.QtWidgets import (QGroupBox, QVBoxLayout, QHBoxLayout, 
                             QWidget, QLabel, QTreeWidget, QTreeWidgetItem, 
                             QHeaderView, QFrame, QCheckBox)
from PyQt6.QtCore import Qt, pyqtSignal

def criar_label_selecionavel(texto):
    lbl = QLabel(texto)
    lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return lbl

class PainelResultadosCavidades(QGroupBox):
    # CRIAMOS UM SINAL DE ALERTA PARA A INTERFACE PRINCIPAL
    superficie_alterada = pyqtSignal()

    def __init__(self):
        super().__init__("Detection Results (P2Rank AI)")
        layout = QVBoxLayout(self)
        
        self.arvore = QTreeWidget()
        self.arvore.setIndentation(12)
        self.arvore.setStyleSheet("QTreeView::item { padding: 0px; }") 
        self.arvore.setHeaderLabels(["Cavity", "SASA (Å²)", "Drug Score", "Druggability", "Surface"])
        
        header = self.arvore.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        header.resizeSection(4, 50)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        self.arvore.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout.addWidget(self.arvore)

    def popular_resultados(self, cavidades):
        self.arvore.clear()
        
        for cav in cavidades:
            item_pai = QTreeWidgetItem([f"#{cav['id']}", cav['sasa'], cav['score'], cav['drug'], ""])
            for col in range(4):
                item_pai.setTextAlignment(col, Qt.AlignmentFlag.AlignCenter)
            
            self.arvore.addTopLevelItem(item_pai)
            
            # Caixa de Checkbox configurada para avisar o 3D
            widget_check = QWidget()
            layout_check = QHBoxLayout(widget_check)
            layout_check.setContentsMargins(0, 0, 0, 0)
            checkbox_surface = QCheckBox()
            
            # Escondemos os dados brutos ("A_106") dentro da caixinha!
            checkbox_surface.setProperty("raw_res", cav.get("raw_res", []))
            checkbox_surface.stateChanged.connect(self.superficie_alterada.emit)
            
            layout_check.addWidget(checkbox_surface, alignment=Qt.AlignmentFlag.AlignCenter)
            self.arvore.setItemWidget(item_pai, 4, widget_check)
            
            item_filho = QTreeWidgetItem()
            item_pai.addChild(item_filho)
            item_filho.setFirstColumnSpanned(True) 
            
            widget_detalhes = QWidget()
            layout_detalhes = QVBoxLayout(widget_detalhes)  
            layout_detalhes.setContentsMargins(0, 5, 10, 5) 
            layout_detalhes.setSpacing(6)
            
            sep1 = QFrame()
            sep1.setFixedHeight(1)
            sep1.setStyleSheet("background-color: #d3d3d3;")
            layout_detalhes.addWidget(sep1)
            
            layout_coords = QHBoxLayout()
            layout_coords.setContentsMargins(0, 0, 0, 0)
            
            lbl_center = criar_label_selecionavel(f"<b>Box Center (Å):</b> <span style='color:gray'>{cav['center']}</span>")
            lbl_box = criar_label_selecionavel(f"<b>Size (Å):</b> <span style='color:gray'>{cav.get('box_size', 'N/A')}</span>")
            
            layout_coords.addWidget(lbl_center)
            layout_coords.addWidget(lbl_box)
            layout_coords.addStretch() 
            layout_detalhes.addLayout(layout_coords)
            
            sep2 = QFrame()
            sep2.setFixedHeight(1)
            sep2.setStyleSheet("background-color: #d3d3d3;")
            layout_detalhes.addWidget(sep2)
            
            lbl_residuos = criar_label_selecionavel(f"<b>Residues:</b> <span style='color:gray'>{cav['res']}</span>")
            lbl_residuos.setWordWrap(True) 
            layout_detalhes.addWidget(lbl_residuos)
            
            self.arvore.setItemWidget(item_filho, 0, widget_detalhes)

    def obter_cavidades_marcadas(self):
        """Varre a tabela e devolve a lista de resíduos brutos de quem está marcado."""
        marcadas = []
        for i in range(self.arvore.topLevelItemCount()):
            item = self.arvore.topLevelItem(i)
            widget = self.arvore.itemWidget(item, 4)
            if widget:
                chk = widget.findChild(QCheckBox)
                if chk and chk.isChecked():
                    marcadas.append(chk.property("raw_res"))
        return marcadas