"""Unit tests for config path resolution and recorder settings persistence."""

from pathlib import Path

from scrcpy_overlay.core.config import (
    ENV_HOME_KEY,
    get_app_data_dir,
    load_recorder_settings,
    save_recorder_settings,
)
from scrcpy_overlay.core.models import RecorderSettings


def test_portable_config_dir(tmp_path: Path, monkeypatch):
    monkeypatch.delenv(ENV_HOME_KEY, raising=False)
    data_dir = get_app_data_dir(portable=True, base_dir=tmp_path)
    assert data_dir == tmp_path / ".scrcpy_overlay_data"
    assert data_dir.is_dir()


def test_env_override_config_dir(tmp_path: Path, monkeypatch):
    custom = tmp_path / "custom_home"
    monkeypatch.setenv(ENV_HOME_KEY, str(custom))
    data_dir = get_app_data_dir()
    assert data_dir == custom
    assert data_dir.is_dir()


def test_recorder_settings_roundtrip(tmp_path: Path):
    settings = RecorderSettings(
        output_dir=str(tmp_path / "flows"),
        poll_interval_ms=750,
        similarity_threshold=0.90,
        mask_sensitive_text=False,
    )
    save_recorder_settings(tmp_path, settings)
    loaded = load_recorder_settings(tmp_path)
    assert loaded.poll_interval_ms == 750
    assert loaded.similarity_threshold == 0.90
    assert loaded.mask_sensitive_text is False
