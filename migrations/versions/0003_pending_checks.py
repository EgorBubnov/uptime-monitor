"""Queue completed checks until ClickHouse acknowledges them."""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    op.execute("""
        CREATE TABLE pending_checks (
            check_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            monitor_id bigint NOT NULL,
            checked_at timestamptz NOT NULL,
            is_up boolean NOT NULL,
            status_code integer,
            latency_ms bigint NOT NULL,
            timed_out boolean NOT NULL,
            incident_opened boolean NOT NULL
        )
    """)
    op.execute("CREATE INDEX pending_checks_time_idx ON pending_checks (checked_at)")


def downgrade():
    op.execute("DROP TABLE pending_checks")
