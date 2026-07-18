"""Add the observable ingestion kernel."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260718_04"
down_revision: str | None = "20260718_03"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "raw_responses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "crawl_run_id",
            sa.Integer(),
            sa.ForeignKey("crawl_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("locale", sa.String(10)),
        sa.Column("http_status", sa.Integer(), nullable=False),
        sa.Column("content_type", sa.String(120), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("content", sa.LargeBinary(), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_raw_responses_crawl_run_id", "raw_responses", ["crawl_run_id"])
    op.create_index("ix_raw_responses_sha256", "raw_responses", ["sha256"])
    op.execute(
        """
        INSERT INTO raw_responses
            (crawl_run_id, url, locale, http_status, content_type, sha256, content, fetched_at)
        SELECT rd.crawl_run_id, s.feed_url, NULL, COALESCE(cr.http_status, 200),
               rd.content_type, rd.sha256, rd.content, rd.created_at
        FROM raw_documents rd
        JOIN crawl_runs cr ON cr.id = rd.crawl_run_id
        JOIN sources s ON s.id = cr.source_id
        """
    )
    op.drop_table("raw_documents")

    op.create_table(
        "source_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "crawl_run_id",
            sa.Integer(),
            sa.ForeignKey("crawl_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_id",
            sa.Integer(),
            sa.ForeignKey("sources.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "event_id",
            sa.Integer(),
            sa.ForeignKey("events.id", ondelete="SET NULL"),
        ),
        sa.Column("external_id", sa.String(500), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("locale", sa.String(10)),
        sa.Column("validation_status", sa.String(20), nullable=False),
        sa.Column("extracted_data", sa.JSON(), nullable=False),
        sa.Column("field_origins", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_source_records_crawl_run_id", "source_records", ["crawl_run_id"])
    op.create_index("ix_source_records_source_id", "source_records", ["source_id"])
    op.create_index("ix_source_records_event_id", "source_records", ["event_id"])
    op.create_index(
        "ix_source_records_validation_status", "source_records", ["validation_status"]
    )

    op.create_table(
        "crawl_field_metrics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "crawl_run_id",
            sa.Integer(),
            sa.ForeignKey("crawl_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("field_name", sa.String(80), nullable=False),
        sa.Column("native_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("missing_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("inferred_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("enriched_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("unparsed_count", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("crawl_run_id", "field_name"),
    )
    op.create_index(
        "ix_crawl_field_metrics_crawl_run_id", "crawl_field_metrics", ["crawl_run_id"]
    )

    op.create_table(
        "ingestion_issues",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "crawl_run_id",
            sa.Integer(),
            sa.ForeignKey("crawl_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_record_id",
            sa.Integer(),
            sa.ForeignKey("source_records.id", ondelete="CASCADE"),
        ),
        sa.Column("code", sa.String(80), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("field_name", sa.String(80)),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("raw_value", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ingestion_issues_crawl_run_id", "ingestion_issues", ["crawl_run_id"])
    op.create_index(
        "ix_ingestion_issues_source_record_id", "ingestion_issues", ["source_record_id"]
    )
    op.create_index("ix_ingestion_issues_code", "ingestion_issues", ["code"])
    op.create_index("ix_ingestion_issues_severity", "ingestion_issues", ["severity"])


def downgrade() -> None:
    op.drop_table("ingestion_issues")
    op.drop_table("crawl_field_metrics")
    op.drop_table("source_records")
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
    op.execute(
        """
        INSERT INTO raw_documents (crawl_run_id, content_type, sha256, content, created_at)
        SELECT rr.crawl_run_id, rr.content_type, rr.sha256, rr.content, rr.fetched_at
        FROM raw_responses rr
        WHERE rr.id = (SELECT MIN(rr2.id) FROM raw_responses rr2
                       WHERE rr2.crawl_run_id = rr.crawl_run_id)
        """
    )
    op.drop_table("raw_responses")
