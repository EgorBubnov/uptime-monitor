import json
import logging
import os
from datetime import UTC

import httpx
from sqlalchemy import text

from app.database import get_engine


INSERT_QUERY = "INSERT INTO uptime_monitor.checks FORMAT JSONEachRow"


def format_check(row) -> str:
    data = dict(row)
    if data.pop("timed_out"):
        outcome = "timeout"
    elif data["status_code"] is None:
        outcome = "connection_error"
    elif data["is_up"]:
        outcome = "ok"
    else:
        outcome = "unexpected_status"

    data["outcome"] = outcome
    data["check_id"] = str(data["check_id"])
    data["checked_at"] = data["checked_at"].astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S.%f")
    data["is_up"] = int(data["is_up"])
    data["incident_opened"] = int(data["incident_opened"])
    return json.dumps(data)


def export_checks():
    with get_engine().begin() as connection:
        rows = connection.execute(text("""
            SELECT * FROM pending_checks ORDER BY checked_at, check_id
            LIMIT 500 FOR UPDATE SKIP LOCKED
        """)).mappings().all()
        if not rows:
            return

        host = os.getenv("CLICKHOUSE_HOST", "127.0.0.1")
        port = os.getenv("CLICKHOUSE_PORT", "8123")
        try:
            response = httpx.post(
                f"http://{host}:{port}/",
                auth=("uptime", os.environ["CLICKHOUSE_PASSWORD"]),
                params={"query": INSERT_QUERY, "wait_end_of_query": "1"},
                content="\n".join(format_check(row) for row in rows),
                timeout=5,
                trust_env=False,
            )
            response.raise_for_status()
        except (httpx.HTTPError, httpx.InvalidURL, KeyError) as error:
            logging.warning("ClickHouse export deferred: %s", type(error).__name__)
            return

        connection.execute(
            text("DELETE FROM pending_checks WHERE check_id = ANY(:ids)"),
            {"ids": [row["check_id"] for row in rows]},
        )
