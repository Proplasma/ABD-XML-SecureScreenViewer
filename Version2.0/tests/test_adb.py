"""Unit tests for ADB command isolation and in-memory XML retrieval."""

from pathlib import Path

from scrcpy_overlay.core.adb import discover_adb_binary, dump_xml_in_memory, normalize_adb_command


def test_discover_adb_ignores_bat_wrapper(tmp_path: Path, monkeypatch):
    bat_dir = tmp_path / "sys32"
    bat_dir.mkdir()
    (bat_dir / "adb.BAT").write_text("@echo off\ncmd /k\n", encoding="utf-8")

    real_dir = tmp_path / "real_adb"
    real_dir.mkdir()
    real_exe = real_dir / "adb.exe"
    real_exe.write_bytes(b"MZ")

    monkeypatch.setenv("PATH", f"{bat_dir};{real_dir}")
    monkeypatch.delenv("SCRCPY_ADB_PATH", raising=False)
    monkeypatch.chdir(tmp_path)

    found = discover_adb_binary()
    assert found is not None
    assert found.lower().endswith("adb.exe")


def test_normalize_injects_serial_for_shell_commands():
    cmd = normalize_adb_command("shell input keyevent 3", "R3CT104B80P", adb_path="adb.exe")
    assert cmd == ["adb.exe", "-s", "R3CT104B80P", "shell", "input", "keyevent", "3"]


def test_normalize_strips_adb_prefix_and_other_serial():
    cmd = normalize_adb_command("adb -s OTHER_PHONE shell getprop", "R3CT104B80P", adb_path="adb")
    assert cmd == ["adb", "-s", "R3CT104B80P", "shell", "getprop"]


def test_normalize_preserves_global_subcommands():
    cmd = normalize_adb_command("adb devices", "R3CT104B80P", adb_path="adb")
    assert cmd == ["adb", "devices"]


def test_dump_xml_in_memory_uses_u2_client_first():
    class FakeClient:
        def dump_hierarchy(self):
            return '<hierarchy rotation="0"><node text="OK" bounds="[0,0][100,100]" /></hierarchy>'

    xml = dump_xml_in_memory("R3CT104B80P", device_client=FakeClient())
    assert "<hierarchy" in xml
    assert 'text="OK"' in xml
