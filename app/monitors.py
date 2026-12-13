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
