"""XML Flow Watcher thread and Recorder Settings dialog."""

from __future__ import annotations

import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..core.adb import dump_xml_in_memory, extract_window_focus
from ..core.config import get_default_flow_output_dir, save_recorder_settings
from ..core.flow_diff import (
    compute_xml_fingerprint,
    mask_sensitive_xml,
    should_capture_snapshot,
)
from ..core.models import FlowSnapshot, RecorderSettings


class XmlFlowWatcherThread(QThread):
    """Continuously monitors screen transitions and saves XML snapshots in memory."""

    snapshot_captured = Signal(int, str)  # count, activity
    watcher_stopped = Signal(str, int)  # session_dir, count

    def __init__(
        self,
        settings: RecorderSettings,
        serial: Optional[str],
        device_client: Any = None,
        adb_path: str = "adb",
        demo: bool = False,
    ) -> None:
        super().__init__()
        self.settings = settings
        self.serial = serial
        self.device_client = device_client
        self.adb_path = adb_path
        self.demo = demo
        self._running = True
        self._interaction_hint = False

    def notify_interaction(self) -> None:
        self._interaction_hint = True

    def stop(self) -> None:
        self._running = False

    def run(self) -> None:
        base_out = Path(self.settings.output_dir or get_default_flow_output_dir())
        if self.settings.create_session_subfolder:
            session_dir = base_out / f"flow_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        else:
            session_dir = base_out
        session_dir.mkdir(parents=True, exist_ok=True)

        snapshots: list[FlowSnapshot] = []
        prev_focus = ""
        prev_xml = ""

        while self._running and len(snapshots) < self.settings.max_screens:
            if self._interaction_hint and self.settings.trigger_on_interaction:
                self._interaction_hint = False
                time.sleep(self.settings.debounce_ms / 1000.0)

            try:
                curr_focus = "DemoActivity" if self.demo else extract_window_focus(self.serial, self.adb_path)
                if self.demo:
                    from .workers import DEMO_XML
                    curr_xml = DEMO_XML
                else:
                    curr_xml = dump_xml_in_memory(
                        self.serial, device_client=self.device_client, adb_path=self.adb_path
                    )

                if should_capture_snapshot(
                    prev_focus=prev_focus,
                    curr_focus=curr_focus,
                    prev_xml=prev_xml,
                    curr_xml=curr_xml,
                    mode=self.settings.detection_mode,
                    similarity_threshold=self.settings.similarity_threshold,
                ):
                    idx = len(snapshots) + 1
                    xml_to_save = mask_sensitive_xml(curr_xml) if self.settings.mask_sensitive_text else curr_xml
                    file_path = session_dir / f"screen_{idx:03d}.xml"
                    file_path.write_text(xml_to_save, encoding="utf-8")

                    snap = FlowSnapshot(
                        index=idx,
                        activity=curr_focus or "unknown",
                        xml_hash=compute_xml_fingerprint(curr_xml),
                        file_path=str(file_path),
                        timestamp=datetime.now().isoformat(timespec="seconds"),
                    )
                    snapshots.append(snap)
                    prev_focus = curr_focus
                    prev_xml = curr_xml
                    self.snapshot_captured.emit(idx, snap.activity)
            except Exception:
                pass

            time.sleep(self.settings.poll_interval_ms / 1000.0)

        flow_map = {
            "serial": self.serial,
            "count": len(snapshots),
            "snapshots": [s.to_dict() for s in snapshots],
        }
        (session_dir / "flow_map.json").write_text(
            json.dumps(flow_map, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        if self.settings.open_folder_on_stop and hasattr(os, "startfile"):
            try:
                os.startfile(str(session_dir))
            except Exception:
                pass
        self.watcher_stopped.emit(str(session_dir), len(snapshots))


class XmlRecorderSettingsDialog(QDialog):
    """Configuration dialog for XML Flow Watcher."""

    def __init__(self, data_dir: Path, settings: RecorderSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.data_dir = data_dir
        self.settings = settings
        self.setWindowTitle("⚙️ Cài đặt XML Flow Recorder")
        self.resize(480, 360)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        dir_row = QHBoxLayout()
        self.edit_dir = QLineEdit(settings.output_dir)
        btn_browse = QPushButton("📁")
        btn_browse.clicked.connect(self._browse_dir)
        dir_row.addWidget(self.edit_dir, 1)
        dir_row.addWidget(btn_browse)
        form.addRow("Thư mục lưu:", dir_row)

        self.cmb_mode = QComboBox()
        self.cmb_mode.addItems(["hybrid", "xml_hash", "focus"])
        self.cmb_mode.setCurrentText(settings.detection_mode)
        form.addRow("Kỹ thuật nhận diện:", self.cmb_mode)

        self.spin_poll = QSpinBox()
        self.spin_poll.setRange(200, 10000)
        self.spin_poll.setValue(settings.poll_interval_ms)
        form.addRow("Chu kỳ poll (ms):", self.spin_poll)

        self.spin_debounce = QSpinBox()
        self.spin_debounce.setRange(100, 3000)
        self.spin_debounce.setValue(settings.debounce_ms)
        form.addRow("Debounce (ms):", self.spin_debounce)

        self.spin_sim = QSpinBox()
        self.spin_sim.setRange(10, 100)
        self.spin_sim.setValue(int(settings.similarity_threshold * 100))
        form.addRow("Ngưỡng tương đồng (%):", self.spin_sim)

        self.spin_max = QSpinBox()
        self.spin_max.setRange(10, 500)
        self.spin_max.setValue(settings.max_screens)
        form.addRow("Số màn tối đa:", self.spin_max)

        self.chk_subfolder = QCheckBox("Tạo thư mục con theo phiên")
        self.chk_subfolder.setChecked(settings.create_session_subfolder)
        form.addRow(self.chk_subfolder)

        self.chk_mask = QCheckBox("Che text nhạy cảm (password='true')")
        self.chk_mask.setChecked(settings.mask_sensitive_text)
        form.addRow(self.chk_mask)

        self.chk_open = QCheckBox("Tự mở thư mục khi dừng")
        self.chk_open.setChecked(settings.open_folder_on_stop)
        form.addRow(self.chk_open)

        layout.addLayout(form)

        btn_row = QHBoxLayout()
        btn_save = QPushButton("💾 Lưu cài đặt")
        btn_save.clicked.connect(self._save)
        btn_cancel = QPushButton("Hủy")
        btn_cancel.clicked.connect(self.reject)
        btn_row.addStretch()
        btn_row.addWidget(btn_save)
        btn_row.addWidget(btn_cancel)
        layout.addLayout(btn_row)

    def _browse_dir(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Chọn thư mục lưu Flow", self.edit_dir.text())
        if chosen:
            self.edit_dir.setText(chosen)

    def _save(self) -> None:
        self.settings = RecorderSettings(
            output_dir=self.edit_dir.text().strip() or str(get_default_flow_output_dir()),
            create_session_subfolder=self.chk_subfolder.isChecked(),
            poll_interval_ms=self.spin_poll.value(),
            debounce_ms=self.spin_debounce.value(),
            detection_mode=self.cmb_mode.currentText(),
            similarity_threshold=self.spin_sim.value() / 100.0,
            trigger_on_interaction=True,
            max_screens=self.spin_max.value(),
            mask_sensitive_text=self.chk_mask.isChecked(),
            open_folder_on_stop=self.chk_open.isChecked(),
        )
        save_recorder_settings(self.data_dir, self.settings)
        self.accept()
