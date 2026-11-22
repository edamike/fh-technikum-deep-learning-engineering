"""Layer 2 — semantic checks after decoding (what the JSON schema cannot express).

Constrained decoding guarantees valid JSON in the catalog. It cannot guarantee
that the ids the model references actually exist — that is validate_surface's job.
"""

from conftest import components, find
from scaffold.a2ui import UpdateComponentsMessage, validate_surface


def errors_for(msg):
    return validate_surface(UpdateComponentsMessage.model_validate(msg))


def test_valid_surface_has_no_errors(message):
    assert errors_for(message) == []


def test_missing_root(message):
    find(message, "root")["id"] = "main"
    assert any("root" in e for e in errors_for(message))


def test_dangling_reference(message):
    find(message, "day1_col")["children"].append("day2_card")
    assert any("missing component 'day2_card'" in e for e in errors_for(message))


def test_duplicate_id(message):
    components(message).append({"id": "title", "component": "Divider"})
    assert any("duplicate id 'title'" in e for e in errors_for(message))


def test_component_with_two_parents(message):
    find(message, "root")["children"].append("day1_head")
    assert any("two parents" in e for e in errors_for(message))


def test_cycle(message):
    find(message, "day1_col")["children"].append("day1_card")
    find(message, "root")["children"].remove("day1_card")
    assert any("cycle" in e for e in errors_for(message))


def test_button_label_must_be_text(message):
    find(message, "day1_act1_btn")["child"] = "day1_div"
    errors = errors_for(message)
    assert any("needs a Text label" in e for e in errors)


def test_empty_container(message):
    find(message, "day1_act1_row")["children"] = []
    assert any("no children" in e for e in errors_for(message))


def test_too_long_text(message):
    find(message, "title")["text"] = "x" * 301
    assert any("characters" in e for e in errors_for(message))
