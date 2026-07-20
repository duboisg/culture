import hashlib
from collections import Counter
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from time import monotonic

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.crawlers.runner import SpiderJob, crawl_spiders
from app.ingestion.connectors import (
    CONNECTORS,
    MontrealConnector,
    PiknicConnector,
    QuartierSpectaclesConnector,
)
from app.ingestion.contracts import (
    TRACKED_FIELDS,
    CollectionBatch,
    Connector,
    FieldOrigin,
    RecordIssue,
    ScrapyConnector,
    enforce_batch_contract,
    jsonable_event,
)
from app.ingestion.identity import event_identity_key
from app.ingestion.validation import validate_event
from app.models import (
    CrawlFieldMetric,
    CrawlRun,
    Event,
    EventOccurrence,
    EventTranslation,
    IngestionIssue,
    RawResponse,
    Source,
    SourceRecord,
)


def prune_raw_responses(session: Session, *, retention_days: int, now: datetime) -> int:
    cutoff = now - timedelta(days=retention_days)
    result = session.execute(delete(RawResponse).where(RawResponse.fetched_at < cutoff))
    return result.rowcount


# Kept as a compatibility alias for callers written before raw collections became multi-response.
prune_raw_documents = prune_raw_responses


def ensure_source(session: Session, connector: Connector) -> Source:
    definition = connector.definition
    source = session.scalar(select(Source).where(Source.slug == definition.slug))
    if source is None:
        source = Source(
            slug=definition.slug,
            name=definition.name,
            homepage_url=definition.homepage_url,
            feed_url=definition.feed_url,
            connector_type=definition.connector_type,
            capabilities=asdict(definition.capabilities),
        )
        session.add(source)
        session.flush()
    else:
        source.name = definition.name
        source.homepage_url = definition.homepage_url
        source.feed_url = definition.feed_url
        source.connector_type = definition.connector_type
        source.capabilities = asdict(definition.capabilities)
    return source


def ensure_montreal_source(session: Session) -> Source:
    return ensure_source(session, MontrealConnector())


def ensure_piknic_source(session: Session) -> Source:
    return ensure_source(session, PiknicConnector())


def _upsert_events(
    session: Session,
    source: Source,
    items,
    observed_at: datetime,
    *,
    mark_missing: bool = True,
) -> dict[str, Event]:
    existing_events = session.scalars(
        select(Event)
        .where(Event.source_id == source.id)
        .options(selectinload(Event.occurrences), selectinload(Event.translations))
    ).all()
    events_by_external_id = {event.external_id: event for event in existing_events}
    occurrence_keys = {
        event.external_id: {occurrence.occurrence_key for occurrence in event.occurrences}
        for event in existing_events
    }
    translations_by_external_id = {
        event.external_id: {translation.locale: translation for translation in event.translations}
        for event in existing_events
    }

    seen_external_ids: set[str] = set()
    for item in items:
        seen_external_ids.add(item.external_id)
        event = events_by_external_id.get(item.external_id)
        if event is None:
            event = Event(
                source=source,
                external_id=item.external_id,
                first_seen_at=observed_at,
                last_seen_at=observed_at,
                title=item.title,
                event_url=item.event_url,
            )
            session.add(event)
            events_by_external_id[item.external_id] = event
            occurrence_keys[item.external_id] = set()
            translations_by_external_id[item.external_id] = {}

        event.title = item.title
        event.canonical_key = event_identity_key(
            item.title,
            item.starts_on,
            item.venue_name,
        )
        event.description = item.description
        event.event_url = item.event_url
        event.venue_name = item.venue_name
        event.address = item.address
        event.borough = item.borough
        event.event_type = item.event_type
        event.audience = item.audience
        event.cost = item.cost
        event.status = item.status
        event.pricing_type = item.pricing_type
        event.price_min = item.price_min
        event.price_max = item.price_max
        event.price_currency = item.price_currency
        event.ticket_url = item.ticket_url
        event.image_url = item.image_url
        event.last_seen_at = observed_at

        for locale, content in item.translations.items():
            translation = translations_by_external_id[item.external_id].get(locale)
            if translation is None:
                translation = EventTranslation(locale=locale, title=content.title)
                event.translations.append(translation)
                translations_by_external_id[item.external_id][locale] = translation
            translation.title = content.title
            translation.description = content.description
            translation.event_url = content.event_url
            translation.event_type = content.event_type
            translation.audience = content.audience

        occurrence_key = "|".join(
            (
                item.starts_at.isoformat() if item.starts_at else item.starts_on.isoformat(),
                item.ends_at.isoformat()
                if item.ends_at
                else item.ends_on.isoformat()
                if item.ends_on
                else "",
            )
        )
        if occurrence_key not in occurrence_keys[item.external_id]:
            event.occurrences.append(
                EventOccurrence(
                    occurrence_key=occurrence_key,
                    starts_on=item.starts_on,
                    ends_on=item.ends_on,
                    starts_at=item.starts_at,
                    ends_at=item.ends_at,
                )
            )
            occurrence_keys[item.external_id].add(occurrence_key)

    if mark_missing:
        current_day = observed_at.date()
        for event in existing_events:
            if event.external_id in seen_external_ids:
                continue
            if any(occurrence.starts_on >= current_day for occurrence in event.occurrences):
                event.status = "unavailable"
    session.flush()
    return {external_id: events_by_external_id[external_id] for external_id in seen_external_ids}


