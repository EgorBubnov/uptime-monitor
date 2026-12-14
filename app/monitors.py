from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from sqlalchemy import text

from app.database import get_engine


class MonitorCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1)
    url: HttpUrl
    interval_seconds: int = Field(gt=0, le=2147483647)
    expected_status: int = Field(default=200, ge=100, le=599)


class Monitor(MonitorCreate):
    id: int
    next_check_at: datetime


def create_monitor(data: MonitorCreate) -> Monitor:
    query = text("""
        INSERT INTO monitors (user_id, name, url, interval_seconds, expected_status)
        SELECT id, :name, :url, :interval_seconds, :expected_status
        FROM users WHERE username = 'demo'
        RETURNING id, name, url, interval_seconds, expected_status, next_check_at
    """)
    with get_engine().begin() as connection:
        row = connection.execute(query, data.model_dump(mode="json")).mappings().one()
        return Monitor.model_validate(row)


class MonitorStatus(Monitor):
    checked_at: datetime | None
    is_up: bool | None
    status_code: int | None
    latency_ms: int | None


_MONITOR_STATUS_QUERY = """
    SELECT m.id, m.name, m.url, m.interval_seconds, m.expected_status,
           m.next_check_at, m.checked_at, m.is_up, m.status_code, m.latency_ms
    FROM monitors m JOIN users u ON u.id = m.user_id
    WHERE u.username = 'demo'
"""


def list_monitors() -> list[MonitorStatus]:
    with get_engine().connect() as connection:
        rows = connection.execute(text(_MONITOR_STATUS_QUERY + " ORDER BY m.id")).mappings()
        return [MonitorStatus.model_validate(row) for row in rows]


def get_monitor(monitor_id: int) -> MonitorStatus | None:
    with get_engine().connect() as connection:
        query = text(_MONITOR_STATUS_QUERY + " AND m.id = :monitor_id")
        row = connection.execute(query, {"monitor_id": monitor_id}).mappings().one_or_none()
        return MonitorStatus.model_validate(row) if row is not None else None


def update_monitor(monitor_id: int, data: MonitorCreate) -> MonitorStatus | None:
    with get_engine().begin() as connection:
        current = connection.execute(text(_MONITOR_STATUS_QUERY + """
            AND m.id = :id FOR UPDATE OF m
        """), {"id": monitor_id}).mappings().one_or_none()
        if current is None:
            return None

        values = data.model_dump(mode="json")
        if current["url"] != values["url"] or current["expected_status"] != data.expected_status:
            connection.execute(text("""
                UPDATE incidents SET ended_at = statement_timestamp()
                WHERE monitor_id = :id AND ended_at IS NULL
            """), {"id": monitor_id})
            connection.execute(text("""
                UPDATE monitors SET checked_at = NULL, is_up = NULL,
                    status_code = NULL, latency_ms = NULL WHERE id = :id
            """), {"id": monitor_id})

        row = connection.execute(text("""
            UPDATE monitors SET name = :name, url = :url,
                interval_seconds = :interval_seconds, expected_status = :expected_status,
                next_check_at = statement_timestamp()
            WHERE id = :id RETURNING *
        """), {**values, "id": monitor_id}).mappings().one()
        return MonitorStatus.model_validate(row)


def delete_monitor(monitor_id: int) -> bool:
    with get_engine().begin() as connection:
        result = connection.execute(text("""
            DELETE FROM monitors WHERE id = :id
            AND user_id = (SELECT id FROM users WHERE username = 'demo')
        """), {"id": monitor_id})
        return result.rowcount == 1
