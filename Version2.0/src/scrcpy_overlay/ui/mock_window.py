"""Mock QtScrcpy window for --demo testing without a physical Android phone."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class MockQtScrcpyWindow(QWidget):
    """Simulates a Phone-<serial> QtScrcpy window with a black FLAG_SECURE area."""

    def __init__(self, serial: str = "DEMO_DEVICE") -> None:
        super().__init__()
        self.setWindowTitle(f"Phone-{serial} [Mock QtScrcpy]")
        self.resize(405, 840)
        self.setStyleSheet("background-color: #050508;")

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl = QLabel(
            "FLAG_SECURE BLACK SCREEN (DEMO)\n\n"
            "Bấm [🔍 Soi XML] hoặc F5 trên Dock bên dưới\n"
            "để kiểm tra Overlay, F9 vẽ khung & chia lưới."
        )
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("color: #64748b; font-size: 13px; font-weight: bold;")
        layout.addWidget(lbl)
