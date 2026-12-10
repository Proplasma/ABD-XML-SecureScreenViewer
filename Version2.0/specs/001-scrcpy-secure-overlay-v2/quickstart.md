# Quickstart Validation Guide: ScrcpySecureOverlay v2.0

## Prerequisites
- Python 3.11+ on Windows 10/11
- `PySide6` and `uiautomator2` installed
- `pytest` installed for automated verification

## Run Automated Unit Tests (No Device Required)
```powershell
cd d:\Super-Tool\ADB-XML\Version2.0
pytest -v
```
Expected: All core tests (XML DOM parsing, XPath generation, coordinate & grid mapping, ADB command isolation, macro serialization, flow diffing & masking) pass with 0 failures.

## Launch Application
```powershell
cd d:\Super-Tool\ADB-XML\Version2.0
python -m scrcpy_overlay
```

## Launch in Demo / Mock Window Mode (No Physical Phone Required)
```powershell
cd d:\Super-Tool\ADB-XML\Version2.0
python -m scrcpy_overlay --demo
```
Expected: Mock QtScrcpy window and ExternalControlDock appear; pressing `F5` / `Scan XML` renders interactive bounding boxes; `F9` draws `#Container01` and opens the 4x3 grid picker.
