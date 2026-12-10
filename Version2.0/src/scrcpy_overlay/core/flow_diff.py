"""XML structural fingerprinting, Jaccard similarity, and sensitive-text masking."""

from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET


def _structural_tokens(xml_text: str) -> list[str]:
    """Extract lightweight structural tokens (class + resource-id + bounds) from XML."""
    tokens: list[str] = []
    try:
        root = ET.fromstring(xml_text.encode("utf-8"))
        for elem in root.iter():
            cls_name = elem.attrib.get("class", "")
            res_id = elem.attrib.get("resource-id", "")
            bounds = elem.attrib.get("bounds", "")
            tokens.append(f"{cls_name}|{res_id}|{bounds}")
    except Exception:
        pass
    return tokens


def compute_xml_fingerprint(xml_text: str) -> str:
    """Compute an MD5 structural hash of an XML hierarchy."""
    tokens = _structural_tokens(xml_text)
    payload = "\n".join(tokens) if tokens else xml_text
    return hashlib.md5(payload.encode("utf-8")).hexdigest()


def compute_jaccard_similarity(xml_a: str, xml_b: str) -> float:
    """Compute Jaccard similarity (0.0 to 1.0) between two XML UI hierarchies."""
    set_a = set(_structural_tokens(xml_a))
    set_b = set(_structural_tokens(xml_b))
    if not set_a and not set_b:
        return 1.0
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / len(set_a | set_b)


def should_capture_snapshot(
    prev_focus: str,
    curr_focus: str,
    prev_xml: str,
    curr_xml: str,
    mode: str = "hybrid",
    similarity_threshold: float = 0.85,
) -> bool:
    """Decide whether a screen transition warrants capturing a new FlowSnapshot."""
    if not prev_xml:
        return bool(curr_xml)

    focus_changed = bool(curr_focus and prev_focus and curr_focus != prev_focus)
    if mode == "focus":
        return focus_changed

    prev_hash = compute_xml_fingerprint(prev_xml)
    curr_hash = compute_xml_fingerprint(curr_xml)
    if prev_hash == curr_hash:
        return False

    similarity = compute_jaccard_similarity(prev_xml, curr_xml)
    xml_changed = similarity < similarity_threshold

    if mode == "xml_hash":
        return xml_changed
    return focus_changed or xml_changed


def mask_sensitive_xml(xml_text: str) -> str:
    """Mask 'text' attribute on nodes marked password='true' before saving to disk."""
    try:
        root = ET.fromstring(xml_text.encode("utf-8"))
        for elem in root.iter():
            if elem.attrib.get("password", "false").lower() == "true" and elem.attrib.get("text"):
                elem.set("text", "***")
        return ET.tostring(root, encoding="unicode")
    except Exception:
        return xml_text
