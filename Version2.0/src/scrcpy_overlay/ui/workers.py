"""Background QThread workers for XML scanning, tapping, and key events."""

from __future__ import annotations

import time
from typing import Any, Optional

from PySide6.QtCore import QThread, Signal

from ..core.adb import dump_xml_in_memory, send_keyevent, send_tap
from ..core.xml_parser import flatten_nodes, parse_hierarchy

DEMO_XML = """<hierarchy rotation="0">
  <node class="android.widget.FrameLayout" bounds="[0,0][1080,2400]">
    <node class="android.widget.TextView" text="Nhập Mật khẩu Bảo mật" bounds="[60,300][980,420]" />
    <node class="android.widget.EditText" resource-id="com.demo:id/payment_password_field" text="••" content-desc="Ô nhập mã PIN" bounds="[130,520][950,670]" focused="true" password="true" />
    <node class="android.view.View" resource-id="com.demo:id/keyboard_number_view" bounds="[60,1100][1020,2100]" text="" content-desc="Bàn phím bảo mật" clickable="true" />
    <node class="android.widget.TextView" resource-id="com.demo:id/key1" text="1" bounds="[180,1200][360,1360]" clickable="true" />
    <node class="android.widget.TextView" resource-id="com.demo:id/key2" text="2" bounds="[450,1200][630,1360]" clickable="true" />
    <node class="android.widget.TextView" resource-id="com.demo:id/key3" text="3" bounds="[720,1200][900,1360]" clickable="true" />
    <node class="android.widget.TextView" resource-id="com.demo:id/delete_button" text="XÓA" bounds="[720,1850][900,2020]" clickable="true" />
  </node>
</hierarchy>"""


class XMLScannerWorker(QThread):
    """Fetch XML hierarchy in memory and parse into UiNode list."""

    scan_success = Signal(list, int, int, str)  # nodes, phone_w, phone_h, raw_xml
    scan_failed = Signal(str)

    def __init__(
        self,
        serial: Optional[str],
        device_client: Any = None,
        adb_path: str = "adb",
        demo: bool = False,
    ) -> None:
        super().__init__()
        self.serial = serial
        self.device_client = device_client
        self.adb_path = adb_path
        self.demo = demo

    def run(self) -> None:
        try:
            if self.demo:
                time.sleep(0.15)
                xml_text = DEMO_XML
                phone_w, phone_h = 1080, 2400
            else:
                if not self.serial and self.device_client is None:
                    self.scan_failed.emit("Chưa kết nối được thiết bị Android qua ADB!")
                    return
                phone_w, phone_h = 1080, 2400
                if self.device_client is not None:
                    try:
                        w, h = self.device_client.window_size()
                        phone_w, phone_h = int(w), int(h)
                    except Exception:
                        pass
                xml_text = dump_xml_in_memory(
                    self.serial,
                    device_client=self.device_client,
                    adb_path=self.adb_path,
                )

            root, parsed_w, parsed_h = parse_hierarchy(
                xml_text, default_width=phone_w, default_height=phone_h
            )
            nodes = flatten_nodes(root, parsed_w, parsed_h)
            self.scan_success.emit(nodes, parsed_w, parsed_h, xml_text)
        except Exception as exc:
            self.scan_failed.emit(f"Lỗi khi quét XML: {exc}")


class TapWorker(QThread):
    """Execute a tap in a background thread so UI stays responsive."""

    finished_msg = Signal(str)

    def __init__(
        self,
        x: int,
        y: int,
        serial: Optional[str],
        device_client: Any = None,
        adb_path: str = "adb",
        demo: bool = False,
    ) -> None:
        super().__init__()
        self.x = x
        self.y = y
        self.serial = serial
        self.device_client = device_client
        self.adb_path = adb_path
        self.demo = demo

    def run(self) -> None:
        if self.demo:
            self.finished_msg.emit(f"[DEMO] Tap ({self.x}, {self.y})")
            return
        try:
            send_tap(self.x, self.y, self.serial, self.device_client, self.adb_path)
            self.finished_msg.emit(f"Tap ({self.x}, {self.y})")
        except Exception as exc:
            self.finished_msg.emit(f"Tap error: {exc}")


class KeyWorker(QThread):
    """Execute a keyevent in a background thread."""

    finished_msg = Signal(str)

    def __init__(
        self,
        keycode: int | str,
        serial: Optional[str],
        device_client: Any = None,
        adb_path: str = "adb",
        demo: bool = False,
    ) -> None:
        super().__init__()
        self.keycode = keycode
        self.serial = serial
        self.device_client = device_client
        self.adb_path = adb_path
        self.demo = demo

    def run(self) -> None:
        if self.demo:
            self.finished_msg.emit(f"[DEMO] Key {self.keycode}")
            return
        try:
            send_keyevent(self.keycode, self.serial, self.device_client, self.adb_path)
            self.finished_msg.emit(f"Key {self.keycode}")
        except Exception as exc:
            self.finished_msg.emit(f"Key error: {exc}")
