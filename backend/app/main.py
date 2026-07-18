from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.cache import TTLCache
from app.config import get_settings
from app.db import get_db
from app.ingestion.identity import event_identity_key
from app.ingestion.source_policy import policy_for
from app.middleware import (
    ApiRateLimitMiddleware,
    RequestTimeoutMiddleware,
    ResponseSizeLimitMiddleware,
)
from app.models import CrawlRun, Event, EventOccurrence, RawResponse, Source, SourceRecord
from app.schemas import (
    CostSummary,
    CrawlSummary,
    EventDetail,
    EventOccurrenceSummary,
    EventSummary,
    EventTranslationSummary,
    ExactOverlapEventSummary,
    ExactOverlapGroupSummary,
    FieldComplianceSummary,
    IngestionIssueSummary,
    OverlapAuditSummary,
    RawResponseAudit,
    SourceOverlapPeerSummary,
    SourceOverlapSummary,
    SourceQualitySummary,
    SourceRecordAudit,
    SourceSummary,
)
from app.security import require_admin_api_key, require_api_key

settings = get_settings()
app = FastAPI(
    title="Culture API",
    version="0.1.0",
    docs_url="/docs" if settings.expose_api_docs else None,
    redoc_url="/redoc" if settings.expose_api_docs else None,
    openapi_url="/openapi.json" if settings.expose_api_docs else None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)
app.add_middleware(
    ResponseSizeLimitMiddleware,
    max_bytes=settings.api_max_response_bytes,
)
app.add_middleware(
    RequestTimeoutMiddleware,
    timeout_seconds=settings.api_request_timeout_seconds,
)
app.add_middleware(
    ApiRateLimitMiddleware,
    requests_per_minute=settings.api_rate_limit_per_minute,
)

SessionDep = Annotated[Session, Depends(get_db)]
event_cache = TTLCache(settings.api_cache_ttl_seconds)
source_cache = TTLCache(settings.api_cache_ttl_seconds)


def _translations(event: Event) -> dict[str, EventTranslationSummary]:
    return {
        translation.locale: EventTranslationSummary(
            title=translation.title,
            description=translation.description,
            event_url=translation.event_url,
            event_type=translation.event_type,
            audience=translation.audience,
        )
        for translation in event.translations
    }


