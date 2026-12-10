"""Application configuration & standard user-data path resolution."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from .models import RecorderSettings

APP_DIR_NAME = "ScrcpySecureOverlay"
ENV_HOME_KEY = "SCRCPY_OVERLAY_HOME"


def get_app_data_dir(portable: bool = False, base_dir: Optional[Path] = None) -> Path:
    """Resolve the configuration/data directory without hardcoded personal paths."""
    env_home = os.environ.get(ENV_HOME_KEY, "").strip()
    if env_home:
        path = Path(env_home)
    elif portable:
        path = (base_dir or Path.cwd()) / ".scrcpy_overlay_data"
    else:
        appdata = os.environ.get("APPDATA", "").strip()
        if appdata:
            path = Path(appdata) / APP_DIR_NAME
        else:
            path = Path.home() / f".{APP_DIR_NAME.lower()}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_default_xml_export_dir() -> Path:
    """Return default directory for manual XML exports."""
    return Path.home() / "Downloads" / "XMlExtracted"


def get_default_flow_output_dir() -> Path:
    """Return default directory for XML Flow Watcher recordings."""
    return Path.home() / "Downloads" / "XML_Flows"


def get_macros_path(data_dir: Path) -> Path:
    return data_dir / "macros.json"


def get_recorder_settings_path(data_dir: Path) -> Path:
    return data_dir / "recorder_settings.json"


def load_recorder_settings(data_dir: Path) -> RecorderSettings:
    """Load recorder settings from JSON, falling back to safe defaults."""
    settings_path = get_recorder_settings_path(data_dir)
    default_out = str(get_default_flow_output_dir())
    if not settings_path.is_file():
        return RecorderSettings(output_dir=default_out)
    try:
        raw = json.loads(settings_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            return RecorderSettings.from_dict(raw, default_output_dir=default_out)
    except Exception:
        pass
    return RecorderSettings(output_dir=default_out)


def save_recorder_settings(data_dir: Path, settings: RecorderSettings) -> Path:
    """Persist recorder settings as UTF-8 JSON."""
    data_dir.mkdir(parents=True, exist_ok=True)
    settings_path = get_recorder_settings_path(data_dir)
    settings_path.write_text(
        json.dumps(settings.to_dict(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return settings_path
