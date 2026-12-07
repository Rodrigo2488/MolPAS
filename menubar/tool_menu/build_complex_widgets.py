from PyQt6.QtCore import (Qt, QRectF)
from PyQt6.QtGui import (QPainter, QColor, QPen, QBrush)
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
                             QFrame, QTableWidget, QHeaderView, QStyledItemDelegate, QStyle)

class CheckboxPoseDelegate(QStyledItemDelegate):

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        is_selected = bool(option.state & QStyle.StateFlag.State_Selected)
        rect = option.rect

        bg_color = QColor('#eef4fd') if is_selected else QColor('#ffffff')
        painter.fillRect(rect, bg_color)

        painter.setPen(QPen(QColor('#f4f4f4'), 1))
        painter.drawLine(rect.left(), rect.bottom(), rect.right(), rect.bottom())

        if index.column() == 0:
            check_state = index.data(Qt.ItemDataRole.CheckStateRole)
            cb_size = 16
            cb_x = rect.x() + 8
            cb_y = rect.y() + int((rect.height() - cb_size) / 2)
            cb_rect = QRectF(cb_x, cb_y, cb_size, cb_size)

            is_checked = check_state in (Qt.CheckState.Checked, 2, Qt.CheckState.Checked.value)

            if is_checked:
                painter.setBrush(QBrush(QColor('#2b78e4')))
                painter.setPen(QPen(QColor('#1e5aab'), 1))
                painter.drawRoundedRect(cb_rect, 3, 3)

                pen = QPen(QColor('#ffffff'), 2.0)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                painter.setPen(pen)

                p1_x = cb_x + cb_size * 0.22
                p1_y = cb_y + cb_size * 0.50
                p2_x = cb_x + cb_size * 0.44
                p2_y = cb_y + cb_size * 0.72
                p3_x = cb_x + cb_size * 0.78
                p3_y = cb_y + cb_size * 0.28

                painter.drawLine(int(p1_x), int(p1_y), int(p2_x), int(p2_y))
                painter.drawLine(int(p2_x), int(p2_y), int(p3_x), int(p3_y))
            else:
                painter.setBrush(QBrush(QColor('#ffffff')))
                painter.setPen(QPen(QColor('#b0b8c4'), 1.2))
                painter.drawRoundedRect(cb_rect, 3, 3)

            texto = str(index.data(Qt.ItemDataRole.DisplayRole) or '')
            text_rect = QRectF(cb_x + cb_size + 8, rect.y(), rect.width() - (cb_size + 16), rect.height())
            text_color = QColor('#1e5aab') if is_selected else QColor('#222222')
            painter.setPen(text_color)
            font = painter.font()
            if is_selected:
                font.setBold(True)
            painter.setFont(font)
            painter.drawText(text_rect, int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), texto)
        else:
            texto = str(index.data(Qt.ItemDataRole.DisplayRole) or '')
            text_color = QColor('#1e5aab') if is_selected else QColor('#333333')
            painter.setPen(text_color)
            font = painter.font()
            if is_selected:
                font.setBold(True)
            painter.setFont(font)
            painter.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), texto)

        painter.restore()

    def editorEvent(self, event, model, option, index):
        from PyQt6.QtCore import QEvent
        if event.type() == QEvent.Type.MouseButtonRelease:
            idx0 = index.siblingAtColumn(0)
            model.setData(idx0, 2, Qt.ItemDataRole.CheckStateRole)
            return True
        return super().editorEvent(event, model, option, index)


def criar_card_receptor():
    """Cria e estiliza o card superior de exibição do receptor carregado."""
    card = QFrame()
    card.setStyleSheet("QFrame { background-color: #ffffff; border: 1px solid #e0e0e0; border-radius: 7px; }")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(12, 10, 12, 10)
    layout.setSpacing(5)

    lbl_sub = QLabel("RECEPTOR MACROMOLECULE")
    lbl_sub.setStyleSheet("color: #666; font-size: 10px; font-weight: bold; border: none;")
    layout.addWidget(lbl_sub)

    lbl_rec = QLabel("None loaded")
    lbl_rec.setStyleSheet("font-size: 16px; font-weight: bold; color: #888; border: none; font-style: italic;")
    lbl_rec.setWordWrap(True)
    layout.addWidget(lbl_rec)

    lbl_badge = QLabel("Awaiting receptor structure")
    lbl_badge.setStyleSheet(
        "font-size: 11px; color: #ffffff; background: #6c757d; "
        "padding: 4px 8px; border-radius: 4px; border: none; font-weight: bold;"
    )
    lbl_badge.setWordWrap(True)
    layout.addWidget(lbl_badge)
    return card, lbl_rec, lbl_badge


