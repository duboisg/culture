import hashlib
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from time import monotonic

import httpx
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.connectors.montreal_open_data import (
    CONNECTOR_VERSION,
    SOURCE_FEED,
    SOURCE_HOMEPAGE,
    SOURCE_NAME,
    SOURCE_SLUG,
    parse_events,
)
from app.connectors.piknic_electronik import (
    CONNECTOR_VERSION as PIKNIC_CONNECTOR_VERSION,
)
from app.connectors.piknic_electronik import (
    SOURCE_FEEDS as PIKNIC_SOURCE_FEEDS,
)
from app.connectors.piknic_electronik import (
    SOURCE_HOMEPAGE as PIKNIC_SOURCE_HOMEPAGE,
)
from app.connectors.piknic_electronik import (
    SOURCE_NAME as PIKNIC_SOURCE_NAME,
)
from app.connectors.piknic_electronik import (
    SOURCE_SLUG as PIKNIC_SOURCE_SLUG,
)
from app.connectors.piknic_electronik import (
    merge_locale_events,
)
from app.models import CrawlRun, Event, EventOccurrence, EventTranslation, RawDocument, Source


def prune_raw_documents(session: Session, *, retention_days: int, now: datetime) -> int:
    cutoff = now - timedelta(days=retention_days)
    result = session.execute(delete(RawDocument).where(RawDocument.created_at < cutoff))
    return result.rowcount


def ensure_montreal_source(session: Session) -> Source:
    source = session.scalar(select(Source).where(Source.slug == SOURCE_SLUG))
    if source:
        return source
    source = Source(
        slug=SOURCE_SLUG,
        name=SOURCE_NAME,
        homepage_url=SOURCE_HOMEPAGE,
        feed_url=SOURCE_FEED,
        connector_type="csv",
    )
    session.add(source)
    session.flush()
    return source


def ensure_piknic_source(session: Session) -> Source:
    source = session.scalar(select(Source).where(Source.slug == PIKNIC_SOURCE_SLUG))
    if source:
        return source
    source = Source(
        slug=PIKNIC_SOURCE_SLUG,
        name=PIKNIC_SOURCE_NAME,
        homepage_url=PIKNIC_SOURCE_HOMEPAGE,
        feed_url=PIKNIC_SOURCE_FEEDS["fr"],
        connector_type="scrapy-html",
    )
    session.add(source)
    session.flush()
    return source


def _upsert_events(session: Session, source: Source, items, observed_at: datetime) -> None:
    existing_events = session.scalars(
        select(Event)
        .where(Event.source_id == source.id)
        .options(selectinload(Event.occurrences), selectinload(Event.translations))
    ).all()
    events_by_external_id = {event.external_id: event for event in existing_events}
    occurrence_keys = {
        event.external_id: {
            (occurrence.starts_on, occurrence.ends_on) for occurrence in event.occurrences
        }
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

        occurrence_key = (item.starts_on, item.ends_on)
        if occurrence_key not in occurrence_keys[item.external_id]:
            event.occurrences.append(
                EventOccurrence(starts_on=item.starts_on, ends_on=item.ends_on)
            )
            occurrence_keys[item.external_id].add(occurrence_key)

    current_day = observed_at.date()
    for event in existing_events:
        if event.external_id in seen_external_ids:
            continue
        if any(occurrence.starts_on >= current_day for occurrence in event.occurrences):
            event.status = "unavailable"


def sync_montreal_events(session: Session, *, payload: bytes | None = None) -> CrawlRun:
    settings = get_settings()
    source = ensure_montreal_source(session)
    started_at = datetime.now(UTC)
    started_clock = monotonic()
    crawl = CrawlRun(
        source=source,
        started_at=started_at,
        status="running",
        connector_version=CONNECTOR_VERSION,
    )
    session.add(crawl)
    session.commit()

    try:
        http_status = 200
        content_type = "text/csv"
        if payload is None:
            with httpx.Client(
                timeout=30,
                follow_redirects=True,
                headers={"User-Agent": "CultureMontrealBot/0.1 (+https://github.com/duboisg/culture)"},
            ) as client:
                response = client.get(source.feed_url)
                response.raise_for_status()
                payload = response.content
                http_status = response.status_code
                content_type = response.headers.get("content-type", content_type)

        observed_at = datetime.now(UTC)
        items = parse_events(payload)
        crawl.http_status = http_status
        crawl.bytes_downloaded = len(payload)
        crawl.items_extracted = len(items)
        crawl.raw_document = RawDocument(
            content_type=content_type,
            sha256=hashlib.sha256(payload).hexdigest(),
            content=payload,
            created_at=observed_at,
        )
        _upsert_events(session, source, items, observed_at)
        prune_raw_documents(
            session,
            retention_days=settings.raw_retention_days,
            now=observed_at,
        )

        crawl.items_published = len(items)
        crawl.status = "success"
        source.last_status = "success"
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
        raise
    finally:
        crawl = session.get(CrawlRun, crawl.id)
        crawl.finished_at = datetime.now(UTC)
        crawl.duration_ms = int((monotonic() - started_clock) * 1000)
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


def sync_piknic_events(session: Session) -> CrawlRun:
    from app.crawlers.runner import crawl_piknic

    settings = get_settings()
    source = ensure_piknic_source(session)
    started_at = datetime.now(UTC)
    started_clock = monotonic()
    crawl = CrawlRun(
        source=source,
        started_at=started_at,
        status="running",
        connector_version=PIKNIC_CONNECTOR_VERSION,
    )
    session.add(crawl)
    session.commit()

    try:
        output = crawl_piknic()
        if len(output.responses) != len(PIKNIC_SOURCE_FEEDS):
            raise RuntimeError("Piknic crawl did not return both language pages")
        items = merge_locale_events(output.items)
        observed_at = datetime.now(UTC)
        raw_payload = b"\n<!-- culture-language-boundary -->\n".join(
            response[2] for response in output.responses
        )
        crawl.http_status = min(response[1] for response in output.responses)
        crawl.bytes_downloaded = len(raw_payload)
        crawl.items_extracted = len(output.items)
        crawl.raw_document = RawDocument(
            content_type="text/html; languages=fr,en",
            sha256=hashlib.sha256(raw_payload).hexdigest(),
            content=raw_payload,
            created_at=observed_at,
        )
        _upsert_events(session, source, items, observed_at)
        prune_raw_documents(session, retention_days=settings.raw_retention_days, now=observed_at)
        crawl.items_published = len(items)
        crawl.status = "success"
        source.last_status = "success"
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
        raise
    finally:
        crawl = session.get(CrawlRun, crawl.id)
        crawl.finished_at = datetime.now(UTC)
        crawl.duration_ms = int((monotonic() - started_clock) * 1000)
        duration_cost = Decimal(str(settings.job_cost_per_second_cad)) * Decimal(
            crawl.duration_ms
        ) / Decimal(1000)
        network_cost = Decimal(str(settings.job_cost_per_gb_cad)) * Decimal(
            crawl.bytes_downloaded
        ) / Decimal(1_000_000_000)
        crawl.estimated_cost_cad = (duration_cost + network_cost).quantize(Decimal("0.000001"))
        session.commit()
    return crawl
