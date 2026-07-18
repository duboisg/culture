from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Annotated

from fastapi import Depends, FastAPI, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cache import TTLCache
from app.config import get_settings
from app.db import get_db
from app.middleware import (
    ApiRateLimitMiddleware,
    RequestTimeoutMiddleware,
    ResponseSizeLimitMiddleware,
)
from app.models import CrawlRun, Event, EventOccurrence, Source
from app.schemas import CostSummary, CrawlSummary, EventSummary, SourceSummary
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
    limit: Annotated[int, Query(ge=1, le=1500)] = 1500,
):
    first_day = from_date or date.today()
    cache_key = (first_day, days, borough, limit)
    response.headers["Cache-Control"] = "private, max-age=300"
    cached = event_cache.get(cache_key)
    if cached is not None:
        return cached
    query = (
        select(Event, EventOccurrence, Source)
        .join(EventOccurrence, EventOccurrence.event_id == Event.id)
        .join(Source, Source.id == Event.source_id)
        .where(
            EventOccurrence.starts_on >= first_day,
            EventOccurrence.starts_on <= first_day + timedelta(days=days),
        )
        .order_by(EventOccurrence.starts_on, Event.title)
        .limit(limit)
    )
    if borough:
        query = query.where(Event.borough == borough)

    events = [
        EventSummary(
            id=event.id,
            title=event.title,
            description=event.description,
            starts_on=occurrence.starts_on,
            ends_on=occurrence.ends_on,
            event_url=event.event_url,
            venue_name=event.venue_name,
            address=event.address,
            borough=event.borough,
            event_type=event.event_type,
            audience=event.audience,
            cost=event.cost,
            source_name=source.name,
            source_slug=source.slug,
            synced_at=event.last_seen_at,
        )
        for event, occurrence, source in session.execute(query)
    ]
    event_cache.set(cache_key, events)
    return events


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
