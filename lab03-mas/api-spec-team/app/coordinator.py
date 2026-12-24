from google.adk import Agent
from google.adk.models.base_llm import BaseLlm

from .agents import LANGUAGE


def build_coordinator(model: BaseLlm | str) -> Agent:
    def expert(name: str, description: str, focus: str) -> Agent:
        return Agent(
            name=name,
            model=model,
            description=description,
            mode="single_turn",
            instruction=(
                f"You are a {focus}. Answer the delegated request briefly "
                f"and concretely, max 8 bullet points. {LANGUAGE}"
            ),
        )

    experts = [
        expert(
            "api_design_expert",
            "Designs REST API endpoints, HTTP methods, paths, and status codes.",
            "REST API architect",
        ),
        expert(
            "error_expert",
            "Designs 4xx/5xx error handling, edge cases, and error payloads.",
            "API error-handling specialist",
        ),
        expert(
            "security_expert",
            "Finds API security risks and mitigations (AuthN/AuthZ, BOLA, rate limiting).",
            "API security engineer",
        ),
    ]
    return Agent(
        name="coordinator",
        model=model,
        instruction=f"""
You coordinate a team of experts: api_design_expert, error_expert, security_expert.
For the user's request call only the experts whose competence is needed,
pass each of them a focused request, then merge their answers into one
consistent reply. Do not answer expert questions yourself. Call each expert at most once.
{LANGUAGE}
""",
        sub_agents=experts,
    )