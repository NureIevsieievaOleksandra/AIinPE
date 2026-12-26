import json

GOOD_SPEC = json.dumps(
    {
        "title": "Booking API",
        "base_path": "/api/v1",
        "endpoints": [
            {
                "method": "GET",
                "path": "/rooms",
                "summary": "Отримати список кімнат",
                "request_body": "none",
                "responses": [
                    "200 OK — список кімнат",
                    "401 Unauthorized — не авторизовано",
                ],
            },
            {
                "method": "POST",
                "path": "/bookings",
                "summary": "Створити бронювання",
                "request_body": '{"room_id": "string", "start": "ISO-8601", "end": "ISO-8601"}',
                "responses": [
                    "201 Created — бронювання створено",
                    "400 Bad Request — невалідні дані",
                    "409 Conflict — конфлікт часу",
                ],
            },
        ],
        "assumptions": ["Використовується Bearer JWT [[REST API#Автентифікація]]."],
    },
    ensure_ascii=False,
)

ERROR_REVIEW = json.dumps(
    {
        "completeness": 4,
        "missing_cases": ["Не вказано 429 Too Many Requests"],
        "error_cases": [
            {
                "endpoint": "POST /v1/bookings",
                "status_code": 409,
                "error_code": "SLOT_CONFLICT",
                "message": "Кімната вже заброньована на цей час.",
            }
        ],
    },
    ensure_ascii=False,
)

SEC_REVIEW = json.dumps(
    {
        "issues": [
            {
                "endpoint": "DELETE /v1/bookings/{id}",
                "category": "AuthN/AuthZ",
                "severity": "high",
                "description": "Необхідна перевірка прав власника при скасуванні бронювання (BOLA).",
                "mitigation": "Перевіряти user_id із JWT-токена.",
            }
        ]
    },
    ensure_ascii=False,
)

APPROVE = json.dumps(
    {
        "decision": "APPROVE",
        "comments": [],
    },
    ensure_ascii=False,
)