from typing import Literal

from pydantic import BaseModel, Field


class Endpoint(BaseModel):
    method: str = Field(description="HTTP method in uppercase: GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS")
    path: str = Field(description="Resource path starting with /, e.g. /api/v1/users/{id}")
    summary: str = Field(description="Short description of what the endpoint does")
    request_body: str = Field(description="Brief JSON structure or 'none' if no body is needed")
    responses: list[str] = Field(
        description="Status codes with short descriptions, e.g. '200 OK - user object', '404 Not Found - missing user'"
    )


class ApiSpec(BaseModel):
    title: str = Field(description="Short title of the REST API specification")
    base_path: str = Field(description="Base path including version, e.g. /api/v1")
    endpoints: list[Endpoint] = Field(description="List of 3-8 REST API endpoints")
    assumptions: list[str] = Field(description="Assumptions and open questions about the requirements")


class ErrorCase(BaseModel):
    endpoint: str = Field(description="Method and path, e.g. 'POST /api/v1/users'")
    status_code: int = Field(ge=400, le=599, description="HTTP error status code (4xx or 5xx)")
    error_code: str = Field(description="Machine-readable error code, e.g. 'VALIDATION_ERROR'")
    message: str = Field(description="Human-readable error message for the client")


class ErrorReview(BaseModel):
    completeness: int = Field(ge=1, le=5, description="1 = many errors missing, 5 = fully covered")
    missing_cases: list[str] = Field(description="Important edge cases or error scenarios not yet covered")
    error_cases: list[ErrorCase] = Field(description="Concrete 4xx/5xx error cases for the endpoints")


class SecurityIssue(BaseModel):
    endpoint: str = Field(description="Affected endpoint or 'ALL'")
    category: Literal[
        "AuthN/AuthZ",
        "BOLA/IDOR",
        "Input Validation",
        "Rate Limiting",
        "Data Exposure",
        "Misconfiguration",
    ]
    description: str = Field(description="Concrete security risk for this API")
    mitigation: str = Field(description="Specific measure to mitigate the risk")


class SecurityReview(BaseModel):
    issues: list[SecurityIssue] = Field(description="2-5 security risks relevant to the API")


class Verdict(BaseModel):
    decision: Literal["APPROVE", "REVISE"]
    comments: list[str] = Field(description="Specific changes the resource designer must make (max 5)")