"""Add stable occurrence identities and zoned times."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260718_06"
down_revision: str | None = "20260718_05"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("events", sa.Column("canonical_key", sa.String(64)))
    op.create_index("ix_events_canonical_key", "events", ["canonical_key"])
    op.create_table(
        "event_occurrences_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "event_id",
            sa.Integer(),
            sa.ForeignKey("events.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("occurrence_key", sa.String(160), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date()),
        sa.Column("starts_at", sa.DateTime(timezone=True)),
        sa.Column("ends_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint(
            "event_id", "occurrence_key", name="uq_event_occurrence_identity"
        ),
    )
    op.execute(
        """
        INSERT INTO event_occurrences_v2
            (id, event_id, occurrence_key, starts_on, ends_on, starts_at, ends_at)
        SELECT id, event_id,
               CAST(starts_on AS VARCHAR) || '|' || COALESCE(CAST(ends_on AS VARCHAR), ''),
               starts_on, ends_on, NULL, NULL
        FROM event_occurrences
        """
    )
    op.drop_table("event_occurrences")
    op.rename_table("event_occurrences_v2", "event_occurrences")
    op.create_index("ix_event_occurrences_event_id", "event_occurrences", ["event_id"])
    op.create_index("ix_event_occurrences_starts_on", "event_occurrences", ["starts_on"])
    op.create_index("ix_event_occurrences_starts_at", "event_occurrences", ["starts_at"])


def downgrade() -> None:
    op.create_table(
        "event_occurrences_v1",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "event_id",
            sa.Integer(),
            sa.ForeignKey("events.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date()),
        sa.UniqueConstraint("event_id", "starts_on", "ends_on"),
    )
    op.execute(
        """
        INSERT INTO event_occurrences_v1 (id, event_id, starts_on, ends_on)
        SELECT MIN(id), event_id, starts_on, ends_on
        FROM event_occurrences
        GROUP BY event_id, starts_on, ends_on
        """
    )
    op.drop_table("event_occurrences")
    op.rename_table("event_occurrences_v1", "event_occurrences")
    op.create_index("ix_event_occurrences_event_id", "event_occurrences", ["event_id"])
    op.create_index("ix_event_occurrences_starts_on", "event_occurrences", ["starts_on"])
    op.drop_index("ix_events_canonical_key", table_name="events")
    op.drop_column("events", "canonical_key")
