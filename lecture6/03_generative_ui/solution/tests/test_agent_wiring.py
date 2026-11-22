"""Agent graph: where the schema is enforced and where actions are handled."""

from solution.a2ui import UpdateComponentsMessage
from solution.agent import handle_ui_action, researcher, root_agent, ui_composer


def test_pipeline_order():
    assert [a.name for a in root_agent.sub_agents] == ["researcher", "ui_composer"]


def test_composer_is_constrained_and_has_no_tools():
    assert ui_composer.output_schema is UpdateComponentsMessage
    assert ui_composer.output_key == "ui_message"
    assert not ui_composer.tools


def test_researcher_handles_ui_actions_without_the_llm():
    assert researcher.before_model_callback is handle_ui_action
    assert researcher.output_key == "research_notes"
