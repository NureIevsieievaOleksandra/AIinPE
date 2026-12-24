from google.adk import Agent
from google.adk.models.base_llm import BaseLlm
from .kb_tool import search_knowledge

from .schemas import ApiSpec, ErrorReview, SecurityReview, Verdict

LANGUAGE = "Write all text values in Ukrainian; keep HTTP methods, paths, status codes and error_code in English."


def build_agents(model: BaseLlm | str) -> dict[str, Agent]:
    resource_designer = Agent(
        name="resource_designer",
        model=model,
        description="Designs REST API resources and endpoints with HTTP methods and status codes.",
        instruction=f"""
You are a REST API architect.
Turn the feature request into a REST API specification with 3-8 endpoints.
For every endpoint:
- use a standard uppercase HTTP method (GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS);
- start the path with /;
- include at least one 2xx response and at least one 4xx response in `responses`.
Do not invent facts about the system; list them in `assumptions`.
Feedback from the previous review (empty on the first draft): {{feedback?}}
{LANGUAGE}
""",
        output_schema=ApiSpec,
        output_key="api_spec",
    )

    error_designer = Agent(
        name="error_designer",
        model=model,
        description="Reviews error handling and proposes concrete 4xx/5xx error cases.",
        instruction=f"""
You are an API error-handling specialist. The API specification is given as input.
Rate error coverage completeness from 1 to 5, list missing edge cases (invalid input,
missing resources, conflicts, auth errors, rate limits), and propose 3-6 concrete
error cases (4xx or 5xx) tied to the endpoints. Do not redesign the endpoints.
{LANGUAGE}
""",
        output_schema=ErrorReview,
        output_key="error_review",
    )


    security_reviewer = Agent(
        name="security_reviewer",
        model=model,
        description="Finds security risks and mitigations for the REST API.",
        instruction=f"""
You are an API security engineer. The API specification is given as input.
List 2-5 concrete security issues relevant to these specific endpoints
(AuthN/AuthZ, BOLA/IDOR, Input Validation, Rate Limiting, Data Exposure, Misconfiguration),
each with a practical mitigation. No generic advice. Do not rewrite the API specification.
{LANGUAGE}
""",
        output_schema=SecurityReview,
        output_key="sec_review",
    )

    api_reviewer = Agent(
        name="api_reviewer",
        model=model,
        description="Accepts the API specification or sends it back with comments.",
        instruction=f"""
You are the lead API reviewer. Decide whether the specification is ready for implementation.
API specification: {{api_spec}}
Error review: {{error_review}}
Security review: {{sec_review}}
Return APPROVE only if completeness >= 4 and every critical error case or security
issue is reasonably addressed. Otherwise return REVISE with at most 5 specific
comments for the resource designer.
{LANGUAGE}
""",
        output_schema=Verdict,
        output_key="verdict",
    )
    kb_researcher = Agent(
        name="kb_researcher",
        model=model,
        description="Searches the REST API knowledge base (Lab 2) for relevant guidelines.",
        tools=[search_knowledge],
        instruction=f"""
    You are a research assistant with access to the team's REST API knowledge base.
    Call `search_knowledge` with 1-2 focused queries about the user's API request
    (e.g., HTTP methods, status codes, versioning, error formats, or security).
    Summarize the key guidelines in 3-5 short bullet points. Do not design the API yourself.
    {LANGUAGE}
    """,
        output_key="kb_notes",
    )

    return {
        "kb_researcher": kb_researcher,
        "resource_designer": resource_designer,
        "error_designer": error_designer,
        "security_reviewer": security_reviewer,
        "api_reviewer": api_reviewer,
    }
