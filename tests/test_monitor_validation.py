from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.mark.parametrize(
    "method, path, service",
    [
        ("POST", "/monitors", "app.main.create_monitor"),
        ("PUT", "/monitors/1", "app.main.update_monitor"),
    ],
)
@pytest.mark.parametrize(
    "field, value",
    [
        ("name", "   "),
        ("url", "ftp://example.org"),
        ("interval_seconds", 0),
        ("expected_status", 99),
        ("expected_status", 600),
    ],
)
def test_invalid_monitor_is_rejected(method, path, service, field, value):
    data = {
        "name": "Example",
        "url": "https://example.org",
        "interval_seconds": 60,
        "expected_status": 200,
    }
    data[field] = value

    with patch(service) as save_monitor, TestClient(app) as client:
        response = client.request(method, path, json=data)

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert [error["loc"] for error in errors] == [["body", field]]
    save_monitor.assert_not_called()
