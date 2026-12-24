from google.adk import Agent
from google.adk.models.base_llm import BaseLlm
from pydantic import BaseModel

from .agents import LANGUAGE
from .schemas import ApiSpec, ErrorReview, SecurityReview


class SoloResult(BaseModel):
    api_spec: ApiSpec
    error_review: ErrorReview
    sec_review: SecurityReview


def build_solo_agent(model: BaseLlm | str) -> Agent:
    return Agent(
        name="solo",
        model=model,
        instruction=f"""
You are a whole API engineering team in one person. For the feature request:
1) design a REST API specification with 3-8 endpoints (standard HTTP methods,
   paths starting with /, at least one 2xx and one 4xx response per endpoint) and assumptions;
2) as an error-handling specialist rate completeness 1-5, list missing edge cases,
   and propose 3-6 concrete 4xx/5xx error cases;
3) as an API security engineer list 2-5 concrete security issues with mitigations.
{LANGUAGE}
""",
        output_schema=SoloResult,
        output_key="solo",
    )