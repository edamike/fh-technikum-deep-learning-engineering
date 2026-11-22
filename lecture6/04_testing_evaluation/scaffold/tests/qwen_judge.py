"""Qwen on FH Lion as LLM-as-a-judge.

ADK's rubric judge parses "Property: … Rationale: … Verdict: yes|no" from the
judge's answer text. Qwen is a reasoning model: its thinking either comes back
as thought parts or inline before "</think>", and ADK concatenates both into
the text it parses — draft verdicts in the reasoning break the parser.

QwenJudge asks the server to skip thinking and strips any reasoning that comes
back anyway. Use it in evals/test_config.json via ADK's class-prefix syntax:

    "judge_model": "QwenJudge:openai/Qwen/Qwen3.6-35B-A3B"
"""

from google.adk.models.lite_llm import LiteLlm
from google.adk.models.registry import LLMRegistry


class QwenJudge(LiteLlm):
    def __init__(self, model: str, **kwargs):
        super().__init__(
            model=model.removeprefix("QwenJudge:"),
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
            **kwargs,
        )

    @classmethod
    def supported_models(cls) -> list[str]:
        return [r"QwenJudge:.*"]

    async def generate_content_async(self, llm_request, stream=False):
        llm_request.model = self.model  # the judge request carries "QwenJudge:…"
        async for response in super().generate_content_async(llm_request, stream):
            if response.content and response.content.parts:
                parts = [p for p in response.content.parts if not p.thought]
                for part in parts:
                    if part.text and "</think>" in part.text:
                        part.text = part.text.rsplit("</think>", 1)[1].lstrip()
                response.content.parts = parts
            yield response


LLMRegistry.register(QwenJudge)
