"""Macro Manager dialog and background playback worker."""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..core.adb import send_keyevent, send_tap
from ..core.macro import export_u2_script, load_all_macros, save_all_macros
from ..core.models import MacroProfile, MacroStep


class MacroPlaybackWorker(QThread):
    """Replay a MacroProfile sequentially with visual feedback signals."""

    step_executed = Signal(int, object)  # index, MacroStep
    playback_finished = Signal(str)

    def __init__(
        self,
        profile: MacroProfile,
        serial: Optional[str],
        device_client: Any = None,
        adb_path: str = "adb",
        demo: bool = False,
    ) -> None:
        super().__init__()
        self.profile = profile
        self.serial = serial
        self.device_client = device_client
        self.adb_path = adb_path
        self.demo = demo
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        for idx, step in enumerate(self.profile.steps):
            if self._cancelled:
                self.playback_finished.emit("Đã dừng Macro.")
                return
            self.step_executed.emit(idx, step)
            if not self.demo:
                if step.action_type == "tap" and step.x is not None and step.y is not None:
                    send_tap(step.x, step.y, self.serial, self.device_client, self.adb_path)
                elif step.action_type == "key" and step.key:
                    send_keyevent(step.key, self.serial, self.device_client, self.adb_path)
            time.sleep(max(0.05, step.delay_ms / 1000.0))
        self.playback_finished.emit(f"Hoàn thành Macro '{self.profile.name}' ({len(self.profile.steps)} bước).")


class MacroManagerDialog(QDialog):
    """Dialog to record, manage, replay, and export macros."""

    play_requested = Signal(object)  # MacroProfile
    record_toggled = Signal(bool)

    def __init__(self, data_dir: Path, serial: Optional[str] = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.data_dir = data_dir
        self.serial = serial
        self.macros: dict[str, MacroProfile] = load_all_macros(data_dir)
        self.is_recording = False
        self.recorded_steps: list[MacroStep] = []

        self.setWindowTitle("🎬 Trình quản lý Macro")
        self.resize(520, 420)
        self.setStyleSheet(
            """
            QDialog { background-color: #0f172a; color: #e2e8f0; }
            QListWidget { background-color: #1e293b; color: #f8fafc; border: 1px solid #334155; }
            QPushButton {
                background-color: #1e293b; color: #e2e8f0;
                border: 1px solid #475569; border-radius: 4px; padding: 6px 10px; font-weight: bold;
            }
            QPushButton:hover { background-color: #334155; }
            """
        )

        layout = QVBoxLayout(self)
        top_row = QHBoxLayout()
        top_row.addWidget(QLabel("Độ trễ mặc định (ms):"))
        self.spin_delay = QSpinBox()
        self.spin_delay.setRange(50, 2000)
        self.spin_delay.setValue(250)
        top_row.addWidget(self.spin_delay)
        top_row.addStretch()
        layout.addLayout(top_row)

        self.list_profiles = QListWidget()
        layout.addWidget(self.list_profiles)

        btn_row = QHBoxLayout()
        self.btn_rec = QPushButton("🔴 Bắt đầu Ghi")
        self.btn_rec.clicked.connect(self._toggle_record)
        btn_play = QPushButton("▶ Phát (F8)")
        btn_play.clicked.connect(self._play_selected)
        btn_export = QPushButton("📋 Xuất code Python u2")
        btn_export.clicked.connect(self._export_selected)
        btn_del = QPushButton("🗑 Xóa")
        btn_del.clicked.connect(self._delete_selected)
        btn_row.addWidget(self.btn_rec)
        btn_row.addWidget(btn_play)
        btn_row.addWidget(btn_export)
        btn_row.addWidget(btn_del)
        layout.addLayout(btn_row)

        self._refresh_list()

    def _refresh_list(self) -> None:
        self.list_profiles.clear()
        for name, prof in self.macros.items():
            self.list_profiles.addItem(f"{name} ({len(prof.steps)} bước)")

    def _selected_profile(self) -> Optional[MacroProfile]:
        row = self.list_profiles.currentRow()
        if row < 0:
            return None
        names = list(self.macros.keys())
        return self.macros[names[row]] if row < len(names) else None

    def get_active_profile(self) -> Optional[MacroProfile]:
        selected = self._selected_profile()
        if selected:
            return selected
        if self.macros:
            return next(iter(self.macros.values()))
        return None

    def append_recorded_step(self, action_type: str, x: Optional[int] = None, y: Optional[int] = None, key: Optional[str] = None) -> None:
        if not self.is_recording:
            return
        self.recorded_steps.append(
            MacroStep(
                action_type=action_type,
                x=x,
                y=y,
                key=key,
                delay_ms=self.spin_delay.value(),
            )
        )

    def _toggle_record(self) -> None:
        if not self.is_recording:
            self.is_recording = True
            self.recorded_steps = []
            self.btn_rec.setText("⏹ Dừng & Lưu Macro")
            self.record_toggled.emit(True)
        else:
            self.is_recording = False
            self.btn_rec.setText("🔴 Bắt đầu Ghi")
            self.record_toggled.emit(False)
            if not self.recorded_steps:
                return
            name, ok = QInputDialog.getText(self, "Lưu Macro", "Tên hồ sơ Macro:")
            if ok and name.strip():
                prof = MacroProfile(
                    name=name.strip(),
                    steps=list(self.recorded_steps),
                    created_at=datetime.now().isoformat(timespec="seconds"),
                )
                self.macros[prof.name] = prof
                save_all_macros(self.data_dir, self.macros)
                self._refresh_list()

    def _play_selected(self) -> None:
        prof = self.get_active_profile()
        if prof:
            self.play_requested.emit(prof)

    def _export_selected(self) -> None:
        prof = self.get_active_profile()
        if not prof:
            return
        code = export_u2_script(prof, serial=self.serial)
        QApplication.clipboard().setText(code)
        QMessageBox.information(self, "Đã Copy", f"Đã copy kịch bản Python u2 của '{prof.name}' vào Clipboard!")

    def _delete_selected(self) -> None:
        prof = self._selected_profile()
        if not prof:
            return
        self.macros.pop(prof.name, None)
        save_all_macros(self.data_dir, self.macros)
        self._refresh_list()
