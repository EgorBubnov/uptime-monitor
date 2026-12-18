import pytest
from sqlalchemy import text


MONITOR = {
    "name": "Example",
    "url": "https://example.org/health",
    "interval_seconds": 60,
    "expected_status": 200,
}


@pytest.fixture
def monitor_id(client):
    response = client.post("/monitors", json=MONITOR)
    assert response.status_code == 201
    return response.json()["id"]


def test_create_and_read_monitor(client, database, monitor_id):
    with database.connect() as connection:
        row = connection.execute(text("""
            SELECT u.username, m.name, m.url, m.interval_seconds, m.expected_status
            FROM monitors m JOIN users u ON u.id = m.user_id
            WHERE m.id = :id
        """), {"id": monitor_id}).mappings().one()
    assert dict(row) == {"username": "demo", **MONITOR}

    response = client.get(f"/monitors/{monitor_id}")
    assert response.status_code == 200
    monitor = response.json()
    assert monitor["id"] == monitor_id
    assert monitor["is_up"] is None
    assert client.get("/monitors").json() == [monitor]


def test_update_monitor_settings(client, database, monitor_id):
    settings = {**MONITOR, "name": "Updated", "interval_seconds": 30, "expected_status": 204}
    response = client.put(f"/monitors/{monitor_id}", json=settings)
    assert response.status_code == 200
    assert response.json()["id"] == monitor_id

    with database.connect() as connection:
        row = connection.execute(text("""
            SELECT name, url, interval_seconds, expected_status
            FROM monitors WHERE id = :id
        """), {"id": monitor_id}).mappings().one()
    assert dict(row) == settings


def test_delete_monitor_with_incident(client, database, monitor_id):
    with database.begin() as connection:
        connection.execute(
            text("INSERT INTO incidents (monitor_id) VALUES (:id)"), {"id": monitor_id}
        )

    path = f"/monitors/{monitor_id}"
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404
    assert client.delete(path).status_code == 404

    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM monitors")) == 0
        assert connection.scalar(text("SELECT count(*) FROM incidents")) == 0
