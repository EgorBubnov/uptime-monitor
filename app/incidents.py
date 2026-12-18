from datetime import datetime

from sqlalchemy import Connection, text

from app.database import get_engine


def update_incident(connection: Connection, monitor_id: int, is_up: bool, checked_at: datetime) -> int | None:
    if is_up:
        query = text("""
            UPDATE incidents SET ended_at = :checked_at
            WHERE monitor_id = :monitor_id AND ended_at IS NULL RETURNING id
        """)
    else:
        query = text("""
            INSERT INTO incidents (monitor_id, started_at)
            VALUES (:monitor_id, :checked_at)
            ON CONFLICT (monitor_id) WHERE ended_at IS NULL DO NOTHING RETURNING id
        """)
    return connection.execute(query, {"monitor_id": monitor_id, "checked_at": checked_at}).scalar_one_or_none()


def list_incidents(monitor_id: int) -> list[dict] | None:
    with get_engine().connect() as connection:
        rows = connection.execute(text("""
            SELECT i.id, i.started_at, i.ended_at FROM monitors m
            JOIN users u ON u.id = m.user_id
            LEFT JOIN incidents i ON i.monitor_id = m.id
            WHERE m.id = :id AND u.username = 'demo'
            ORDER BY i.started_at DESC, i.id DESC
        """), {"id": monitor_id}).mappings().all()
        if not rows:
            return None
        return [dict(row) for row in rows if row["id"] is not None]
