"""The way back: client → agent action messages.

A button click arrives as JSON in the user message. Only allowlisted actions
change state; everything else is ignored.
"""

import json

import pytest
from pydantic import ValidationError

from solution.a2ui import parse_action
from solution.agent import apply_action


def test_normal_chat_text_is_not_an_action():
    assert parse_action("Plan a 2 day trip to Graz.") is None
    assert parse_action('{"destination": "Graz"}') is None


def test_valid_action_is_parsed(action):
    parsed = parse_action(json.dumps(action))
    assert parsed.action.name == "book_activity"
    assert parsed.action.context.activity == "Schlossberg"


@pytest.mark.parametrize("field, value", [
    ("name", "delete_account"),
    ("surfaceId", "other_surface"),
])
def test_forged_action_is_rejected(action, field, value):
    action["action"][field] = value
    with pytest.raises(ValidationError):
        parse_action(json.dumps(action))


def test_book_then_cancel(action):
    state = {}
    apply_action(state, parse_action(json.dumps(action)))
    assert state["bookings"] == [{"activity": "Schlossberg", "date": "2026-11-23"}]
    assert "Schlossberg on 2026-11-23" in state["bookings_text"]

    apply_action(state, parse_action(json.dumps(action)))          # booking twice is a no-op
    assert len(state["bookings"]) == 1

    action["action"]["name"] = "cancel_booking"
    apply_action(state, parse_action(json.dumps(action)))
    assert state["bookings"] == []
    assert state["bookings_text"] == "none"
