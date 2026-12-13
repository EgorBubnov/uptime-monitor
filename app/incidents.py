from datetime import datetime

from sqlalchemy import Connection, text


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
