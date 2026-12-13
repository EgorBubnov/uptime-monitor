"""Store the most recent availability check."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.execute("""
        ALTER TABLE monitors
            ADD COLUMN checked_at timestamptz,
            ADD COLUMN is_up boolean,
            ADD COLUMN status_code integer,
            ADD COLUMN latency_ms bigint
    """)


def downgrade():
    op.execute("""
        ALTER TABLE monitors DROP COLUMN checked_at, DROP COLUMN is_up,
            DROP COLUMN status_code, DROP COLUMN latency_ms
    """)
