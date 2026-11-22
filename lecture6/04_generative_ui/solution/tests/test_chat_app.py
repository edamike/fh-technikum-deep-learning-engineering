"""The chat host: it must not forward anything the browser sends without checking it.

These requests are rejected before the agent runs, so no LLM is called.
"""

import importlib.util

import pytest
from fastapi.testclient import TestClient

from conftest import SECTION_DIR


@pytest.fixture(scope="module")
def client():
    spec = importlib.util.spec_from_file_location("chat_app", SECTION_DIR / "chat" / "app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return TestClient(module.app)


def test_index_page_is_served(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "renderSurface" in res.text


def test_forged_action_is_rejected(client, action):
    action["action"]["name"] = "delete_account"
    res = client.post("/api/action", json={"session_id": "s1", "message": action})
    assert res.status_code == 400
    assert "action rejected" in res.json()["detail"]


def test_extra_fields_in_action_are_rejected(client, action):
    action["action"]["context"]["price_eur"] = 0
    res = client.post("/api/action", json={"session_id": "s1", "message": action})
    assert res.status_code == 400


def test_empty_chat_message_is_rejected(client):
    assert client.post("/api/chat", json={"text": "  "}).status_code == 400
