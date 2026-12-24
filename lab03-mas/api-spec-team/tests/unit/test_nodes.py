from app.nodes import format_issues, render_report
from tests.fixtures import APPROVE, ERROR_REVIEW, GOOD_SPEC, SEC_REVIEW


def test_format_issues_valid_spec():
    assert format_issues(GOOD_SPEC) == []


def test_format_issues_catches_invalid_method_and_missing_4xx():
    bad = {
        "endpoints": [
            {"method": "FETCH", "path": "rooms", "responses": ["200 OK"]},
            {"method": "GET", "path": "/ok", "responses": ["200 OK", "404 Not Found"]},
            {"method": "POST", "path": "/no4xx", "responses": ["201 Created"]},
        ]
    }
    issues = format_issues(bad)
    assert any("FETCH" in i for i in issues)
    assert any("починатися з '/'" in i for i in issues)
    assert any("4xx" in i for i in issues)


def test_render_report_contains_all_sections():
    report = render_report(
        {
            "api_spec": GOOD_SPEC,
            "error_review": ERROR_REVIEW,
            "sec_review": SEC_REVIEW,
            "verdict": APPROVE,
            "drafts": 1,
            "stop_reason": "approved",
        }
    )
    assert "## Ендпоінти" in report
    assert "## Обробка помилок" in report
    assert "## Безпека API" in report
    assert "APPROVE після 1 чернеток" in report