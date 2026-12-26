import os
from collections.abc import Callable

from google.adk import Context, Workflow
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from .agents import build_agents
from .nodes import format_check, gate, intake, publish, reject

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

KbSearch = Callable[[str], str]


def build_workflow(
    model: BaseLlm | str,
    kb_search: KbSearch | None = None,
) -> Workflow:
    a = build_agents(model)
    reviews = JoinNode(name="reviews")

    def retrieve_context(ctx: Context, node_input):
        request = ctx.state.get("request", "")
        ctx.state["kb_context"] = (
            kb_search(request) if kb_search else "NOT_FOUND: no knowledge base"
        )
        return node_input

    return Workflow(
        name="api_spec_team",
        max_concurrency=2,
        edges=[
            ("START", intake),
            (intake, {"ok": retrieve_context, "reject": reject}),
            (retrieve_context, a["resource_designer"]),
            (a["resource_designer"], format_check),
            (
                format_check,
                {
                    "ok": (a["error_designer"], a["security_reviewer"]),
                    "fix": a["resource_designer"],
                },
            ),
            (a["error_designer"], reviews),
            (a["security_reviewer"], reviews),
            (reviews, a["api_reviewer"], gate),
            (gate, {"revise": a["resource_designer"], "publish": publish}),
        ],
    )


def gemini() -> Gemini:
    return Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))