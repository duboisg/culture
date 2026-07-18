"""Add declarative connector capabilities."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260718_05"
down_revision: str | None = "20260718_04"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "sources",
        sa.Column(
            "capabilities",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'{}'"),
        ),
    )


def downgrade() -> None:
    op.drop_column("sources", "capabilities")
