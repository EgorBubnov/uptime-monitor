from typing import Annotated

import httpx
from fastapi import APIRouter, HTTPException, Query

from app.analytics import clickhouse_query

router = APIRouter(prefix="/analytics", tags=["Analytics"])
Hours = Annotated[int, Query(ge=1, le=744)]


def report(query: str) -> list[dict]:
    try:
        return clickhouse_query(query + " FORMAT JSON").json()["data"]
    except (httpx.HTTPError, httpx.InvalidURL, KeyError) as error:
        raise HTTPException(503, "Analytics unavailable") from error


@router.get("/uptime")
def uptime(hours: Hours = 24):
    return report(f"""
        SELECT monitor_id, count() AS checks, round(avg(is_up) * 100, 2) AS uptime_pct
        FROM uptime_monitor.checks FINAL
        WHERE checked_at >= now64(6) - INTERVAL {hours} HOUR
        GROUP BY monitor_id ORDER BY monitor_id
    """)


@router.get("/latency")
def latency(hours: Hours = 24):
    return report(f"""
        SELECT monitor_id, round(avg(latency_ms), 2) AS avg_ms,
               quantileExact(0.95)(latency_ms) AS p95_ms
        FROM uptime_monitor.checks FINAL
        WHERE checked_at >= now64(6) - INTERVAL {hours} HOUR
        GROUP BY monitor_id ORDER BY monitor_id
    """)


@router.get("/unstable")
def unstable(hours: Hours = 24):
    return report(f"""
        SELECT monitor_id, sum(incident_opened) AS incidents
        FROM uptime_monitor.checks FINAL
        WHERE checked_at >= now64(6) - INTERVAL {hours} HOUR
        GROUP BY monitor_id HAVING incidents > 0
        ORDER BY incidents DESC, monitor_id LIMIT 10
    """)


@router.get("/hourly")
def hourly(hours: Hours = 24):
    return report(f"""
        SELECT * FROM uptime_monitor.hourly_checks
        WHERE hour_utc >= toStartOfHour(now('UTC')) - INTERVAL {hours - 1} HOUR
        ORDER BY hour_utc DESC, monitor_id
    """)


@router.get("/monitors/{monitor_id}/checks")
def check_history(
    monitor_id: int,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1000000)] = 0,
    failures_only: bool = False,
):
    if monitor_id < 1 or monitor_id > 2**63 - 1:
        raise HTTPException(422, "Invalid monitor ID")
    failure_filter = "AND is_up = 0" if failures_only else ""
    return report(f"""
        SELECT check_id, monitor_id, checked_at AS checked_at_utc,
               is_up, status_code, latency_ms, outcome, incident_opened
        FROM uptime_monitor.checks FINAL
        WHERE monitor_id = {monitor_id} {failure_filter}
        ORDER BY checked_at DESC, check_id DESC
        LIMIT {limit} OFFSET {offset}
    """)
