"""Unit tests for XML Flow diffing, Jaccard similarity, and sensitive masking."""

from scrcpy_overlay.core.flow_diff import (
    compute_jaccard_similarity,
    compute_xml_fingerprint,
    mask_sensitive_xml,
    should_capture_snapshot,
)

XML_A = """<hierarchy><node class="TextView" resource-id="title" text="Home" bounds="[0,0][100,50]" /><node class="EditText" password="true" text="123456" bounds="[0,60][100,120]" /></hierarchy>"""
XML_B = """<hierarchy><node class="TextView" resource-id="title" text="Settings" bounds="[0,0][100,50]" /><node class="Button" resource-id="save" text="Save" bounds="[0,200][100,260]" /></hierarchy>"""


def test_fingerprint_and_jaccard():
    assert compute_xml_fingerprint(XML_A) == compute_xml_fingerprint(XML_A)
    assert compute_jaccard_similarity(XML_A, XML_A) == 1.0
    sim = compute_jaccard_similarity(XML_A, XML_B)
    assert 0.0 < sim < 0.85


def test_should_capture_snapshot():
    assert not should_capture_snapshot("Main", "Main", XML_A, XML_A, mode="hybrid", similarity_threshold=0.85)
    assert should_capture_snapshot("Main", "Main", XML_A, XML_B, mode="hybrid", similarity_threshold=0.85)
    assert should_capture_snapshot("Main", "PinActivity", XML_A, XML_A, mode="focus")


def test_mask_sensitive_xml():
    masked = mask_sensitive_xml(XML_A)
    assert "123456" not in masked
    assert "***" in masked
