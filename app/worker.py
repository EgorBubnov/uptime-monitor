import logging
import os
import time

import httpx
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.analytics import export_checks
from app.database import get_engine
from app.incidents import update_incident
from app.notifications import deliver_webhooks


def monitor_url(url: str) -> str:
    local_api = os.getenv("LOCAL_API_URL")
    if local_api:
        for origin in ("http://127.0.0.1:18080/", "http://localhost:18080/"):
            if url.startswith(origin):
                return local_api.rstrip("/") + "/" + url.removeprefix(origin)
    return url


def check_next(client: httpx.Client) -> bool:
    with get_engine().begin() as connection:
        monitor = connection.execute(text("""
            SELECT id, user_id, url, expected_status FROM monitors
            WHERE next_check_at <= now() ORDER BY next_check_at, id
            LIMIT 1 FOR UPDATE SKIP LOCKED
        """)).mappings().first()
        if monitor is None:
            return False

        timed_out = False
        start = time.monotonic()
        try:
            with client.stream("GET", monitor_url(monitor["url"])) as response:
                status = response.status_code
        except httpx.TimeoutException:
            timed_out = True
            status = None
        except (httpx.RequestError, httpx.InvalidURL):
            status = None
        elapsed = round((time.monotonic() - start) * 1000)
        is_up = status == monitor["expected_status"]
        checked_at = connection.execute(text("""
            UPDATE monitors SET checked_at = statement_timestamp(),
                next_check_at = statement_timestamp() + interval_seconds * interval '1 second',
                is_up = :is_up, status_code = :status, latency_ms = :elapsed
            WHERE id = :id RETURNING checked_at
        """), dict(id=monitor["id"], is_up=is_up, status=status, elapsed=elapsed)).scalar_one()
        incident_id = update_incident(connection, monitor["id"], is_up, checked_at)
        connection.execute(text("""
            INSERT INTO pending_checks
                (monitor_id, checked_at, is_up, status_code, latency_ms, timed_out, incident_opened)
            SELECT id, checked_at, is_up, status_code, latency_ms, :timed_out, :opened
            FROM monitors WHERE id = :id
        """), {
            "id": monitor["id"],
            "timed_out": timed_out,
            "opened": not is_up and incident_id is not None,
        })
        if incident_id is not None:
            channels = connection.execute(text("""
                SELECT id, webhook_url FROM notification_channels WHERE user_id = :user_id
            """), {"user_id": monitor["user_id"]}).all()

    if incident_id is not None:
        deliver_webhooks(channels, {
            "event": "incident.closed" if is_up else "incident.opened",
            "monitor_id": monitor["id"],
            "incident_id": incident_id,
            "checked_at": checked_at.isoformat(),
            "status_code": status,
        })
    logging.info("Monitor %s: up=%s HTTP=%s elapsed=%sms", monitor["id"], is_up, status, elapsed)
    return True


def main():
    logging.basicConfig(level=logging.INFO)
    next_export = 0
    with httpx.Client(timeout=5.0) as client:
        while True:
            try:
                if time.monotonic() >= next_export:
                    export_checks()
                    next_export = time.monotonic() + 5
                if not check_next(client):
                    time.sleep(1)
            except OperationalError:
                logging.warning("Database unavailable; retrying in 5 seconds")
                time.sleep(5)


if __name__ == "__main__":
    main()
