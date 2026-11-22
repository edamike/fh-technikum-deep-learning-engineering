"""A2UI component catalog, message schemas and validator.

Lecture 6 · Section 3: Generative UI · SCAFFOLD
───────────────────────────────────────────────
A2UI (Agent-to-User Interface, https://a2ui.org) lets an agent describe a user
interface as JSON. The client renders it with its own native widgets, so the
agent never sends executable code.

This file is the *trust boundary* of the app:

    CATALOG        Text, Column, Row, Card, Divider, Button  — nothing else exists
    ACTIONS        book_activity, cancel_booking             — nothing else can be triggered
    SURFACE        "trip_plan"                               — the only surface the agent may write

The field names follow the A2UI v1.0 basic catalog (a small subset of it):

    {"version": "1.0",
     "updateComponents": {"surfaceId": "trip_plan",
                          "components": [{"id": "root", "component": "Column",
                                          "children": ["title", "day1_card"]}, ...]}}

Two layers of checks, exactly like the TravelPlan in Section 1:

    1. Pydantic schema   → used as output_schema → constrained decoding (SYNTAX)
    2. validate_surface  → runs after decoding    → references, root, cycles (SEMANTICS)
"""

from __future__ import annotations

import json
from typing import Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field

A2UI_VERSION = "1.0"
SURFACE_ID = "trip_plan"
CATALOG_ID = "urn:fh-technikum:dle:lecture6:travel-catalog:v1"

MAX_COMPONENTS = 80
MAX_TEXT = 300

ActionName = Literal["book_activity", "cancel_booking"]


def _drop_additional_properties(schema: dict) -> None:
    # Gemini's response_schema does not accept "additionalProperties".
    # The decoder only emits declared properties anyway; validation below still forbids extras.
    schema.pop("additionalProperties", None)


class _Strict(BaseModel):
    # extra="forbid": validation rejects properties the renderer does not know
    # (e.g. "url", "html", "onclick") — also in messages that did not come from the decoder.
    model_config = ConfigDict(extra="forbid", json_schema_extra=_drop_additional_properties)


# ── Actions (agent → client: what a button may trigger) ───────────────────────

class ActionContext(_Strict):
    activity: str = Field(description="Name of the activity, exactly as in the plan")
    date: str = Field(description="ISO date YYYY-MM-DD of the day the activity belongs to")


class ActionEvent(_Strict):
    name: ActionName = Field(description="Event the client sends back to the agent when clicked")
    context: ActionContext


class Action(_Strict):
    event: ActionEvent


# ── Component catalog ─────────────────────────────────────────────────────────
# Every component is a flat object: "id", "component" and its properties.
# Containers refer to children by id (adjacency list) — never inline.

class Text(_Strict):
    id: str
    component: Literal["Text"]
    text: str = Field(description="Plain text; **bold** is allowed")
    variant: Literal["body", "caption"] = Field(description="caption = small, grey")


class Column(_Strict):
    id: str
    component: Literal["Column"]
    children: list[str] = Field(description="Child ids, top to bottom")


class Row(_Strict):
    id: str
    component: Literal["Row"]
    children: list[str] = Field(description="Child ids, left to right")


# ── TODO 1: Card and Button ───────────────────────────────────────────────────
# Follow the pattern of Text / Column above (A2UI v1.0 basic catalog names):
#
#   Card    child: str      id of exactly ONE child (usually a Column) — not "children"
#   Button  child: str      id of a Text component used as the label
#           variant         Literal["default", "primary", "borderless"]
#           action: Action  (defined above: {"event": {"name": ..., "context": {...}}})
#
# Give every field a description= — the model reads them like tool docstrings.

class Card(_Strict):
    id: str
    component: Literal["Card"]
    # TODO: child


class Divider(_Strict):
    id: str
    component: Literal["Divider"]


class Button(_Strict):
    id: str
    component: Literal["Button"]
    # TODO: child, variant, action


# A plain Union becomes "anyOf" in the JSON schema; the Literal "component"
# field tells Pydantic (and the decoder) which branch applies.
Component = Union[Text, Column, Row, Card, Divider, Button]


class UpdateComponents(_Strict):
    surfaceId: Literal["trip_plan"]
    # No min/max_length here: array bounds on a list of a 6-way union blow up the
    # decoder's state machine (Gemini: "too many states for serving").
    # The limits live in validate_surface instead.
    components: list[Component]


class UpdateComponentsMessage(_Strict):
    """One A2UI agent → client message. This is the agent's output_schema."""
    version: Literal["1.0"]
    updateComponents: UpdateComponents


# ── Client → agent: the action message a button click produces ────────────────

class ActionPayload(_Strict):
    name: ActionName
    surfaceId: Literal["trip_plan"]
    sourceComponentId: str
    timestamp: str
    context: ActionContext


class ActionMessage(_Strict):
    version: Literal["1.0"]
    action: ActionPayload


def parse_action(text: str) -> Optional[ActionMessage]:
    """Return the ActionMessage if `text` is one, None for a normal chat message.

    Raises pydantic.ValidationError for JSON that claims to be an action but is
    not allowed (unknown action name, foreign surface, extra fields ...).
    """
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return None
    if not isinstance(data, dict) or "action" not in data:
        return None
    return ActionMessage.model_validate(data)


# ── Semantic validation (after decoding) ──────────────────────────────────────

def _child_ids(component) -> list[str]:
    if isinstance(component, (Column, Row)):
        return list(component.children)
    if isinstance(component, (Card, Button)):
        return [component.child]
    return []


def validate_surface(message: UpdateComponentsMessage) -> list[str]:
    """Check what the JSON schema cannot express. Returns a list of errors (empty = valid)."""
    components = message.updateComponents.components
    errors: list[str] = []

    if not 1 <= len(components) <= MAX_COMPONENTS:
        errors.append(f"surface must have 1-{MAX_COMPONENTS} components, got {len(components)}")
    for c in components:
        if isinstance(c, Text) and not 1 <= len(c.text) <= MAX_TEXT:
            errors.append(f"text of {c.id!r} must be 1-{MAX_TEXT} characters")
        if isinstance(c, (Column, Row)) and not c.children:
            errors.append(f"{c.id!r} has no children")

    by_id: dict = {}
    for c in components:
        if c.id in by_id:
            errors.append(f"duplicate id {c.id!r}")
        by_id[c.id] = c

    # ── TODO 2: the checks the JSON schema cannot express ─────────────────────
    # Append exactly these messages (the tests look for them):
    #   a) no component has id "root"     → "no component with id 'root'"
    #   b) a child id does not exist      → f"{c.id!r} refers to missing component {child!r}"
    #   c) a Button's child is not a Text → f"button {c.id!r} needs a Text label, got {c.child!r}"
    # Hint: by_id maps every id to its component; _child_ids(c) lists the ids c refers to.

    parents: dict[str, str] = {}
    for c in components:
        for child in _child_ids(c):
            if child in parents:
                errors.append(f"{child!r} has two parents: {parents[child]!r} and {c.id!r}")
            else:
                parents[child] = c.id

    if "root" in parents:
        errors.append("'root' must not be the child of another component")

    # Walking up from every node must end at a node without parent; otherwise there is a cycle.
    for start in by_id:
        seen = {start}
        node = start
        while node in parents:
            node = parents[node]
            if node in seen:
                errors.append(f"cycle through {start!r}")
                break
            seen.add(node)

    return errors


def create_surface_message() -> dict:
    """The app — not the agent — creates the surface and decides which catalog it uses."""
    return {"version": A2UI_VERSION, "createSurface": {"surfaceId": SURFACE_ID, "catalogId": CATALOG_ID}}
