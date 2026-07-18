"""Align the PostgreSQL occurrence sequence after the table rebuild."""

from collections.abc import Sequence

from alembic import op

revision: str = "20260718_07"
down_revision: str | None = "20260718_06"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    op.execute(
        """
        SELECT setval(
            pg_get_serial_sequence('event_occurrences', 'id'),
            COALESCE((SELECT MAX(id) FROM event_occurrences), 1),
            EXISTS(SELECT 1 FROM event_occurrences)
        )
        """
    )


def downgrade() -> None:
    pass
