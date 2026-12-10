"""ADB discovery, strict device isolation, and zero-temp in-memory XML retrieval."""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

GLOBAL_ADB_SUBCOMMANDS = frozenset(
    {
        "devices",
        "version",
        "start-server",
        "kill-server",
        "connect",
        "disconnect",
        "pair",
        "help",
    }
)


def _creation_flags() -> int:
    return subprocess.CREATE_NO_WINDOW if sys.platform.startswith("win") else 0


def discover_adb_binary(custom_path: Optional[str] = None) -> Optional[str]:
    """
    Locate a real adb.exe binary (never .bat/.cmd wrappers like system32/adb.BAT)
    and prepend its folder to PATH so uiautomator2 uses the same binary.
    """
    exe_name = "adb.exe" if sys.platform.startswith("win") else "adb"

    def _accept(candidate: Path) -> Optional[str]:
        if candidate.is_file() and candidate.name.lower() == exe_name:
            adb_dir = str(candidate.parent)
            cur_path = os.environ.get("PATH", "")
            if adb_dir not in cur_path.split(os.pathsep):
                os.environ["PATH"] = adb_dir + os.pathsep + cur_path
            return str(candidate)
        return None

    if custom_path:
        hit = _accept(Path(custom_path))
        if hit:
            return hit

    env_adb = os.environ.get("SCRCPY_ADB_PATH", "").strip()
    if env_adb:
        hit = _accept(Path(env_adb))
        if hit:
            return hit

    # Check local workspace, parent folders, and bundled QtScrcpy directories
    roots = [Path.cwd(), Path.cwd().parent, Path(__file__).resolve().parents[3]]
    candidates: list[Path] = []
    for root in roots:
        candidates.append(root / exe_name)
        for qt_dir in sorted(root.glob("QtScrcpy*"), reverse=True):
            candidates.append(qt_dir / exe_name)

    # Check PATH explicitly for adb.exe (skipping .bat/.cmd wrappers)
    for p in os.environ.get("PATH", "").split(os.pathsep):
        if p.strip():
            candidates.append(Path(p.strip()) / exe_name)

    # Common fallback locations on Windows
    if sys.platform.startswith("win"):
        for fallback in (
            Path(r"C:\Super App\ADBC\adb-tools-combine\adb.exe"),
            Path(r"C:\Super App\QtScrcpy-win-x64-v3.3.3\adb.exe"),
            Path(r"D:\anti-gravity-cli\StickyQtscrcpyXMLReader\QtScrcpy-win-x64-v4.2.1\adb.exe"),
        ):
            candidates.append(fallback)

    for cand in candidates:
        hit = _accept(cand)
        if hit:
            return hit

    if not sys.platform.startswith("win"):
        return shutil.which("adb")
    return None


def list_connected_serials(adb_path: Optional[str] = None, timeout: float = 3.0) -> list[str]:
    """Return serials of connected online Android devices."""
    adb_bin = adb_path or discover_adb_binary() or "adb"
    try:
        res = subprocess.run(
            [adb_bin, "devices"],
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=_creation_flags(),
        )
        serials: list[str] = []
        for line in res.stdout.strip().splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 2 and parts[1] == "device":
                serials.append(parts[0])
        return serials
    except Exception:
        return []


def normalize_adb_command(
    raw_cmd: str,
    serial: Optional[str],
    adb_path: str = "adb",
) -> list[str]:
    """
    Normalize a user-entered ADB command and enforce -s <serial> isolation
    for all device-scoped subcommands.
    """
    raw = raw_cmd.strip()
    if not raw:
        return [adb_path]

    try:
        tokens = shlex.split(raw, posix=False)
    except ValueError:
        tokens = raw.split()

    # Strip quotes if shlex(posix=False) kept surrounding quotes
    cleaned: list[str] = []
    for tok in tokens:
        if len(tok) >= 2 and tok[0] == tok[-1] and tok[0] in ('"', "'"):
            cleaned.append(tok[1:-1])
        else:
            cleaned.append(tok)

    if cleaned and os.path.basename(cleaned[0]).lower() in ("adb", "adb.exe"):
        cleaned = cleaned[1:]

    # Strip any existing -s <target> flags so user cannot accidentally target another device
    filtered: list[str] = []
    skip_next = False
    for tok in cleaned:
        if skip_next:
            skip_next = False
            continue
        if tok == "-s":
            skip_next = True
            continue
        if tok.startswith("-s") and len(tok) > 2:
            continue
        filtered.append(tok)

    if not filtered:
        return [adb_path]

    subcmd = filtered[0].lower()
    if serial and subcmd not in GLOBAL_ADB_SUBCOMMANDS:
        return [adb_path, "-s", serial, *filtered]

    return [adb_path, *filtered]


def extract_window_focus(serial: Optional[str], adb_path: str = "adb") -> str:
    """Query current focused Android window/activity cleanly via dumpsys."""
    cmd = normalize_adb_command("shell dumpsys window windows", serial, adb_path)
    try:
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=3.0,
            creationflags=_creation_flags(),
        )
        for line in res.stdout.splitlines():
            if "mCurrentFocus" in line or "mFocusedApp" in line:
                m = re.search(r"([a-zA-Z0-9_.]+/[a-zA-Z0-9_.$]+)", line)
                if m:
                    return m.group(1)
    except Exception:
        pass
    return ""


def dump_xml_in_memory(
    serial: Optional[str],
    device_client: Any = None,
    adb_path: str = "adb",
    timeout: float = 8.0,
) -> str:
    """
    Retrieve Android UI hierarchy directly in memory without writing temporary
    files to /sdcard/. Prefers uiautomator2 client, falls back to adb exec-out.
    """
    if device_client is not None:
        xml_text = device_client.dump_hierarchy()
        if xml_text and "<hierarchy" in xml_text:
            return xml_text

    cmd = normalize_adb_command("exec-out uiautomator dump /dev/tty", serial, adb_path)
    res = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        creationflags=_creation_flags(),
    )
    out = res.stdout or ""
    idx = out.find("<?xml")
    if idx == -1:
        idx = out.find("<hierarchy")
    if idx != -1:
        end_idx = out.rfind("</hierarchy>")
        if end_idx != -1:
            return out[idx : end_idx + len("</hierarchy>")]
        return out[idx:]
    raise RuntimeError(res.stderr.strip() or "Failed to retrieve XML hierarchy in memory")


def send_tap(
    x: int,
    y: int,
    serial: Optional[str],
    device_client: Any = None,
    adb_path: str = "adb",
) -> None:
    """Send a tap at device coordinates (x, y)."""
    if device_client is not None:
        device_client.click(int(x), int(y))
        return
    cmd = normalize_adb_command(f"shell input tap {int(x)} {int(y)}", serial, adb_path)
    subprocess.run(cmd, capture_output=True, timeout=5, creationflags=_creation_flags())


def send_keyevent(
    keycode: int | str,
    serial: Optional[str],
    device_client: Any = None,
    adb_path: str = "adb",
) -> None:
    """Send an Android keyevent."""
    if device_client is not None and isinstance(keycode, str) and not keycode.isdigit():
        device_client.press(keycode)
        return
    cmd = normalize_adb_command(f"shell input keyevent {keycode}", serial, adb_path)
    subprocess.run(cmd, capture_output=True, timeout=5, creationflags=_creation_flags())
