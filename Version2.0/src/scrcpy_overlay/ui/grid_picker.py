"""Word-style drag-and-drop table grid picker popup."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


class GridMatrixWidget(QWidget):
    """Interactive R x C hover grid matrix."""

    hovered_changed = Signal(int, int)
    grid_picked = Signal(int, int)

    def __init__(self, max_rows: int = 8, max_cols: int = 6, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.max_rows = max_rows
        self.max_cols = max_cols
        self.cell_size = 24
        self.gap = 4
        self.hover_row = 4
        self.hover_col = 3
        self.setMouseTracking(True)
        w = max_cols * self.cell_size + (max_cols + 1) * self.gap
        h = max_rows * self.cell_size + (max_rows + 1) * self.gap
        self.setFixedSize(w, h)

    def _cell_at(self, pos: QPoint) -> tuple[int, int]:
        step = self.cell_size + self.gap
        col = max(1, min(self.max_cols, int(pos.x() // step) + 1))
        row = max(1, min(self.max_rows, int(pos.y() // step) + 1))
        return row, col

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        row, col = self._cell_at(event.position().toPoint())
        if row != self.hover_row or col != self.hover_col:
            self.hover_row, self.hover_col = row, col
            self.hovered_changed.emit(row, col)
            self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            row, col = self._cell_at(event.position().toPoint())
            self.grid_picked.emit(row, col)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for r in range(self.max_rows):
            for c in range(self.max_cols):
                x = self.gap + c * (self.cell_size + self.gap)
                y = self.gap + r * (self.cell_size + self.gap)
                selected = (r < self.hover_row) and (c < self.hover_col)
                if selected:
                    painter.setBrush(QBrush(QColor(0, 229, 255, 110)))
                    painter.setPen(QPen(QColor(0, 229, 255), 1.5))
                else:
                    painter.setBrush(QBrush(QColor(30, 41, 59, 200)))
                    painter.setPen(QPen(QColor(71, 85, 105), 1))
                painter.drawRoundedRect(x, y, self.cell_size, self.cell_size, 3, 3)


class WordTablePickerPopup(QFrame):
    """Popup dialog for selecting R x C grid dimensions."""

    grid_selected = Signal(int, int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setStyleSheet(
            """
            WordTablePickerPopup {
                background-color: #0f172a;
                border: 2px solid #00e5ff;
                border-radius: 8px;
            }
            QLabel { color: #e2e8f0; font-size: 12px; font-weight: bold; }
            QPushButton {
                background-color: #1e293b; color: #38bdf8;
                border: 1px solid #38bdf8; border-radius: 4px; padding: 4px 8px;
                font-size: 11px; font-weight: bold;
            }
            QPushButton:hover { background-color: #0284c7; color: #ffffff; }
            """
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        self.lbl_title = QLabel("📐 Chia lưới bàn phím: 4 × 3")
        layout.addWidget(self.lbl_title)

        self.matrix = GridMatrixWidget()
        self.matrix.hovered_changed.connect(
            lambda r, c: self.lbl_title.setText(f"📐 Chia lưới bàn phím: {r} × {c}")
        )
        self.matrix.grid_picked.connect(self._on_picked)
        layout.addWidget(self.matrix)

        quick_row = QHBoxLayout()
        btn_4x3 = QPushButton("4×3 (PIN)")
        btn_4x3.clicked.connect(lambda: self._on_picked(4, 3))
        btn_4x10 = QPushButton("4×10 (QWERTY)")
        btn_4x10.clicked.connect(lambda: self._on_picked(4, 10))
        quick_row.addWidget(btn_4x3)
        quick_row.addWidget(btn_4x10)
        layout.addLayout(quick_row)

    def _on_picked(self, rows: int, cols: int) -> None:
        self.grid_selected.emit(rows, cols)
        self.close()
