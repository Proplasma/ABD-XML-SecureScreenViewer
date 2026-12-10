"""Coordinate transformation (device <-> overlay) and Word-style grid calculations."""

from __future__ import annotations

from .models import Bounds


def device_to_overlay(
    dx: int,
    dy: int,
    phone_w: int,
    phone_h: int,
    overlay_w: int,
    overlay_h: int,
) -> tuple[int, int]:
    """Map Android device pixel coordinates to overlay logical coordinates."""
    if phone_w <= 0 or phone_h <= 0:
        return dx, dy
    ox = round(dx * overlay_w / phone_w)
    oy = round(dy * overlay_h / phone_h)
    return ox, oy


def overlay_to_device(
    ox: int,
    oy: int,
    phone_w: int,
    phone_h: int,
    overlay_w: int,
    overlay_h: int,
) -> tuple[int, int]:
    """Map overlay logical coordinates to Android device pixel coordinates."""
    if overlay_w <= 0 or overlay_h <= 0:
        return ox, oy
    dx = round(ox * phone_w / overlay_w)
    dy = round(oy * phone_h / overlay_h)
    return dx, dy


def compute_grid_cells(
    bounds: Bounds,
    rows: int,
    cols: int,
) -> list[tuple[int, int, Bounds]]:
    """Split a Bounds rectangle into (row, col, cell_bounds) cells."""
    if rows <= 0 or cols <= 0:
        raise ValueError("rows and cols must be >= 1")
    cells: list[tuple[int, int, Bounds]] = []
    cell_w = bounds.width / cols
    cell_h = bounds.height / rows
    for r in range(rows):
        for c in range(cols):
            x1 = round(bounds.x1 + c * cell_w)
            y1 = round(bounds.y1 + r * cell_h)
            x2 = round(bounds.x1 + (c + 1) * cell_w)
            y2 = round(bounds.y1 + (r + 1) * cell_h)
            cells.append((r, c, Bounds(x1=x1, y1=y1, x2=x2, y2=y2)))
    return cells


def default_4x3_key_map() -> dict[str, tuple[int, int]]:
    """Standard phone keypad mapping for a 4-row x 3-column grid."""
    return {
        "1": (0, 0),
        "2": (0, 1),
        "3": (0, 2),
        "4": (1, 0),
        "5": (1, 1),
        "6": (1, 2),
        "7": (2, 0),
        "8": (2, 1),
        "9": (2, 2),
        "0": (3, 1),
        "Backspace": (3, 2),
    }
