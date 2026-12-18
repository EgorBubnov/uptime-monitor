CREATE MATERIALIZED VIEW IF NOT EXISTS uptime_monitor.hourly_checks
REFRESH EVERY 1 MINUTE
ENGINE = MergeTree ORDER BY (monitor_id, hour_utc)
AS SELECT
    monitor_id,
    toStartOfHour(checked_at) AS hour_utc,
    count() AS checks,
    round(avg(is_up) * 100, 2) AS uptime_pct,
    round(avg(latency_ms), 2) AS avg_ms,
    quantileExact(0.95)(latency_ms) AS p95_ms,
    sum(incident_opened) AS incidents
FROM uptime_monitor.checks FINAL
GROUP BY monitor_id, hour_utc;
