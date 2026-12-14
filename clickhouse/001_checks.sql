CREATE TABLE IF NOT EXISTS uptime_monitor.checks
(
    check_id UUID,
    monitor_id UInt64,
    checked_at DateTime64(6, 'UTC'),
    is_up UInt8,
    status_code Nullable(UInt16),
    latency_ms UInt64,
    outcome LowCardinality(String),
    incident_opened UInt8
)
ENGINE = ReplacingMergeTree
PARTITION BY toYYYYMM(checked_at)
ORDER BY (monitor_id, checked_at, check_id);