def _event_summary(event: Event, occurrence: EventOccurrence, source: Source) -> EventSummary:
    return EventSummary(
        id=event.id,
        title=event.title,
        description=event.description,
        starts_on=occurrence.starts_on,
        ends_on=occurrence.ends_on,
        starts_at=occurrence.starts_at,
        ends_at=occurrence.ends_at,
        event_url=event.event_url,
        venue_name=event.venue_name,
        address=event.address,
        borough=event.borough,
        event_type=event.event_type,
        audience=event.audience,
        cost=event.cost,
        status=event.status,
        pricing_type=event.pricing_type,
        price_min=event.price_min,
        price_max=event.price_max,
        price_currency=event.price_currency,
        ticket_url=event.ticket_url,
        image_url=event.image_url,
        translations=_translations(event),
        source_name=source.name,
        source_slug=source.slug,
        synced_at=event.last_seen_at,
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get(
    "/api/sources",
    response_model=list[SourceSummary],
    dependencies=[Depends(require_api_key)],
)
def list_sources(session: SessionDep, response: Response):
    response.headers["Cache-Control"] = "private, max-age=300"
    cached = source_cache.get("sources")
    if cached is not None:
        return cached
    sources = session.scalars(select(Source).order_by(Source.name)).all()
    source_cache.set("sources", sources)
    return sources


@app.get(
    "/api/events",
    response_model=list[EventSummary],
    dependencies=[Depends(require_api_key)],
)
def list_events(
    session: SessionDep,
    response: Response,
    from_date: date | None = None,
    days: Annotated[int, Query(ge=1, le=31)] = 14,
    borough: str | None = None,
    pricing: Annotated[str, Query(pattern="^(all|free|paid|donation|unknown)$")] = "all",
    status: Annotated[
        str, Query(pattern="^(all|scheduled|cancelled|postponed|unavailable)$")
    ] = "all",
    limit: Annotated[int, Query(ge=1, le=1500)] = 1500,
):
    first_day = from_date or date.today()
    cache_key = (first_day, days, borough, pricing, status, limit)
    response.headers["Cache-Control"] = "private, max-age=300"
    cached = event_cache.get(cache_key)
    if cached is not None:
        return cached
    query = (
        select(Event, EventOccurrence, Source)
        .join(EventOccurrence, EventOccurrence.event_id == Event.id)
        .join(Source, Source.id == Event.source_id)
        .options(selectinload(Event.translations))
        .where(
            EventOccurrence.starts_on >= first_day,
            EventOccurrence.starts_on <= first_day + timedelta(days=days),
        )
        .order_by(EventOccurrence.starts_on, Event.title)
        .limit(limit)
    )
    if borough:
        query = query.where(Event.borough == borough)
    if pricing != "all":
        query = query.where(Event.pricing_type == pricing)
    if status != "all":
        query = query.where(Event.status == status)

    events_by_day = {}
    for event, occurrence, source in session.execute(query):
        key = (event.id, occurrence.starts_on)
        current = events_by_day.get(key)
        if current is None or (
            occurrence.starts_at is not None
            and (current.starts_at is None or occurrence.starts_at < current.starts_at)
        ):
            events_by_day[key] = _event_summary(event, occurrence, source)
    events = list(events_by_day.values())
    event_cache.set(cache_key, events)
    return events


@app.get(
    "/api/events/{event_id}",
    response_model=EventDetail,
    dependencies=[Depends(require_api_key)],
)
def get_event(event_id: int, session: SessionDep, response: Response):
    response.headers["Cache-Control"] = "private, max-age=300"
    row = session.execute(
        select(Event, Source)
        .join(Source, Source.id == Event.source_id)
        .where(Event.id == event_id)
        .options(selectinload(Event.translations), selectinload(Event.occurrences))
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Event not found")
    event, source = row
    occurrences = sorted(event.occurrences, key=lambda occurrence: occurrence.starts_on)
    if not occurrences:
        raise HTTPException(status_code=404, detail="Event has no occurrences")
    summary = _event_summary(event, occurrences[0], source)
    return EventDetail(
        **summary.model_dump(),
        occurrences=[
            EventOccurrenceSummary(
                starts_on=item.starts_on,
                ends_on=item.ends_on,
                starts_at=item.starts_at,
                ends_at=item.ends_at,
            )
            for item in occurrences
        ],
    )


@app.get(
    "/api/crawls",
    response_model=list[CrawlSummary],
    dependencies=[Depends(require_admin_api_key)],
)
def list_crawls(
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    return session.scalars(
        select(CrawlRun).order_by(CrawlRun.started_at.desc()).limit(limit)
    ).all()


@app.get(
    "/api/quality/sources",
    response_model=list[SourceQualitySummary],
    dependencies=[Depends(require_admin_api_key)],
)
def list_source_quality(session: SessionDep):
    summaries = []
    for source in session.scalars(select(Source).order_by(Source.name)).all():
        crawl = session.scalar(
            select(CrawlRun)
            .where(CrawlRun.source_id == source.id)
            .options(
                selectinload(CrawlRun.field_metrics),
                selectinload(CrawlRun.source_records),
                selectinload(CrawlRun.issues),
                selectinload(CrawlRun.raw_responses),
            )
            .order_by(CrawlRun.started_at.desc())
            .limit(1)
        )
        if crawl is None:
            summaries.append(
                SourceQualitySummary(
                    source_slug=source.slug,
                    source_name=source.name,
                    capabilities=source.capabilities,
                    crawl_run_id=None,
                    started_at=None,
                    crawl_status="never",
                    items_extracted=0,
                    previous_items_extracted=None,
                    volume_change_percent=None,
                    items_published=0,
                    quarantined_count=0,
                    issue_count=0,
                    response_count=0,
                    issue_codes=[],
                    fields=[],
                )
            )
            continue
        previous = session.scalar(
            select(CrawlRun)
            .where(CrawlRun.source_id == source.id, CrawlRun.id != crawl.id)
            .order_by(CrawlRun.started_at.desc())
            .limit(1)
        )
        volume_change_percent = None
        if previous is not None and previous.items_extracted:
            volume_change_percent = (
                Decimal(crawl.items_extracted - previous.items_extracted)
                / Decimal(previous.items_extracted)
                * 100
            )
        fields = []
        for metric in sorted(crawl.field_metrics, key=lambda item: item.field_name):
            total = (
                metric.native_count
                + metric.missing_count
                + metric.inferred_count
                + metric.enriched_count
                + metric.unparsed_count
            )
            fields.append(
                FieldComplianceSummary(
                    field_name=metric.field_name,
                    total_count=total,
                    native_count=metric.native_count,
                    missing_count=metric.missing_count,
                    inferred_count=metric.inferred_count,
                    enriched_count=metric.enriched_count,
                    unparsed_count=metric.unparsed_count,
                    native_percent=(
                        Decimal(metric.native_count) / Decimal(total) * 100
                        if total
                        else Decimal("0")
                    ),
                )
            )
        summaries.append(
            SourceQualitySummary(
                source_slug=source.slug,
                source_name=source.name,
                capabilities=source.capabilities,
                crawl_run_id=crawl.id,
                started_at=crawl.started_at,
                crawl_status=crawl.status,
                items_extracted=crawl.items_extracted,
                previous_items_extracted=(previous.items_extracted if previous else None),
                volume_change_percent=volume_change_percent,
                items_published=crawl.items_published,
                quarantined_count=sum(
                    record.validation_status == "quarantined"
                    for record in crawl.source_records
                ),
                issue_count=len(crawl.issues),
                response_count=len(crawl.raw_responses),
                issue_codes=sorted({issue.code for issue in crawl.issues}),
                fields=fields,
            )
        )
    return summaries


@app.get(
    "/api/quality/overlaps",
    response_model=OverlapAuditSummary,
    dependencies=[Depends(require_admin_api_key)],
)
def list_source_overlaps(
    session: SessionDep,
    from_date: date | None = None,
    days: Annotated[int, Query(ge=1, le=366)] = 180,
    group_limit: Annotated[int, Query(ge=1, le=500)] = 100,
):
    first_day = from_date or date.today()
    last_day = first_day + timedelta(days=days)
    rows = session.execute(
        select(Event, Source, EventOccurrence)
        .join(Source, Source.id == Event.source_id)
        .join(EventOccurrence, EventOccurrence.event_id == Event.id)
        .where(
            EventOccurrence.starts_on >= first_day,
            EventOccurrence.starts_on <= last_day,
        )
    ).all()

    events_by_key: dict[str, dict[int, tuple[Event, Source, date]]] = {}
    event_ids_by_source: dict[str, set[int]] = {}
    source_names: dict[str, str] = {}
    for event, source, occurrence in rows:
        event_ids_by_source.setdefault(source.slug, set()).add(event.id)
        source_names[source.slug] = source.name
        key = event_identity_key(event.title, occurrence.starts_on, event.venue_name)
        events_by_key.setdefault(key, {})[event.id] = (event, source, occurrence.starts_on)

    exact_groups = []
    for key, events in events_by_key.items():
        group = list(events.values())
        if len({source.slug for _, source, _ in group}) > 1:
            exact_groups.append((key, group))
    exact_groups.sort(key=lambda item: (item[1][0][2], item[1][0][0].title.casefold()))

    candidate_ids: dict[str, set[int]] = {slug: set() for slug in event_ids_by_source}
    peer_counts: dict[str, dict[str, int]] = {slug: {} for slug in event_ids_by_source}
    for _, group in exact_groups:
        sources_in_group = {source.slug for _, source, _ in group}
        for event, source, _ in group:
            candidate_ids[source.slug].add(event.id)
            for peer_slug in sources_in_group - {source.slug}:
                peer_counts[source.slug][peer_slug] = (
                    peer_counts[source.slug].get(peer_slug, 0) + 1
                )

    source_summaries = []
    for slug in sorted(event_ids_by_source, key=lambda item: source_names[item].casefold()):
        policy = policy_for(slug)
        exact_count = len(candidate_ids[slug])
        event_count = len(event_ids_by_source[slug])
        source_summaries.append(
            SourceOverlapSummary(
                source_slug=slug,
                source_name=source_names[slug],
                role=policy.role,
                publication_priority=policy.publication_priority,
                overlap_scope=policy.overlap_scope,
                rationale=policy.rationale,
                event_count=event_count,
                exact_candidate_count=exact_count,
                exact_candidate_percent=(
                    Decimal(exact_count) / Decimal(event_count) * 100
                    if event_count
                    else Decimal("0")
                ),
                incremental_count=event_count - exact_count,
                peers=[
                    SourceOverlapPeerSummary(
                        source_slug=peer_slug,
                        exact_candidate_count=count,
                    )
                    for peer_slug, count in sorted(peer_counts[slug].items())
                ],
            )
        )

    return OverlapAuditSummary(
        matching_rule="exact normalized title + start date + venue",
        automatic_merging_enabled=False,
        sources=source_summaries,
        exact_groups=[
            ExactOverlapGroupSummary(
                canonical_key=canonical_key,
                starts_on=group[0][2],
                venue_name=group[0][0].venue_name,
                events=[
                    ExactOverlapEventSummary(
                        event_id=event.id,
                        source_slug=source.slug,
                        title=event.title,
                        event_url=event.event_url,
                    )
                    for event, source, _ in group
                ],
            )
            for canonical_key, group in exact_groups[:group_limit]
        ],
    )


@app.get(
    "/api/crawls/{crawl_id}/records",
    response_model=list[SourceRecordAudit],
    dependencies=[Depends(require_admin_api_key)],
)
def list_crawl_records(
    crawl_id: int,
    session: SessionDep,
    validation_status: Annotated[
        str, Query(pattern="^(all|valid|quarantined)$")
    ] = "all",
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
):
    if session.get(CrawlRun, crawl_id) is None:
        raise HTTPException(status_code=404, detail="Crawl not found")
    query = (
        select(SourceRecord)
        .where(SourceRecord.crawl_run_id == crawl_id)
        .options(selectinload(SourceRecord.issues))
        .order_by(SourceRecord.id)
        .limit(limit)
    )
    if validation_status != "all":
        query = query.where(SourceRecord.validation_status == validation_status)
    return [
        SourceRecordAudit(
            id=record.id,
            external_id=record.external_id,
            source_url=record.source_url,
            locale=record.locale,
            validation_status=record.validation_status,
            extracted_data=record.extracted_data,
            field_origins=record.field_origins,
            issues=[
                IngestionIssueSummary(
                    code=issue.code,
                    severity=issue.severity,
                    field_name=issue.field_name,
                    message=issue.message,
                    raw_value=issue.raw_value,
                )
                for issue in record.issues
            ],
        )
        for record in session.scalars(query).all()
    ]


@app.get(
    "/api/crawls/{crawl_id}/responses",
    response_model=list[RawResponseAudit],
    dependencies=[Depends(require_admin_api_key)],
)
def list_crawl_responses(crawl_id: int, session: SessionDep):
    if session.get(CrawlRun, crawl_id) is None:
        raise HTTPException(status_code=404, detail="Crawl not found")
    responses = session.scalars(
        select(RawResponse)
        .where(RawResponse.crawl_run_id == crawl_id)
        .order_by(RawResponse.id)
    ).all()
    return [
        RawResponseAudit(
            id=item.id,
            url=item.url,
            locale=item.locale,
            http_status=item.http_status,
            content_type=item.content_type,
            sha256=item.sha256,
            bytes_downloaded=len(item.content),
            fetched_at=item.fetched_at,
            body_preview=item.content[:4000].decode("utf-8", errors="replace"),
        )
        for item in responses
    ]


@app.get(
    "/api/costs",
    response_model=CostSummary,
    dependencies=[Depends(require_admin_api_key)],
)
def get_costs(session: SessionDep):
    now = datetime.now(UTC)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    runs = session.scalars(
        select(CrawlRun).where(CrawlRun.started_at >= month_start)
    ).all()
    spent = sum((run.estimated_cost_cad for run in runs), start=Decimal("0"))
    successful_runs = sum(run.status == "success" for run in runs)
    budget = Decimal(str(settings.monthly_budget_cad))
    return CostSummary(
        month=month_start.strftime("%Y-%m"),
        monthly_budget_cad=budget,
        spent_cad=spent,
        budget_used_percent=(spent / budget * 100 if budget else Decimal("0")),
        successful_runs=successful_runs,
        cost_per_successful_run_cad=(
            spent / successful_runs if successful_runs else Decimal("0")
        ),
    )