def _persist_responses(
    crawl: CrawlRun, batch: CollectionBatch, *, observed_at: datetime
) -> None:
    for response in batch.responses:
        crawl.raw_responses.append(
            RawResponse(
                url=response.url,
                locale=response.locale,
                http_status=response.status,
                content_type=response.content_type,
                sha256=hashlib.sha256(response.body).hexdigest(),
                content=response.body,
                fetched_at=observed_at,
            )
        )


def _persist_issue(
    crawl: CrawlRun,
    issue: RecordIssue,
    *,
    observed_at: datetime,
    source_record: SourceRecord | None = None,
) -> None:
    crawl.issues.append(
        IngestionIssue(
            source_record=source_record,
            code=issue.code,
            severity=issue.severity,
            field_name=issue.field_name,
            message=issue.message,
            raw_value=issue.raw_value[:4000] if issue.raw_value else None,
            created_at=observed_at,
        )
    )


def _persist_records_and_metrics(
    session: Session,
    crawl: CrawlRun,
    source: Source,
    batch: CollectionBatch,
    *,
    observed_at: datetime,
) -> tuple[int, int]:
    evaluated = []
    has_errors = any(issue.severity == "error" for issue in batch.issues)
    for record in batch.records:
        issues = (*record.issues, *validate_event(record.event))
        if any(issue.severity == "error" for issue in issues):
            has_errors = True
        evaluated.append((record, issues))

    valid_events = [
        record.event
        for record, issues in evaluated
        if not any(issue.severity == "error" for issue in issues)
    ]
    events = _upsert_events(
        session,
        source,
        valid_events,
        observed_at,
        mark_missing=not has_errors,
    )

    metric_counts = {field_name: Counter() for field_name in TRACKED_FIELDS}
    for record, issues in evaluated:
        is_valid = not any(issue.severity == "error" for issue in issues)
        origins = record.origins()
        source_record = SourceRecord(
            source_id=source.id,
            event=events.get(record.event.external_id) if is_valid else None,
            external_id=record.event.external_id or "<missing>",
            source_url=record.event.event_url or source.feed_url,
            locale=record.locale,
            validation_status="valid" if is_valid else "quarantined",
            extracted_data=jsonable_event(record.event),
            field_origins={name: origin.value for name, origin in origins.items()},
            created_at=observed_at,
        )
        crawl.source_records.append(source_record)
        for field_name, origin in origins.items():
            metric_counts[field_name][origin.value] += 1
        for issue in issues:
            _persist_issue(
                crawl,
                issue,
                observed_at=observed_at,
                source_record=source_record,
            )

    for field_name, counts in metric_counts.items():
        crawl.field_metrics.append(
            CrawlFieldMetric(
                field_name=field_name,
                native_count=counts[FieldOrigin.NATIVE.value],
                missing_count=counts[FieldOrigin.MISSING.value],
                inferred_count=counts[FieldOrigin.INFERRED.value],
                enriched_count=counts[FieldOrigin.ENRICHED.value],
                unparsed_count=counts[FieldOrigin.UNPARSED.value],
            )
        )
    for issue in batch.issues:
        _persist_issue(crawl, issue, observed_at=observed_at)
    return len(valid_events), len(evaluated) - len(valid_events)


def _detect_volume_anomalies(
    session: Session,
    source: Source,
    crawl: CrawlRun,
    connector: Connector,
    batch: CollectionBatch,
) -> CollectionBatch:
    if any(issue.severity == "error" for issue in batch.issues):
        return batch
    capabilities = connector.definition.capabilities
    previous = session.scalar(
        select(CrawlRun)
        .where(
            CrawlRun.source_id == source.id,
            CrawlRun.id != crawl.id,
            CrawlRun.status.in_(("success", "degraded")),
        )
        .order_by(CrawlRun.started_at.desc())
        .limit(1)
    )
    if previous is None or previous.items_extracted < capabilities.volume_baseline_min:
        return batch
    current_count = len(batch.records)
    previous_count = previous.items_extracted
    issues = list(batch.issues)
    drop_percent = (previous_count - current_count) / previous_count * 100
    if drop_percent >= capabilities.volume_drop_error_percent:
        issues.append(
            RecordIssue(
                code="volume_drop",
                severity="error",
                message=(
                    f"Extracted volume dropped {drop_percent:.1f}% "
                    f"from {previous_count} to {current_count}"
                ),
                raw_value=str(current_count),
            )
        )
    elif drop_percent >= capabilities.volume_drop_error_percent / 2:
        issues.append(
            RecordIssue(
                code="volume_drop",
                severity="warning",
                message=(
                    f"Extracted volume dropped {drop_percent:.1f}% "
                    f"from {previous_count} to {current_count}"
                ),
                raw_value=str(current_count),
            )
        )
    if current_count > previous_count * capabilities.volume_spike_factor:
        issues.append(
            RecordIssue(
                code="volume_spike",
                severity="warning",
                message=f"Extracted volume increased from {previous_count} to {current_count}",
                raw_value=str(current_count),
            )
        )
    return replace(batch, issues=tuple(issues))


