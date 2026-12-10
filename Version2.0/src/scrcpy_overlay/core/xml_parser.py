"""Tree-preserving XML UI hierarchy parser, filter, and selector generator."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Iterable, Optional

from .models import Bounds, FilterMode, UiNode

_BOUNDS_RE = re.compile(r"^\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]$")

_INPUT_CLASS_HINTS = ("edittext", "textinput", "autocomplete")
_INPUT_ID_HINTS = ("pin", "password", "edt", "edit", "input", "search", "otp")
_KEYBOARD_KEYWORDS = (
    "keyboard",
    "keypad",
    "pin",
    "number",
    "num",
    "pass",
    "digit",
    "dialpad",
    "softinput",
    "input_view",
    "bàn phím",
    "ban phim",
    "secure",
)


def parse_bounds(bounds_str: str) -> Optional[Bounds]:
    """Parse Android '[x1,y1][x2,y2]' bounds string into Bounds."""
    if not bounds_str:
        return None
    m = _BOUNDS_RE.match(bounds_str.strip())
    if m:
        x1, y1, x2, y2 = (int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)))
    else:
        nums = re.findall(r"-?\d+", bounds_str)
        if len(nums) < 4:
            return None
        x1, y1, x2, y2 = (int(nums[0]), int(nums[1]), int(nums[2]), int(nums[3]))

    if x2 <= x1 or y2 <= y1:
        return None
    return Bounds(x1=x1, y1=y1, x2=x2, y2=y2)


def _infer_is_input(cls_name: str, res_id: str, focused: bool, is_password: bool) -> bool:
    cls_lower = cls_name.lower()
    id_lower = res_id.lower()
    return (
        any(h in cls_lower for h in _INPUT_CLASS_HINTS)
        or is_password
        or focused
        or any(h in id_lower for h in _INPUT_ID_HINTS)
    )


def parse_hierarchy(
    xml_text: str,
    default_width: int = 1080,
    default_height: int = 2400,
) -> tuple[UiNode, int, int]:
    """
    Parse Android UIAutomator XML into a parent-linked UiNode tree.
    Returns (root_node, phone_width, phone_height).
    """
    root_elem = ET.fromstring(xml_text.encode("utf-8"))

    max_w, max_h = 0, 0
    for elem in root_elem.iter():
        b = parse_bounds(elem.attrib.get("bounds", ""))
        if b and b.x1 == 0 and b.y1 == 0:
            max_w = max(max_w, b.x2)
            max_h = max(max_h, b.y2)

    phone_w = max_w if max_w > 100 else default_width
    phone_h = max_h if max_h > 100 else default_height

    def build_node(
        elem: ET.Element,
        parent: Optional[UiNode],
        path: str,
        sibling_index: int,
    ) -> UiNode:
        attrib = elem.attrib
        bounds = parse_bounds(attrib.get("bounds", "")) or Bounds(0, 0, phone_w, phone_h)
        cls_name = attrib.get("class", "").strip()
        res_id = attrib.get("resource-id", "").strip()
        text = attrib.get("text", "").strip()
        desc = attrib.get("content-desc", "").strip()
        package = attrib.get("package", "").strip()
        clickable = attrib.get("clickable", "false").lower() == "true"
        focused = attrib.get("focused", "false").lower() == "true"
        is_password = attrib.get("password", "false").lower() == "true"
        is_input = _infer_is_input(cls_name, res_id, focused, is_password)
        short_id = res_id.split("/")[-1] if "/" in res_id else res_id
        label = text or desc or short_id or (cls_name.split(".")[-1] if cls_name else elem.tag)

        node = UiNode(
            node_id=path,
            bounds=bounds,
            class_name=cls_name,
            resource_id=res_id,
            short_id=short_id,
            text=text,
            content_desc=desc,
            package=package,
            clickable=clickable,
            focused=focused,
            password=is_password,
            is_input=is_input,
            label=label,
            sibling_index=sibling_index,
            parent=parent,
        )

        # Count siblings by class_name so XPath indices are deterministic
        class_counts: dict[str, int] = {}
        for idx, child_elem in enumerate(list(elem)):
            child_cls = child_elem.attrib.get("class", "").strip() or child_elem.tag
            class_counts[child_cls] = class_counts.get(child_cls, 0) + 1
            child_node = build_node(
                child_elem,
                parent=node,
                path=f"{path}/{idx}",
                sibling_index=class_counts[child_cls],
            )
            node.children.append(child_node)

        return node

    root_node = build_node(root_elem, parent=None, path="0", sibling_index=1)
    return root_node, phone_w, phone_h


def flatten_nodes(
    root: UiNode,
    phone_w: int,
    phone_h: int,
    include_empty_containers: bool = False,
) -> list[UiNode]:
    """Flatten UiNode tree into displayable elements."""
    result: list[UiNode] = []

    def walk(node: UiNode) -> None:
        if node.parent is not None:  # skip synthetic <hierarchy> root
            b = node.bounds
            if b.width > 0 and b.height > 0:
                is_full_screen = b.width >= phone_w and b.height >= phone_h
                has_meaning = bool(
                    node.clickable
                    or node.text
                    or node.content_desc
                    or node.resource_id
                    or node.is_input
                )
                if include_empty_containers or (has_meaning and not (is_full_screen and not node.text and not node.content_desc)):
                    result.append(node)
        for child in node.children:
            walk(child)

    walk(root)
    return result


def filter_nodes(
    nodes: Iterable[UiNode],
    mode: FilterMode,
    phone_w: int = 1080,
    phone_h: int = 2400,
) -> list[UiNode]:
    """Filter UiNodes by FilterMode while always keeping custom containers."""
    node_list = list(nodes)
    if mode == FilterMode.ALL:
        return node_list
    if mode == FilterMode.KEYBOARD:
        return detect_keyboard_candidates(node_list, phone_w, phone_h)

    filtered: list[UiNode] = []
    for n in node_list:
        if n.is_custom or n.grid is not None:
            filtered.append(n)
        elif mode == FilterMode.CLICKABLE and n.clickable:
            filtered.append(n)
        elif mode == FilterMode.INPUT and n.is_input:
            filtered.append(n)
        elif mode == FilterMode.HAS_TEXT and (n.text or n.content_desc):
            filtered.append(n)
    return filtered


def detect_keyboard_candidates(
    nodes: Iterable[UiNode],
    phone_w: int,
    phone_h: int,
) -> list[UiNode]:
    """Score and return likely virtual keypad/PIN-pad regions sorted by score desc."""
    scored: list[tuple[UiNode, int]] = []
    for node in nodes:
        if node.is_custom:
            scored.append((node, 100))
            continue
        if node.grid is not None:
            scored.append((node, 90))
            continue

        score = 0
        blob = f"{node.resource_id} {node.content_desc} {node.label} {node.class_name}".lower()
        for kw in _KEYBOARD_KEYWORDS:
            if kw in blob:
                score += 30

        is_lower_half = node.bounds.y1 >= phone_h * 0.38
        has_good_width = node.bounds.width >= phone_w * 0.50
        has_good_height = node.bounds.height >= phone_h * 0.18
        if is_lower_half and has_good_width and has_good_height:
            score += 40

        if score >= 40:
            scored.append((node, score))

    scored.sort(key=lambda item: item[1], reverse=True)
    return [item[0] for item in scored]


def _escape_xpath_literal(val: str) -> str:
    if '"' not in val:
        return f'"{val}"'
    if "'" not in val:
        return f"'{val}'"
    parts = val.split('"')
    return "concat(" + ', \'"\', '.join(f'"{p}"' for p in parts) + ")"


def generate_u2_selector(node: UiNode) -> str:
    """Generate a Python uiautomator2 selector expression for a UiNode."""
    if node.resource_id:
        return f'd(resourceId="{node.resource_id}")'
    if node.text:
        return f'd(text="{node.text}")'
    if node.content_desc:
        return f'd(description="{node.content_desc}")'
    if node.class_name:
        return f'd(className="{node.class_name}")'
    return f"d.click({node.bounds.center_x}, {node.bounds.center_y})"


def generate_xpath(node: UiNode) -> str:
    """
    Generate an accurate XPath for a UiNode, using sibling indexing when
    siblings share the same class_name.
    """
    if node.resource_id:
        return f'//{node.class_name or "*"}[@resource-id={_escape_xpath_literal(node.resource_id)}]'
    if node.text:
        return f'//{node.class_name or "*"}[@text={_escape_xpath_literal(node.text)}]'
    if node.content_desc:
        return f'//{node.class_name or "*"}[@content-desc={_escape_xpath_literal(node.content_desc)}]'

    segments: list[str] = []
    curr: Optional[UiNode] = node
    while curr is not None and curr.parent is not None:
        tag = curr.class_name or "node"
        same_class_siblings = [
            c for c in curr.parent.children if (c.class_name or "node") == tag
        ]
        if len(same_class_siblings) > 1:
            segments.append(f"{tag}[{curr.sibling_index}]")
        else:
            segments.append(tag)
        curr = curr.parent
    segments.reverse()
    return "//" + "/".join(segments) if segments else "//*"
