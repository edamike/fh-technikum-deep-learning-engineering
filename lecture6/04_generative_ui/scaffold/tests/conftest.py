import copy
import sys
from pathlib import Path

import pytest

SECTION_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SECTION_DIR))

# A small but complete surface: title + one day card with one bookable activity.
VALID_MESSAGE = {
    "version": "1.0",
    "updateComponents": {
        "surfaceId": "trip_plan",
        "components": [
            {"id": "root", "component": "Column", "children": ["title", "day1_card"]},
            {"id": "title", "component": "Text", "text": "**Graz · 1 day**", "variant": "body"},
            {"id": "day1_card", "component": "Card", "child": "day1_col"},
            {"id": "day1_col", "component": "Column", "children": ["day1_head", "day1_div", "day1_act1_row"]},
            {"id": "day1_head", "component": "Text", "text": "**2026-11-23** · Sunny · 3–9 °C", "variant": "body"},
            {"id": "day1_div", "component": "Divider"},
            {"id": "day1_act1_row", "component": "Row", "children": ["day1_act1_txt", "day1_act1_btn"]},
            {"id": "day1_act1_txt", "component": "Text", "text": "Schlossberg · outdoor · ~0 €", "variant": "body"},
            {"id": "day1_act1_btn", "component": "Button", "child": "day1_act1_lbl", "variant": "primary",
             "action": {"event": {"name": "book_activity",
                                  "context": {"activity": "Schlossberg", "date": "2026-11-23"}}}},
            {"id": "day1_act1_lbl", "component": "Text", "text": "Book", "variant": "body"},
        ],
    },
}

VALID_ACTION = {
    "version": "1.0",
    "action": {
        "name": "book_activity",
        "surfaceId": "trip_plan",
        "sourceComponentId": "day1_act1_btn",
        "timestamp": "2026-11-22T10:00:00Z",
        "context": {"activity": "Schlossberg", "date": "2026-11-23"},
    },
}


@pytest.fixture
def message():
    return copy.deepcopy(VALID_MESSAGE)


@pytest.fixture
def action():
    return copy.deepcopy(VALID_ACTION)


def components(msg):
    return msg["updateComponents"]["components"]


def find(msg, cid):
    return next(c for c in components(msg) if c["id"] == cid)
