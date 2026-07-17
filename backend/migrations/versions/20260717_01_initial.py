"""Initial Culture schema."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260717_01"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(120), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("homepage_url", sa.Text(), nullable=False),
        sa.Column("feed_url", sa.Text(), nullable=False),
        sa.Column("connector_type", sa.String(50), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True)),
        sa.Column("last_status", sa.String(30), nullable=False),
        sa.Column("last_error", sa.Text()),
    )
    op.create_index("ix_sources_slug", "sources", ["slug"], unique=True)
    op.create_table(
        "crawl_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "source_id",
            sa.Integer(),
            sa.ForeignKey("sources.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("connector_version", sa.String(40), nullable=False),
        sa.Column("http_status", sa.Integer()),
        sa.Column("bytes_downloaded", sa.Integer(), nullable=False),
        sa.Column("items_extracted", sa.Integer(), nullable=False),
        sa.Column("items_published", sa.Integer(), nullable=False),
        sa.Column("duration_ms", sa.Integer()),
        sa.Column("estimated_cost_cad", sa.Numeric(12, 6), nullable=False),
        sa.Column("error_message", sa.Text()),
    )
    op.create_index("ix_crawl_runs_source_id", "crawl_runs", ["source_id"])
    op.create_table(
        "raw_documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "crawl_run_id",
            sa.Integer(),
            sa.ForeignKey("crawl_runs.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("content_type", sa.String(120), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("content", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_raw_documents_sha256", "raw_documents", ["sha256"])
    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "source_id",
            sa.Integer(),
            sa.ForeignKey("sources.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("external_id", sa.String(500), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("event_url", sa.Text(), nullable=False),
        sa.Column("venue_name", sa.String(500)),
        sa.Column("address", sa.String(500)),
        sa.Column("borough", sa.String(255)),
        sa.Column("event_type", sa.String(255)),
        sa.Column("audience", sa.String(255)),
        sa.Column("cost", sa.String(255)),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("source_id", "external_id"),
    )
    op.create_index("ix_events_source_id", "events", ["source_id"])
    op.create_index("ix_events_title", "events", ["title"])
    op.create_index("ix_events_borough", "events", ["borough"])
    op.create_index("ix_events_event_type", "events", ["event_type"])
    op.create_table(
        "event_occurrences",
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
    op.create_index("ix_event_occurrences_event_id", "event_occurrences", ["event_id"])
    op.create_index("ix_event_occurrences_starts_on", "event_occurrences", ["starts_on"])


def downgrade() -> None:
    op.drop_table("event_occurrences")
    op.drop_table("events")
    op.drop_table("raw_documents")
    op.drop_table("crawl_runs")
    op.drop_table("sources")
