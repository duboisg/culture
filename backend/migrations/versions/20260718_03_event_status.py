"""Add first-class event lifecycle status."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260718_03"
down_revision: str | None = "20260718_02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "events",
        sa.Column("status", sa.String(20), nullable=False, server_default="scheduled"),
    )
    op.create_index("ix_events_status", "events", ["status"])


def downgrade() -> None:
    op.drop_index("ix_events_status", table_name="events")
    op.drop_column("events", "status")
