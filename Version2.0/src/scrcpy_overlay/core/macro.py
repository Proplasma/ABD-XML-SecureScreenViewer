"""Macro profile persistence and Python uiautomator2 script export."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from .config import get_macros_path
from .models import MacroProfile


def load_all_macros(data_dir: Path) -> dict[str, MacroProfile]:
    """Load saved MacroProfiles from macros.json."""
    path = get_macros_path(data_dir)
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return {}
        return {
            name: MacroProfile.from_dict(name, payload)
            for name, payload in raw.items()
            if isinstance(payload, dict)
        }
    except Exception:
        return {}


def save_all_macros(data_dir: Path, macros: dict[str, MacroProfile]) -> Path:
    """Persist MacroProfiles to macros.json."""
    data_dir.mkdir(parents=True, exist_ok=True)
    path = get_macros_path(data_dir)
    serialized = {name: profile.to_dict() for name, profile in macros.items()}
    path.write_text(json.dumps(serialized, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def export_u2_script(profile: MacroProfile, serial: Optional[str] = None) -> str:
    """Generate a standalone Python uiautomator2 automation script from a MacroProfile."""
    connect_arg = f'"{serial}"' if serial else ""
    lines = [
        f"# UIAUTOMATOR2 SCRIPT - MACRO: {profile.name}",
        "import time",
        "import uiautomator2 as u2",
        "",
        f"d = u2.connect({connect_arg})",
        "",
    ]
    for idx, step in enumerate(profile.steps, start=1):
        if step.action_type == "tap" and step.x is not None and step.y is not None:
            lines.append(f"d.click({step.x}, {step.y})  # Step {idx}")
        elif step.action_type == "key" and step.key:
            lines.append(f'd.press("{step.key}")  # Step {idx}')
        delay_s = max(0.05, step.delay_ms / 1000.0)
        lines.append(f"time.sleep({delay_s:.2f})")
    return "\n".join(lines) + "\n"
