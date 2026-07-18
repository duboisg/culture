from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.db import Base
from app.models import CrawlRun, RawResponse, Source
from app.services.ingestion import prune_raw_responses
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session


def test_prune_raw_responses_keeps_recent_payloads_and_crawl_history() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    now = datetime(2026, 7, 18, tzinfo=UTC)

    with Session(engine) as session:
        source = Source(
            slug="test-source",
            name="Test source",
            homepage_url="https://example.com",
            feed_url="https://example.com/events.csv",
            connector_type="csv",
        )
        session.add(source)
        session.flush()

        for age_days in (15, 14, 1):
            crawl = CrawlRun(
                source=source,
                started_at=now - timedelta(days=age_days),
                status="success",
                connector_version="test",
                estimated_cost_cad=Decimal("0"),
            )
            crawl.raw_responses.append(RawResponse(
                url="https://example.com/events.csv",
                locale=None,
                http_status=200,
                content_type="text/csv",
                sha256=str(age_days).zfill(64),
                content=b"payload",
                fetched_at=now - timedelta(days=age_days),
            ))
            session.add(crawl)
        session.commit()

        deleted = prune_raw_responses(session, retention_days=14, now=now)
        session.commit()

        assert deleted == 1
        assert len(session.scalars(select(RawResponse)).all()) == 2
        assert len(session.scalars(select(CrawlRun)).all()) == 3
