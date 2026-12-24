import asyncio
from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from app.coordinator import build_coordinator
from run_cli import run_once


class CallingLlm(BaseLlm):

    turn: int = 0

    async def generate_content_async(self, req, stream=False) -> AsyncGenerator[LlmResponse, None]:
        instruction = str(req.config.system_instruction or "")
        if "API security engineer" in instruction:
            part = types.Part(text="- перевіряти права доступу (захист від BOLA/IDOR)")
        elif self.turn == 0:
            self.turn += 1
            part = types.Part(
                function_call=types.FunctionCall(
                    name="security_expert",
                    args={"request": "Які ризики безпеки має API бронювань?"},
                )
            )
        else:
            part = types.Part(text="Підсумок: захистити ендпоінти від BOLA/IDOR.")
        yield LlmResponse(content=types.Content(role="model", parts=[part]))


def test_coordinator_delegates_to_one_expert():
    result = asyncio.run(
        run_once(
            build_coordinator(CallingLlm(model="scripted")),
            "Які ризики безпеки має API бронювань?",
        )
    )
    authors = [s["author"] for s in result["trace"]]
    assert "security_expert" in authors
    assert "error_expert" not in authors and "api_design_expert" not in authors
    assert result["trace"][-1]["text"].startswith("Підсумок")