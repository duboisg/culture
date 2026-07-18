from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class SourceSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str
    homepage_url: str
    connector_type: str
    last_synced_at: datetime | None
    last_status: str
    last_error: str | None


class EventTranslationSummary(BaseModel):
    title: str
    description: str | None
    event_url: str
    event_type: str | None
    audience: str | None


class EventSummary(BaseModel):
    id: int
    title: str
    description: str | None
    starts_on: date
    ends_on: date | None
    event_url: str
    venue_name: str | None
    address: str | None
    borough: str | None
    event_type: str | None
    audience: str | None
    cost: str | None
    status: str
    pricing_type: str
    price_min: Decimal | None
    price_max: Decimal | None
    price_currency: str | None
    ticket_url: str | None
    image_url: str | None
    translations: dict[str, EventTranslationSummary]
    source_name: str
    source_slug: str
    synced_at: datetime


class EventOccurrenceSummary(BaseModel):
    starts_on: date
    ends_on: date | None


class EventDetail(EventSummary):
    occurrences: list[EventOccurrenceSummary]


class CrawlSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    started_at: datetime
    finished_at: datetime | None
    status: str
    bytes_downloaded: int
    items_extracted: int
    items_published: int
    duration_ms: int | None
    estimated_cost_cad: Decimal


class CostSummary(BaseModel):
    month: str
    monthly_budget_cad: Decimal
    spent_cad: Decimal
    budget_used_percent: Decimal
    successful_runs: int
    cost_per_successful_run_cad: Decimal