def criar_card_detalhes():
    """Cria o card de detalhes do complexo com linha de RMSD dinamicamente retrátil."""
    card = QFrame()
    card.setStyleSheet("background-color: #ffffff; border: 1px solid #e0e0e0; border-radius: 7px;")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(12, 8, 12, 8)
    layout.setSpacing(0)

    def _add_row(label: str, divider: bool = True):
        h_lay = QHBoxLayout()
        h_lay.setContentsMargins(0, 5, 0, 5)
        lbl_k = QLabel(label)
        lbl_k.setStyleSheet("color: #777; font-size: 11px; border: none;")
        lbl_v = QLabel("None")
        lbl_v.setStyleSheet("color: #222; font-size: 11px; font-weight: bold; border: none;")
        lbl_v.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl_v.setWordWrap(True)
        h_lay.addWidget(lbl_k, stretch=2)
        h_lay.addWidget(lbl_v, stretch=3)
        layout.addLayout(h_lay)

        if divider:
            div = QFrame()
            div.setFrameShape(QFrame.Shape.HLine)
            div.setStyleSheet("color: #f0f0f0; border: none; background: #f0f0f0;")
            div.setFixedHeight(1)
            layout.addWidget(div)
        return lbl_v

    lbl_pose = _add_row("Active Ligand Pose:")
    lbl_affinity = _add_row("Binding Affinity:")
    lbl_count = _add_row("Poses in Library:", divider=False)

    container_rmsd = QWidget()
    lay_rmsd = QVBoxLayout(container_rmsd)
    lay_rmsd.setContentsMargins(0, 0, 0, 0)
    lay_rmsd.setSpacing(0)

    div_rmsd = QFrame()
    div_rmsd.setFrameShape(QFrame.Shape.HLine)
    div_rmsd.setStyleSheet("color: #f0f0f0; border: none; background: #f0f0f0;")
    div_rmsd.setFixedHeight(1)
    lay_rmsd.addWidget(div_rmsd)

    h_rmsd = QHBoxLayout()
    h_rmsd.setContentsMargins(0, 5, 0, 5)
    lbl_k_rmsd = QLabel("RMSD:")
    lbl_k_rmsd.setStyleSheet("color: #777; font-size: 11px; border: none;")
    lbl_rmsd = QLabel("None")
    lbl_rmsd.setStyleSheet("color: #222; font-size: 11px; font-weight: bold; border: none;")
    lbl_rmsd.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    h_rmsd.addWidget(lbl_k_rmsd, stretch=2)
    h_rmsd.addWidget(lbl_rmsd, stretch=3)
    lay_rmsd.addLayout(h_rmsd)

    layout.addWidget(container_rmsd)
    container_rmsd.setVisible(False)

    return card, lbl_pose, lbl_affinity, lbl_count, container_rmsd, lbl_rmsd


def configurar_tabela_poses(tabela: QTableWidget, delegate: QStyledItemDelegate):
    """Aplica configurações, estilos e comportamento de seleção padronizados na tabela de poses."""
    tabela.setHorizontalHeaderLabels(["Ligand", "Run", "Pose", "Affinity"])
    tabela.verticalHeader().setVisible(False)
    tabela.setShowGrid(False)
    tabela.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    tabela.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
    tabela.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    tabela.setItemDelegate(delegate)

    tabela.setStyleSheet("""
        QTableWidget {
            background-color: #ffffff; border: 1px solid #e0e0e0;
            border-radius: 7px; font-size: 11px;
            selection-background-color: #eef4fd; selection-color: #1e5aab; outline: none;
        }
        QHeaderView::section {
            background-color: #f1f3f5; color: #555555; font-weight: bold;
            border: none; border-bottom: 1px solid #e0e0e0; padding: 4px;
        }
    """)

    header = tabela.horizontalHeader()
    header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
    header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
    header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
    header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
    header.setSectionsClickable(True)
    header.setSortIndicatorShown(True)
    tabela.setSortingEnabled(True)


def criar_botoes_acao(on_export, on_import, on_clear):
    """Cria os botões de ação inferiores com o estilo visual padronizado do MolPAS."""
    btn_export = QPushButton("Export Complex (PDB)…")
    btn_export.setStyleSheet("""
        QPushButton {
            font-weight: bold; background-color: #2b78e4; color: white;
            border-radius: 4px; padding: 8px; font-size: 12px;
        }
        QPushButton:hover { background-color: #1e5aab; }
    """)
    btn_export.clicked.connect(on_export)

    h_botoes = QHBoxLayout()
    h_botoes.setSpacing(6)
    btn_style = """
        QPushButton {
            font-weight: bold; background-color: #e0e0e0; color: #333;
            border: 1px solid #ccc; border-radius: 4px; padding: 7px; font-size: 11px;
        }
        QPushButton:hover { background-color: #d6d6d6; }
    """
    btn_import = QPushButton("Import Files…")
    btn_import.setStyleSheet(btn_style)
    btn_import.clicked.connect(on_import)
    h_botoes.addWidget(btn_import, stretch=1)

    btn_limpar = QPushButton("Clear Workspace")
    btn_limpar.setStyleSheet(btn_style)
    btn_limpar.clicked.connect(on_clear)
    h_botoes.addWidget(btn_limpar, stretch=1)
    return btn_export, btn_import, btn_limpar, h_botoes

