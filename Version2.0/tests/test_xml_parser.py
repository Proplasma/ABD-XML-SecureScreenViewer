"""Unit tests for tree-preserving XML parser, filters, and selector generators."""

from scrcpy_overlay.core.models import FilterMode
from scrcpy_overlay.core.xml_parser import (
    detect_keyboard_candidates,
    filter_nodes,
    flatten_nodes,
    generate_u2_selector,
    generate_xpath,
    parse_bounds,
    parse_hierarchy,
)

SAMPLE_XML = """<hierarchy rotation="0">
  <node class="android.widget.FrameLayout" bounds="[0,0][1080,2400]">
    <node class="android.widget.TextView" text="Enter PIN" bounds="[60,200][980,300]" />
    <node class="android.widget.EditText" resource-id="com.app:id/pin_input" text="" bounds="[100,400][980,520]" password="true" focused="true" />
    <node class="android.widget.LinearLayout" resource-id="com.app:id/keypad_box" bounds="[60,1200][1020,2100]" clickable="true">
      <node class="android.widget.Button" text="" bounds="[100,1300][300,1450]" clickable="true" />
      <node class="android.widget.Button" text="" bounds="[400,1300][600,1450]" clickable="true" />
    </node>
  </node>
</hierarchy>"""


def test_parse_bounds_valid_and_invalid():
    b = parse_bounds("[10,20][110,220]")
    assert b is not None
    assert b.width == 100 and b.height == 200
    assert b.center_x == 60 and b.center_y == 120
    assert parse_bounds("[100,100][100,200]") is None
    assert parse_bounds("bad") is None


def test_parse_hierarchy_and_sibling_indexed_xpath():
    root, pw, ph = parse_hierarchy(SAMPLE_XML)
    assert pw == 1080 and ph == 2400
    nodes = flatten_nodes(root, pw, ph)
    buttons = [n for n in nodes if n.class_name == "android.widget.Button"]
    assert len(buttons) == 2
    assert buttons[0].sibling_index == 1
    assert buttons[1].sibling_index == 2
    assert generate_xpath(buttons[0]).endswith("android.widget.Button[1]")
    assert generate_xpath(buttons[1]).endswith("android.widget.Button[2]")


def test_filters_and_u2_selector():
    root, pw, ph = parse_hierarchy(SAMPLE_XML)
    nodes = flatten_nodes(root, pw, ph)
    inputs = filter_nodes(nodes, FilterMode.INPUT, pw, ph)
    assert len(inputs) == 1
    assert generate_u2_selector(inputs[0]) == 'd(resourceId="com.app:id/pin_input")'

    has_text = filter_nodes(nodes, FilterMode.HAS_TEXT, pw, ph)
    assert len(has_text) == 1
    assert has_text[0].text == "Enter PIN"

    keyboards = detect_keyboard_candidates(nodes, pw, ph)
    assert keyboards
    assert keyboards[0].short_id == "keypad_box"
