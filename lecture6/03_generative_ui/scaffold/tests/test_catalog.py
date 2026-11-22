"""Layer 1 — the catalog as a schema (what constrained decoding enforces).

Everything outside the catalog is rejected before it reaches the browser:
unknown components, unknown properties, unknown actions, foreign surfaces.
"""

import pytest
from pydantic import ValidationError

from conftest import components, find
from scaffold.a2ui import UpdateComponentsMessage


def test_valid_message_is_accepted(message):
    ui = UpdateComponentsMessage.model_validate(message)
    assert ui.updateComponents.components[0].id == "root"


def test_unknown_component_is_rejected(message):
    components(message).append({"id": "evil", "component": "Html", "html": "<script>alert(1)</script>"})
    with pytest.raises(ValidationError):
        UpdateComponentsMessage.model_validate(message)


def test_unknown_property_is_rejected(message):
    find(message, "title")["url"] = "https://evil.example"
    with pytest.raises(ValidationError):
        UpdateComponentsMessage.model_validate(message)


def test_action_outside_allowlist_is_rejected(message):
    find(message, "day1_act1_btn")["action"]["event"]["name"] = "submit_payment"
    with pytest.raises(ValidationError):
        UpdateComponentsMessage.model_validate(message)


def test_card_takes_exactly_one_child(message):
    card = find(message, "day1_card")
    del card["child"]
    card["children"] = ["day1_col", "title"]
    with pytest.raises(ValidationError):
        UpdateComponentsMessage.model_validate(message)


@pytest.mark.parametrize("path, value", [
    (("version",), "0.9"),
    (("updateComponents", "surfaceId"), "admin_panel"),
])
def test_envelope_is_fixed(message, path, value):
    target = message
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(ValidationError):
        UpdateComponentsMessage.model_validate(message)


def test_schema_sent_to_the_model_has_no_additional_properties():
    # Gemini rejects "additionalProperties" in response_schema.
    assert "additionalProperties" not in str(UpdateComponentsMessage.model_json_schema())
