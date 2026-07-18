from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class SourceSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str
    homepage_url: str
    connector_type: str
    capabilities: dict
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
    starts_at: datetime | None
    ends_at: datetime | None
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
    starts_at: datetime | None
    ends_at: datetime | None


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


class FieldComplianceSummary(BaseModel):
    field_name: str
    total_count: int
    native_count: int
    missing_count: int
    inferred_count: int
    enriched_count: int
    unparsed_count: int
    native_percent: Decimal


class SourceQualitySummary(BaseModel):
    source_slug: str
    source_name: str
    capabilities: dict
    crawl_run_id: int | None
    started_at: datetime | None
    crawl_status: str
    items_extracted: int
    previous_items_extracted: int | None
    volume_change_percent: Decimal | None
    items_published: int
    quarantined_count: int
    issue_count: int
    response_count: int
    issue_codes: list[str]
    fields: list[FieldComplianceSummary]


class SourceOverlapPeerSummary(BaseModel):
    source_slug: str
    exact_candidate_count: int


class SourceOverlapSummary(BaseModel):
    source_slug: str
    source_name: str
    role: str
    publication_priority: int
    overlap_scope: str
    rationale: str
    event_count: int
    exact_candidate_count: int
    exact_candidate_percent: Decimal
    incremental_count: int
    peers: list[SourceOverlapPeerSummary]


class ExactOverlapEventSummary(BaseModel):
    event_id: int
    source_slug: str
    title: str
    event_url: str


class ExactOverlapGroupSummary(BaseModel):
    canonical_key: str
    starts_on: date
    venue_name: str | None
    events: list[ExactOverlapEventSummary]


class OverlapAuditSummary(BaseModel):
    matching_rule: str
    automatic_merging_enabled: bool
    sources: list[SourceOverlapSummary]
    exact_groups: list[ExactOverlapGroupSummary]


class IngestionIssueSummary(BaseModel):
    code: str
    severity: str
    field_name: str | None
    message: str
    raw_value: str | None


class SourceRecordAudit(BaseModel):
    id: int
    external_id: str
    source_url: str
    locale: str | None
    validation_status: str
    extracted_data: dict
    field_origins: dict[str, str]
    issues: list[IngestionIssueSummary]


class RawResponseAudit(BaseModel):
    id: int
    url: str
    locale: str | None
    http_status: int
    content_type: str
    sha256: str
    bytes_downloaded: int
    fetched_at: datetime
    body_preview: str
