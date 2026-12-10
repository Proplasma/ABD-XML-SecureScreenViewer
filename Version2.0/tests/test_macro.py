"""Unit tests for Macro persistence and uiautomator2 export."""

from pathlib import Path

from scrcpy_overlay.core.macro import export_u2_script, load_all_macros, save_all_macros
from scrcpy_overlay.core.models import MacroProfile, MacroStep


def test_macro_save_load_and_export(tmp_path: Path):
    profile = MacroProfile(
        name="PIN_1234",
        created_at="2026-12-11T04:00:00",
        steps=[
            MacroStep(action_type="tap", x=200, y=1300, delay_ms=150),
            MacroStep(action_type="key", key="enter", delay_ms=200),
        ],
    )
    save_all_macros(tmp_path, {"PIN_1234": profile})
    loaded = load_all_macros(tmp_path)
    assert "PIN_1234" in loaded
    assert len(loaded["PIN_1234"].steps) == 2

    script = export_u2_script(loaded["PIN_1234"], serial="R3CT104B80P")
    assert 'u2.connect("R3CT104B80P")' in script
    assert "d.click(200, 1300)" in script
    assert 'd.press("enter")' in script
