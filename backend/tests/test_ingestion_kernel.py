from dataclasses import replace
from datetime import UTC, date, datetime

from app.connectors.base import NormalizedEvent
from app.db import Base
from app.ingestion.contracts import (
    CollectedResponse,
    CollectionBatch,
    ConnectorCapabilities,
    ConnectorDefinition,
    ExtractedRecord,
    FieldOrigin,
    enforce_batch_contract,
)
from app.main import (
    list_crawl_records,
    list_crawl_responses,
    list_events,
    list_source_overlaps,
    list_source_quality,
)
from app.models import (
    CrawlFieldMetric,
    Event,
    IngestionIssue,
    RawResponse,
    SourceRecord,
)
from app.services.ingestion import run_connector, sync_montreal_events
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from starlette.responses import Response


def _event(external_id: str, title: str) -> NormalizedEvent:
    return NormalizedEvent(
        external_id=external_id,
        title=title,
        description=None,
        starts_on=date(2026, 7, 20),
        ends_on=None,
        event_url=f"https://example.com/events/{external_id}",
        venue_name=None,
        address=None,
        borough=None,
        event_type=None,
        audience=None,
        cost=None,
    )


class TestConnector:
    definition = ConnectorDefinition(
        slug="kernel-test",
        name="Kernel test",
        homepage_url="https://example.com",
        feed_url="https://example.com/events",
        connector_type="test",
        version="1",
    )

    def collect(self) -> CollectionBatch:
        return CollectionBatch(
            responses=(
                CollectedResponse(
                    url="https://example.com/events?locale=fr",
                    status=200,
                    content_type="application/json",
                    body=b'{"locale":"fr"}',
                    locale="fr",
                ),
                CollectedResponse(
                    url="https://example.com/events?locale=en",
                    status=200,
                    content_type="application/json",
                    body=b'{"locale":"en"}',
                    locale="en",
                ),
            ),
            records=(
                ExtractedRecord(
                    event=_event("valid", "Valid event"),
                    field_origins={"status": FieldOrigin.INFERRED},
                ),
                ExtractedRecord(event=_event("invalid", "")),
            ),
        )


def test_kernel_persists_provenance_metrics_and_quarantine() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        crawl = run_connector(session, TestConnector())

        assert crawl.status == "degraded"
        assert crawl.items_extracted == 2
        assert crawl.items_published == 1
        assert len(session.scalars(select(RawResponse)).all()) == 2

        records = session.scalars(select(SourceRecord).order_by(SourceRecord.external_id)).all()
        assert [record.validation_status for record in records] == ["quarantined", "valid"]
        assert records[1].field_origins["status"] == "inferred"

        title_metric = session.scalar(
            select(CrawlFieldMetric).where(CrawlFieldMetric.field_name == "title")
        )
        assert title_metric.native_count == 1
        assert title_metric.missing_count == 1

        issue = session.scalar(select(IngestionIssue))
        assert issue.code == "required_field_missing"
        assert issue.field_name == "title"

        quality = list_source_quality(session)
        assert quality[0].quarantined_count == 1
        price = next(field for field in quality[0].fields if field.field_name == "price_text")
        assert price.missing_count == 2

        audited_records = list_crawl_records(crawl.id, session, "quarantined", 50)
        assert len(audited_records) == 1
        assert audited_records[0].issues[0].field_name == "title"

        responses = list_crawl_responses(crawl.id, session)
        assert len(responses) == 2
        assert responses[0].body_preview == '{"locale":"fr"}'


def test_parser_failure_keeps_raw_response_and_degrades_crawl() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        crawl = sync_montreal_events(session, payload=b"not,a,valid,schema\n")

        assert crawl.status == "degraded"
        assert crawl.items_published == 0
        assert len(session.scalars(select(RawResponse)).all()) == 1
        issue = session.scalar(select(IngestionIssue))
        assert issue.code == "extraction_failed"


def test_connector_failure_can_be_recorded_without_stopping_batch() -> None:
    class FailingConnector(TestConnector):
        def collect(self) -> CollectionBatch:
            raise RuntimeError("temporary source failure")

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        crawl = run_connector(session, FailingConnector(), raise_on_error=False)

        assert crawl.status == "failed"
        assert crawl.error_message == "temporary source failure"


