"""Create the monitoring schema and demo user."""

from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    op.execute("""
        CREATE TABLE users (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            username text NOT NULL UNIQUE
        )
    """)
    op.execute("INSERT INTO users (username) VALUES ('demo')")
    op.execute("""
        CREATE TABLE monitors (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            user_id bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            name text NOT NULL CHECK (btrim(name) <> ''),
            url text NOT NULL,
            interval_seconds integer NOT NULL CHECK (interval_seconds > 0),
            expected_status integer NOT NULL DEFAULT 200
                CHECK (expected_status BETWEEN 100 AND 599),
            next_check_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX monitors_next_check_idx ON monitors (next_check_at)")
    op.execute("""
        CREATE TABLE incidents (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            monitor_id bigint NOT NULL REFERENCES monitors(id) ON DELETE CASCADE,
            started_at timestamptz NOT NULL DEFAULT now(),
            ended_at timestamptz CHECK (ended_at >= started_at)
        )
    """)
    op.execute("""
        CREATE UNIQUE INDEX incidents_one_open_idx ON incidents (monitor_id)
        WHERE ended_at IS NULL
    """)
    op.execute("""
        CREATE TABLE notification_channels (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            user_id bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            webhook_url text NOT NULL,
            UNIQUE (user_id, webhook_url)
        )
    """)


def downgrade():
    op.execute("DROP TABLE notification_channels")
    op.execute("DROP TABLE incidents")
    op.execute("DROP TABLE monitors")
    op.execute("DROP TABLE users")
