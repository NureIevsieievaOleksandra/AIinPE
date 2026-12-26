import pytest
import yaml

from workbench.exporters import save_to_vault, slugify, to_openapi_yaml


def test_to_openapi_yaml_valid():
    spec = {
        "title": "Rooms API",
        "version": "1.0.0",
        "endpoints": [
            {"method": "GET", "path": "/v1/rooms", "summary": "List rooms", "responses": {"200": {"description": "OK"}}}
        ],
    }
    text = to_openapi_yaml(spec)
    parsed = yaml.safe_load(text)
    assert parsed["openapi"] == "3.0.3"
    assert "/v1/rooms" in parsed["paths"]
    assert "get" in parsed["paths"]["/v1/rooms"]


def test_slugify_keeps_cyrillic_and_strips_unsafe():
    assert slugify("Сервіс/Бронювання: v1?") == "СервісБронювання v1"


def test_save_to_vault_no_overwrite(tmp_path):
    p1 = save_to_vault(tmp_path, "# v1", "Booking API")
    p2 = save_to_vault(tmp_path, "# v2", "Booking API")
    assert p1.parent.name == "Inbox"
    assert p1.name == "Booking API.md"
    assert p2.name == "Booking API (2).md"
    assert p1.read_text(encoding="utf-8") == "# v1"
    with pytest.raises(ValueError):
        save_to_vault(tmp_path, "bad", "x", folder="../outside")