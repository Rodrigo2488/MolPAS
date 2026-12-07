from PyQt6.QtCore import Qt
from typing import (Tuple, Callable)
from PyQt6.QtGui import (QColor, QPainter, QPen, QBrush)
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QFrame, QCheckBox, QApplication, QMessageBox)

class CheckBoxCamada(QCheckBox):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(18, 18)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setChecked(True)
        self.setStyleSheet("background: transparent;")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(1, 1, -1, -1)

        if self.isChecked():
            painter.setBrush(QBrush(QColor("#2b78e4")))
            painter.setPen(QPen(QColor("#1e5aab"), 1))
            painter.drawRoundedRect(rect, 3, 3)

            pen = QPen(QColor("#ffffff"), 2.0)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)

            rx, ry = rect.x(), rect.y()
            rw, rh = rect.width(), rect.height()

            p1_x = rx + int(rw * 0.22)
            p1_y = ry + int(rh * 0.50)
            p2_x = rx + int(rw * 0.44)
            p2_y = ry + int(rh * 0.72)
            p3_x = rx + int(rw * 0.78)
            p3_y = ry + int(rh * 0.28)

            painter.drawLine(p1_x, p1_y, p2_x, p2_y)
            painter.drawLine(p2_x, p2_y, p3_x, p3_y)
        else:
            painter.setBrush(QBrush(QColor("#ffffff")))
            painter.setPen(QPen(QColor("#b0b8c4"), 1.2))
            painter.drawRoundedRect(rect, 3, 3)

        painter.end()


class RMSDScaleBar(QWidget):
    """Barra de escala visual para interpretação do RMSD (0 - 2 Å - 4 Å)."""

    def __init__(self, rmsd_val: float, parent=None):
        super().__init__(parent)
        self.rmsd_val = rmsd_val
        self.setFixedHeight(32)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        bar_container = QFrame()
        bar_container.setFixedHeight(14)
        bar_layout = QHBoxLayout(bar_container)
        bar_layout.setContentsMargins(0, 0, 0, 0)
        bar_layout.setSpacing(0)

        zone_good = QFrame()
        zone_good.setStyleSheet("background-color: #28a745; border-radius: 3px 0 0 3px;")
        bar_layout.addWidget(zone_good, stretch=33)

        zone_mid = QFrame()
        zone_mid.setStyleSheet("background-color: #fd7e14;")
        bar_layout.addWidget(zone_mid, stretch=33)

        zone_bad = QFrame()
        zone_bad.setStyleSheet("background-color: #dc3545; border-radius: 0 3px 3px 0;")
        bar_layout.addWidget(zone_bad, stretch=34)

        layout.addWidget(bar_container)

        label_row = QHBoxLayout()
        label_row.setContentsMargins(0, 0, 0, 0)
        lbl_l = QLabel("0")
        lbl_l.setStyleSheet("font-size: 9px; color: #888; border: none;")
        lbl_m1 = QLabel("≤ 2 Å ✓")
        lbl_m1.setStyleSheet("font-size: 9px; color: #28a745; font-weight: bold; border: none;")
        lbl_m1.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_m2 = QLabel("2 – 4 Å")
        lbl_m2.setStyleSheet("font-size: 9px; color: #fd7e14; font-weight: bold; border: none;")
        lbl_m2.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_r = QLabel("> 4 Å")
        lbl_r.setStyleSheet("font-size: 9px; color: #dc3545; font-weight: bold; border: none;")
        lbl_r.setAlignment(Qt.AlignmentFlag.AlignRight)

        label_row.addWidget(lbl_l)
        label_row.addWidget(lbl_m1, stretch=1)
        label_row.addWidget(lbl_m2, stretch=1)
        label_row.addWidget(lbl_r)
        layout.addLayout(label_row)


def criar_celula_checkbox(model_idx: int, callback: Callable[[int, bool], None]) -> Tuple[QWidget, CheckBoxCamada]:
    """Cria o container centralizado com CheckBoxCamada para a tabela de camadas."""
    container = QWidget()
    lay = QHBoxLayout(container)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

    chk = CheckBoxCamada()
    chk.toggled.connect(lambda checked, mid=model_idx: callback(mid, checked))
    lay.addWidget(chk)
    return container, chk


def copiar_resultado_rmsd(resultado, ref_nome: str, prb_nome: str, parent=None):
    """Copia o sumário científico do RMSD formatado para o clipboard."""
    mode = "Superposition (Kabsch)" if resultado.is_aligned else "In-Situ (no alignment)"
    standard_text = (
        "Conformational similarity (Kabsch least-squares)"
        if resultado.is_aligned
        else "CASF / DUD-E docking benchmark (≤ 2.0 Å = success)"
    )
    raw = getattr(resultado, 'total_atoms_raw', 0)
    atom_types = "Heavy Atoms Only" if raw > 0 and resultado.total_atoms < raw else "All Atoms"
    chirality_line = f"Chirality:      Inversion Detected ⚠\n" if resultado.chiral_inverted else ""

    text = (
        f"=== MolPAS RMSD Result ===\n"
        f"Reference:      {ref_nome}\n"
        f"Target:         {prb_nome}\n"
        f"RMSD:           {resultado.rmsd:.4f} Å\n"
        f"Max Drift:      {resultado.max_deviation:.4f} Å (d_max)\n"
        f"Interpretation: {resultado.interpretation}\n"
        f"{chirality_line}"
        f"Mode:           {mode}\n"
        f"Method:         {resultado.method_used}\n"
        f"Atoms:          {resultado.aligned_atoms} / {resultado.total_atoms} ({atom_types})\n"
        f"Standard:       {standard_text}\n"
    )
    clipboard = QApplication.clipboard()
    if clipboard:
        clipboard.setText(text)
        QMessageBox.information(parent, "Copied", "RMSD result summary copied to clipboard.")
