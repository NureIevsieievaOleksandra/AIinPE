from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types


class ScriptedLlm(BaseLlm):

    script: dict[str, list[str]] = {}

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        sys_text = ""
        if llm_request.config and llm_request.config.system_instruction:
            sys_text = str(llm_request.config.system_instruction).lower()

        reply = "{}"
        for key, responses in self.script.items():
            if key.lower() in sys_text and responses:
                reply = responses.pop(0) if len(responses) > 1 else responses[0]
                break

        part = types.Part(text=reply)
        yield LlmResponse(content=types.Content(role="model", parts=[part]))


class ToolCallingLlm(BaseLlm):

    calls: list[tuple[str, dict]] = []
    answer: str = ""
    seen_tool_results: list[str] = []

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        last = llm_request.contents[-1].parts[0] if llm_request.contents else None
        if last is not None and last.function_response:
            self.seen_tool_results.append(str(last.function_response.response))
        if self.calls:
            name, args = self.calls.pop(0)
            part = types.Part(function_call=types.FunctionCall(name=name, args=args))
        else:
            part = types.Part(text=self.answer)
        yield LlmResponse(content=types.Content(role="model", parts=[part]))