def run_connector(
    session: Session,
    connector: Connector,
    *,
    batch: CollectionBatch | None = None,
    collection_duration_ms: int = 0,
    raise_on_error: bool = True,
) -> CrawlRun:
    settings = get_settings()
    source = ensure_source(session, connector)
    started_at = datetime.now(UTC)
    started_clock = monotonic()
    crawl = CrawlRun(
        source=source,
        started_at=started_at,
        status="running",
        connector_version=connector.definition.version,
    )
    session.add(crawl)
    session.commit()

    try:
        batch = enforce_batch_contract(connector.definition, batch or connector.collect())
        batch = _detect_volume_anomalies(session, source, crawl, connector, batch)
        observed_at = datetime.now(UTC)
        crawl.http_status = min((response.status for response in batch.responses), default=None)
        crawl.bytes_downloaded = sum(len(response.body) for response in batch.responses)
        crawl.items_extracted = len(batch.records)
        _persist_responses(crawl, batch, observed_at=observed_at)
        crawl.items_published, quarantined_count = _persist_records_and_metrics(
            session,
            crawl,
            source,
            batch,
            observed_at=observed_at,
        )
        prune_raw_responses(
            session,
            retention_days=settings.raw_retention_days,
            now=observed_at,
        )
        has_error_issues = any(issue.severity == "error" for issue in crawl.issues)
        crawl.status = "degraded" if quarantined_count or has_error_issues else "success"
        source.last_status = crawl.status
        source.last_error = None
        source.last_synced_at = observed_at
        session.commit()
    except Exception as exc:
        session.rollback()
        crawl = session.get(CrawlRun, crawl.id)
        source = session.get(Source, source.id)
        crawl.status = "failed"
        crawl.error_message = str(exc)[:4000]
        source.last_status = "failed"
        source.last_error = str(exc)[:4000]
        session.commit()
        if raise_on_error:
            raise
    finally:
        crawl = session.get(CrawlRun, crawl.id)
        crawl.finished_at = datetime.now(UTC)
        crawl.duration_ms = collection_duration_ms + int((monotonic() - started_clock) * 1000)
        duration_cost = Decimal(str(settings.job_cost_per_second_cad)) * Decimal(
            crawl.duration_ms
        ) / Decimal(1000)
        network_cost = Decimal(str(settings.job_cost_per_gb_cad)) * Decimal(
            crawl.bytes_downloaded
        ) / Decimal(1_000_000_000)
        crawl.estimated_cost_cad = (duration_cost + network_cost).quantize(
            Decimal("0.000001")
        )
        session.commit()
    return crawl


def sync_montreal_events(session: Session, *, payload: bytes | None = None) -> CrawlRun:
    return run_connector(session, MontrealConnector(payload=payload))


def sync_piknic_events(session: Session) -> CrawlRun:
    return run_connector(session, PiknicConnector())


def sync_quartier_spectacles_events(session: Session) -> CrawlRun:
    return run_connector(session, QuartierSpectaclesConnector())


def sync_all_events(session: Session) -> list[CrawlRun]:
    settings = get_settings()
    connectors = [
        factory()
        for factory in CONNECTORS.values()
        if factory is not QuartierSpectaclesConnector or settings.qds_ingestion_enabled
    ]
    regular = [connector for connector in connectors if not isinstance(connector, ScrapyConnector)]
    scrapy_connectors = [
        connector for connector in connectors if isinstance(connector, ScrapyConnector)
    ]
    crawls = [
        run_connector(session, connector, raise_on_error=False) for connector in regular
    ]
    if not scrapy_connectors:
        return crawls
    jobs = [
        SpiderJob(
            key=connector.definition.slug,
            spider_class=connector.spider_class,
            response_urls=connector.response_urls,
        )
        for connector in scrapy_connectors
    ]
    outputs = crawl_spiders(jobs)
    for connector in scrapy_connectors:
        output = outputs[connector.definition.slug]
        crawls.append(
            run_connector(
                session,
                connector,
                batch=connector.batch_from_output(output),
                collection_duration_ms=output.duration_ms,
                raise_on_error=False,
            )
        )
    return crawls
