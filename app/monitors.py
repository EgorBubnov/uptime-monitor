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
