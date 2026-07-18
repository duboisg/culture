from dataclasses import asdict, dataclass, field, replace
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any, Protocol, runtime_checkable

from app.connectors.base import NormalizedEvent


class FieldOrigin(StrEnum):
    NATIVE = "native"
    MISSING = "missing"
    INFERRED = "inferred"
    ENRICHED = "enriched"
    UNPARSED = "unparsed"


TRACKED_FIELDS: dict[str, str | None] = {
    "title": "title",
    "description": "description",
    "start": "starts_on",
    "end": "ends_on",
    "start_time": "starts_at",
    "end_time": "ends_at",
    "official_url": "event_url",
    "venue": "venue_name",
    "address": "address",
    "borough": "borough",
    "coordinates": None,
    "event_type": "event_type",
    "audience": "audience",
    "organizer": None,
    "language": "translations",
    "status": "status",
    "pricing_type": "pricing_type",
    "price_text": "cost",
    "price_min": "price_min",
    "price_max": "price_max",
    "price_currency": "price_currency",
    "ticket_url": "ticket_url",
    "image": "image_url",
}


@dataclass(frozen=True)
class ConnectorCapabilities:
    locales: tuple[str, ...] = ()
    pricing: str = "unknown"
    pagination: str = "none"
    expected_min_records: int = 0
    frequency_minutes: int = 1440
    collection_method: str = "http"
    volume_baseline_min: int = 5
    volume_drop_error_percent: int = 70
    volume_spike_factor: float = 5.0


@dataclass(frozen=True)
class ConnectorDefinition:
    slug: str
    name: str
    homepage_url: str
    feed_url: str
    connector_type: str
    version: str
    capabilities: ConnectorCapabilities = field(default_factory=ConnectorCapabilities)


@dataclass(frozen=True)
class CollectedResponse:
    url: str
    status: int
    content_type: str
    body: bytes
    locale: str | None = None


@dataclass(frozen=True)
class RecordIssue:
    code: str
    message: str
    severity: str = "error"
    field_name: str | None = None
    raw_value: str | None = None


def _has_value(value: object) -> bool:
    return value is not None and value != "" and value != {} and value != []


def default_field_origins(event: NormalizedEvent) -> dict[str, FieldOrigin]:
    origins: dict[str, FieldOrigin] = {}
    for field_name, attribute in TRACKED_FIELDS.items():
        value = getattr(event, attribute) if attribute else None
        origins[field_name] = FieldOrigin.NATIVE if _has_value(value) else FieldOrigin.MISSING
    if event.status == "scheduled":
        origins["status"] = FieldOrigin.INFERRED
    if event.pricing_type == "unknown":
        origins["pricing_type"] = FieldOrigin.MISSING
    return origins


@dataclass(frozen=True)
class ExtractedRecord:
    event: NormalizedEvent
    field_origins: dict[str, FieldOrigin] = field(default_factory=dict)
    locale: str | None = None
    issues: tuple[RecordIssue, ...] = ()

    def origins(self) -> dict[str, FieldOrigin]:
        return {**default_field_origins(self.event), **self.field_origins}


@dataclass(frozen=True)
class CollectionBatch:
    responses: tuple[CollectedResponse, ...]
    records: tuple[ExtractedRecord, ...]
    issues: tuple[RecordIssue, ...] = ()


class Connector(Protocol):
    definition: ConnectorDefinition

    def collect(self) -> CollectionBatch: ...


@runtime_checkable
class ScrapyConnector(Connector, Protocol):
    spider_class: type
    response_urls: tuple[str, ...]

    def batch_from_output(self, output: Any) -> CollectionBatch: ...


def enforce_batch_contract(
    definition: ConnectorDefinition, batch: CollectionBatch
) -> CollectionBatch:
    issues = list(batch.issues)
    capabilities = definition.capabilities
    configuration_errors = []
    if capabilities.pricing not in {"unknown", "none", "partial", "exact"}:
        configuration_errors.append(f"invalid pricing capability: {capabilities.pricing}")
    if capabilities.expected_min_records < 0:
        configuration_errors.append("expected_min_records must be non-negative")
    if capabilities.frequency_minutes <= 0:
        configuration_errors.append("frequency_minutes must be positive")
    if len(set(capabilities.locales)) != len(capabilities.locales):
        configuration_errors.append("configured locales must be unique")
    if configuration_errors:
        issues.append(
            RecordIssue(
                code="connector_configuration_invalid",
                message="; ".join(configuration_errors),
            )
        )
    if not batch.responses:
        issues.append(
            RecordIssue(code="no_raw_response", message="Connector returned no raw response")
        )
    for response in batch.responses:
        if response.status >= 400:
            issues.append(
                RecordIssue(
                    code="http_error",
                    message=f"Source returned HTTP {response.status}: {response.url}",
                    raw_value=str(response.status),
                )
            )
    expected_locales = set(definition.capabilities.locales)
    observed_locales = {response.locale for response in batch.responses if response.locale}
    missing_locales = sorted(expected_locales - observed_locales)
    if missing_locales:
        issues.append(
            RecordIssue(
                code="locale_coverage_missing",
                field_name="language",
                message=f"Missing configured locales: {', '.join(missing_locales)}",
            )
        )
    has_extraction_error = any(
        issue.severity == "error" and issue.code in {"extraction_failed", "empty_extraction"}
        for issue in issues
    )
    minimum = definition.capabilities.expected_min_records
    if len(batch.records) < minimum and not has_extraction_error:
        issues.append(
            RecordIssue(
                code="minimum_volume_not_met",
                message=f"Expected at least {minimum} records, received {len(batch.records)}",
                raw_value=str(len(batch.records)),
            )
        )
    return replace(batch, issues=tuple(issues))


def jsonable_event(event: NormalizedEvent) -> dict:
    def convert(value):
        if isinstance(value, (date, datetime)):
            return value.isoformat()
        if isinstance(value, Decimal):
            return str(value)
        if isinstance(value, dict):
            return {key: convert(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return [convert(item) for item in value]
        return value

    return convert(asdict(event))