def test_connector_contract_detects_missing_language_and_volume() -> None:
    definition = ConnectorDefinition(
        slug="contract",
        name="Contract",
        homepage_url="https://example.com",
        feed_url="https://example.com/events",
        connector_type="test",
        version="1",
        capabilities=ConnectorCapabilities(
            locales=("fr", "en"), expected_min_records=2
        ),
    )
    batch = CollectionBatch(
        responses=(
            CollectedResponse(
                url="https://example.com/fr",
                status=200,
                content_type="text/html",
                body=b"fr",
                locale="fr",
            ),
        ),
        records=(ExtractedRecord(event=_event("one", "One")),),
    )

    checked = enforce_batch_contract(definition, batch)

    assert {issue.code for issue in checked.issues} == {
        "locale_coverage_missing",
        "minimum_volume_not_met",
    }


class VolumeConnector:
    definition = ConnectorDefinition(
        slug="volume-test",
        name="Volume test",
        homepage_url="https://example.com",
        feed_url="https://example.com/events",
        connector_type="test",
        version="1",
        capabilities=ConnectorCapabilities(volume_baseline_min=5),
    )

    def __init__(self, count: int):
        self.count = count

    def collect(self) -> CollectionBatch:
        return CollectionBatch(
            responses=(
                CollectedResponse(
                    url=self.definition.feed_url,
                    status=200,
                    content_type="application/json",
                    body=b"[]",
                ),
            ),
            records=tuple(
                ExtractedRecord(event=_event(f"event-{index}", f"Event {index}"))
                for index in range(self.count)
            ),
        )


def test_large_volume_drop_degrades_run_without_hiding_previous_events() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        first = run_connector(session, VolumeConnector(10))
        second = run_connector(session, VolumeConnector(2))

        assert first.status == "success"
        assert second.status == "degraded"
        assert session.scalar(
            select(IngestionIssue).where(IngestionIssue.crawl_run_id == second.id)
        ).code == "volume_drop"
        events = session.scalars(select(Event).order_by(Event.external_id)).all()
        assert len(events) == 10
        assert all(event.status == "scheduled" for event in events)


def test_same_day_timed_occurrences_remain_distinct() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    first = replace(
        _event("timed", "Timed event"),
        starts_at=datetime(2026, 7, 20, 18, tzinfo=UTC),
    )
    second = replace(
        first,
        starts_at=datetime(2026, 7, 20, 20, tzinfo=UTC),
    )

    class TimedConnector(TestConnector):
        def collect(self) -> CollectionBatch:
            batch = super().collect()
            return replace(
                batch,
                records=(ExtractedRecord(event=first), ExtractedRecord(event=second)),
            )

    with Session(engine) as session:
        crawl = run_connector(session, TimedConnector())
        event = session.scalar(select(Event).where(Event.external_id == "timed"))

        assert crawl.status == "success"
        assert len(event.occurrences) == 2

        catalog = list_events(
            session,
            Response(),
            from_date=date(2026, 7, 20),
            days=1,
            borough=None,
            pricing="all",
            status="all",
            limit=100,
        )
        assert len(catalog) == 1
        assert catalog[0].starts_at.replace(tzinfo=UTC) == first.starts_at


def test_overlap_audit_reports_exact_candidates_without_merging() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    class DirectConnector(TestConnector):
        definition = replace(
            TestConnector.definition,
            slug="piknic-electronik",
            name="Piknic Electronik",
        )

        def collect(self) -> CollectionBatch:
            return replace(
                super().collect(),
                records=(ExtractedRecord(event=_event("direct", "Shared event")),),
            )

    class AggregateConnector(DirectConnector):
        definition = replace(
            DirectConnector.definition,
            slug="quartier-des-spectacles",
            name="Quartier des spectacles",
        )

        def collect(self) -> CollectionBatch:
            return replace(
                super().collect(),
                records=(ExtractedRecord(event=_event("aggregate", "Shared event")),),
            )

    with Session(engine) as session:
        run_connector(session, DirectConnector())
        run_connector(session, AggregateConnector())

        audit = list_source_overlaps(
            session,
            from_date=date(2026, 7, 20),
            days=1,
            group_limit=10,
        )

        assert audit.automatic_merging_enabled is False
        assert len(audit.exact_groups) == 1
        assert {item.source_slug for item in audit.sources} == {
            "piknic-electronik",
            "quartier-des-spectacles",
        }
        assert all(item.exact_candidate_count == 1 for item in audit.sources)
        assert session.scalar(select(func.count(Event.id))) == 2
