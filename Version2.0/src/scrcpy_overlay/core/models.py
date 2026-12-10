"""Core domain data models for ScrcpySecureOverlay v2.0."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class FilterMode(str, Enum):
    """Element visibility filter modes for the overlay."""

    ALL = "all"
    CLICKABLE = "clickable"
    INPUT = "input"
    HAS_TEXT = "has_text"
    KEYBOARD = "keyboard"


@dataclass(frozen=True)
class Bounds:
    """Device-space bounding rectangle [x1, y1][x2, y2]."""

    x1: int
    y1: int
    x2: int
    y2: int

    @property
    def width(self) -> int:
        return max(0, self.x2 - self.x1)

    @property
    def height(self) -> int:
        return max(0, self.y2 - self.y1)

    @property
    def area(self) -> int:
        return self.width * self.height

    @property
    def center_x(self) -> int:
        return (self.x1 + self.x2) // 2

    @property
    def center_y(self) -> int:
        return (self.y1 + self.y2) // 2

    def contains(self, x: int, y: int) -> bool:
        return self.x1 <= x <= self.x2 and self.y1 <= y <= self.y2


@dataclass
class GridConfig:
    """Word-style R x C grid overlay attached to a node or custom container."""

    rows: int = 4
    cols: int = 3
    key_map: dict[str, tuple[int, int]] = field(default_factory=dict)


@dataclass
class UiNode:
    """Tree node representing an Android UI hierarchy element."""

    node_id: str
    bounds: Bounds
    class_name: str = ""
    resource_id: str = ""
    short_id: str = ""
    text: str = ""
    content_desc: str = ""
    package: str = ""
    clickable: bool = False
    focused: bool = False
    password: bool = False
    is_input: bool = False
    label: str = ""
    sibling_index: int = 1
    parent: Optional[UiNode] = field(default=None, repr=False, compare=False)
    children: list[UiNode] = field(default_factory=list, repr=False, compare=False)
    grid: Optional[GridConfig] = None
    is_custom: bool = False

    def to_dict(self) -> dict:
        """Return a serializable dictionary representation for UI/inspection."""
        return {
            "node_id": self.node_id,
            "x1": self.bounds.x1,
            "y1": self.bounds.y1,
            "x2": self.bounds.x2,
            "y2": self.bounds.y2,
            "width": self.bounds.width,
            "height": self.bounds.height,
            "area": self.bounds.area,
            "center_x": self.bounds.center_x,
            "center_y": self.bounds.center_y,
            "class": self.class_name,
            "res_id": self.resource_id,
            "short_id": self.short_id,
            "text": self.text,
            "desc": self.content_desc,
            "package": self.package,
            "clickable": self.clickable,
            "focused": self.focused,
            "password": self.password,
            "is_input": self.is_input,
            "label": self.label,
            "sibling_index": self.sibling_index,
            "is_custom": self.is_custom,
        }


@dataclass
class CustomContainer:
    """User-drawn rectangular region (#Container01, etc.) persisted across rescans."""

    name: str
    bounds: Bounds
    grid: Optional[GridConfig] = None
    is_custom: bool = True

    def to_ui_node(self) -> UiNode:
        """Adapt CustomContainer to UiNode for unified overlay rendering & picking."""
        return UiNode(
            node_id=f"custom:{self.name}",
            bounds=self.bounds,
            class_name="CustomContainer",
            resource_id="",
            short_id=self.name,
            text="",
            content_desc=self.name,
            clickable=True,
            label=f"✏️ {self.name}",
            grid=self.grid,
            is_custom=True,
        )


@dataclass
class MacroStep:
    """Single recorded tap or key step in a MacroProfile."""

    action_type: str  # "tap" | "key"
    x: Optional[int] = None
    y: Optional[int] = None
    key: Optional[str] = None
    delay_ms: int = 250

    def to_dict(self) -> dict:
        return {
            "action_type": self.action_type,
            "x": self.x,
            "y": self.y,
            "key": self.key,
            "delay_ms": self.delay_ms,
        }

    @classmethod
    def from_dict(cls, data: dict) -> MacroStep:
        return cls(
            action_type=str(data.get("action_type", "tap")),
            x=data.get("x"),
            y=data.get("y"),
            key=data.get("key"),
            delay_ms=max(50, min(5000, int(data.get("delay_ms", 250)))),
        )


@dataclass
class MacroProfile:
    """Named sequence of MacroSteps."""

    name: str
    steps: list[MacroStep] = field(default_factory=list)
    created_at: str = ""

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "created_at": self.created_at,
            "steps": [s.to_dict() for s in self.steps],
        }

    @classmethod
    def from_dict(cls, name: str, data: dict) -> MacroProfile:
        steps = [MacroStep.from_dict(s) for s in data.get("steps", [])]
        return cls(
            name=name,
            steps=steps,
            created_at=str(data.get("created_at", "")),
        )


@dataclass
class RecorderSettings:
    """Configuration for the XML Flow Watcher."""

    output_dir: str = ""
    create_session_subfolder: bool = True
    poll_interval_ms: int = 1000
    debounce_ms: int = 400
    detection_mode: str = "hybrid"  # "focus" | "xml_hash" | "hybrid"
    similarity_threshold: float = 0.85
    trigger_on_interaction: bool = True
    max_screens: int = 200
    mask_sensitive_text: bool = True
    open_folder_on_stop: bool = True

    def to_dict(self) -> dict:
        return {
            "output_dir": self.output_dir,
            "create_session_subfolder": self.create_session_subfolder,
            "poll_interval_ms": self.poll_interval_ms,
            "debounce_ms": self.debounce_ms,
            "detection_mode": self.detection_mode,
            "similarity_threshold": self.similarity_threshold,
            "trigger_on_interaction": self.trigger_on_interaction,
            "max_screens": self.max_screens,
            "mask_sensitive_text": self.mask_sensitive_text,
            "open_folder_on_stop": self.open_folder_on_stop,
        }

    @classmethod
    def from_dict(cls, data: dict, default_output_dir: str = "") -> RecorderSettings:
        return cls(
            output_dir=str(data.get("output_dir") or default_output_dir),
            create_session_subfolder=bool(data.get("create_session_subfolder", True)),
            poll_interval_ms=max(200, min(10000, int(data.get("poll_interval_ms", 1000)))),
            debounce_ms=max(100, min(3000, int(data.get("debounce_ms", 400)))),
            detection_mode=str(data.get("detection_mode", "hybrid")),
            similarity_threshold=max(0.1, min(1.0, float(data.get("similarity_threshold", 0.85)))),
            trigger_on_interaction=bool(data.get("trigger_on_interaction", True)),
            max_screens=max(10, min(500, int(data.get("max_screens", 200)))),
            mask_sensitive_text=bool(data.get("mask_sensitive_text", True)),
            open_folder_on_stop=bool(data.get("open_folder_on_stop", True)),
        )


@dataclass
class FlowSnapshot:
    """Metadata for a single captured screen in an XML Flow session."""

    index: int
    activity: str
    xml_hash: str
    file_path: str
    timestamp: str

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "activity": self.activity,
            "xml_hash": self.xml_hash,
            "file_path": self.file_path,
            "timestamp": self.timestamp,
        }
