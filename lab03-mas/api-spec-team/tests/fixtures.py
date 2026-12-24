REQUEST = "Потрібен REST API для управління бронюваннями переговорних кімнат."

GOOD_SPEC = {
    "title": "API бронювання переговорних кімнат",
    "base_path": "/api/v1",
    "endpoints": [
        {
            "method": "GET",
            "path": "/api/v1/rooms",
            "summary": "Отримати список кімнат",
            "request_body": "none",
            "responses": ["200 OK - список кімнат", "401 Unauthorized - немає токена"],
        },
        {
            "method": "POST",
            "path": "/api/v1/bookings",
            "summary": "Створити бронювання",
            "request_body": "{room_id, start_time, end_time}",
            "responses": [
                "201 Created - бронювання створено",
                "400 Bad Request - невалідні дати",
                "409 Conflict - час уже зайнято",
            ],
        },
        {
            "method": "DELETE",
            "path": "/api/v1/bookings/{id}",
            "summary": "Скасувати бронювання",
            "request_body": "none",
            "responses": ["204 No Content - скасовано", "404 Not Found - не знайдено"],
        },
    ],
    "assumptions": ["Автентифікація через Bearer JWT"],
}

ERROR_REVIEW = {
    "completeness": 4,
    "missing_cases": [],
    "error_cases": [
        {
            "endpoint": "POST /api/v1/bookings",
            "status_code": 409,
            "error_code": "SLOT_CONFLICT",
            "message": "Обраний інтервал уже заброньований",
        }
    ],
}

SEC_REVIEW = {
    "issues": [
        {
            "endpoint": "DELETE /api/v1/bookings/{id}",
            "category": "BOLA/IDOR",
            "description": "Користувач може скасувати чуже бронювання за ID",
            "mitigation": "Перевіряти власника бронювання на сервері",
        }
    ]
}

APPROVE = {"decision": "APPROVE", "comments": []}