"""Add localized event content and structured pricing."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260718_02"
down_revision: str | None = "20260717_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "events",
        sa.Column("pricing_type", sa.String(20), nullable=False, server_default="unknown"),
    )
    op.add_column("events", sa.Column("price_min", sa.Numeric(10, 2)))
    op.add_column("events", sa.Column("price_max", sa.Numeric(10, 2)))
    op.add_column("events", sa.Column("price_currency", sa.String(3)))
    op.add_column("events", sa.Column("ticket_url", sa.Text()))
    op.add_column("events", sa.Column("image_url", sa.Text()))
    op.create_index("ix_events_pricing_type", "events", ["pricing_type"])
    op.create_table(
        "event_translations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "event_id",
            sa.Integer(),
            sa.ForeignKey("events.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("locale", sa.String(5), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("event_url", sa.Text(), nullable=False),
        sa.Column("event_type", sa.String(255)),
        sa.Column("audience", sa.String(255)),
        sa.UniqueConstraint("event_id", "locale"),
    )
    op.create_index("ix_event_translations_event_id", "event_translations", ["event_id"])
    op.execute(
        """
        INSERT INTO event_translations
            (event_id, locale, title, description, event_url, event_type, audience)
        SELECT id, 'fr', title, description, event_url, event_type, audience FROM events
        """
    )


def downgrade() -> None:
    op.drop_table("event_translations")
    op.drop_index("ix_events_pricing_type", table_name="events")
    op.drop_column("events", "image_url")
    op.drop_column("events", "ticket_url")
    op.drop_column("events", "price_currency")
    op.drop_column("events", "price_max")
    op.drop_column("events", "price_min")
    op.drop_column("events", "pricing_type")
