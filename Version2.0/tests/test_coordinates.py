"""Unit tests for coordinate mapping and Word-style grid calculations."""

from scrcpy_overlay.core.coordinates import (
    compute_grid_cells,
    default_4x3_key_map,
    device_to_overlay,
    overlay_to_device,
)
from scrcpy_overlay.core.models import Bounds


def test_device_overlay_roundtrip():
    ox, oy = device_to_overlay(540, 1200, 1080, 2400, 405, 900)
    assert (ox, oy) == (202, 450)
    dx, dy = overlay_to_device(ox, oy, 1080, 2400, 405, 900)
    assert abs(dx - 540) <= 2
    assert abs(dy - 1200) <= 2


def test_compute_grid_cells_4x3():
    bounds = Bounds(0, 0, 300, 400)
    cells = compute_grid_cells(bounds, rows=4, cols=3)
    assert len(cells) == 12
    r0c0 = cells[0][2]
    assert (r0c0.x1, r0c0.y1, r0c0.x2, r0c0.y2) == (0, 0, 100, 100)
    kmap = default_4x3_key_map()
    assert kmap["1"] == (0, 0)
    assert kmap["0"] == (3, 1)
    assert kmap["Backspace"] == (3, 2)
