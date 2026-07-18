from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse

from app.connectors.base import NormalizedEvent
from app.ingestion.contracts import RecordIssue

ALLOWED_STATUSES = {"scheduled", "cancelled", "postponed", "unavailable"}
ALLOWED_PRICING_TYPES = {"free", "paid", "donation", "unknown"}


def _is_http_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def validate_event(event: NormalizedEvent) -> tuple[RecordIssue, ...]:
    issues: list[RecordIssue] = []
    required = {
        "external_id": event.external_id,
        "title": event.title,
        "start": event.starts_on,
        "official_url": event.event_url,
    }
    for field_name, value in required.items():
        if value is None or value == "":
            issues.append(
                RecordIssue(
                    code="required_field_missing",
                    field_name=field_name,
                    message=f"Required field is missing: {field_name}",
                )
            )
    if event.event_url and not _is_http_url(event.event_url):
        issues.append(
            RecordIssue(
                code="invalid_url",
                field_name="official_url",
                message="Official URL must use HTTP or HTTPS",
                raw_value=event.event_url,
            )
        )
    if event.ends_on and event.ends_on < event.starts_on:
        issues.append(
            RecordIssue(
                code="invalid_date_range",
                field_name="end",
                message="Event end date precedes its start date",
                raw_value=event.ends_on.isoformat(),
            )
        )
    if event.starts_at and event.starts_at.tzinfo is None:
        issues.append(
            RecordIssue(
                code="naive_datetime",
                field_name="start_time",
                message="Event start datetime must include a timezone",
                raw_value=event.starts_at.isoformat(),
            )
        )
    if event.ends_at and event.ends_at.tzinfo is None:
        issues.append(
            RecordIssue(
                code="naive_datetime",
                field_name="end_time",
                message="Event end datetime must include a timezone",
                raw_value=event.ends_at.isoformat(),
            )
        )
    if event.starts_at and event.ends_at and event.ends_at < event.starts_at:
        issues.append(
            RecordIssue(
                code="invalid_datetime_range",
                field_name="end_time",
                message="Event end datetime precedes its start datetime",
                raw_value=event.ends_at.isoformat(),
            )
        )
    if event.status not in ALLOWED_STATUSES:
        issues.append(
            RecordIssue(
                code="invalid_status",
                field_name="status",
                message=f"Unsupported event status: {event.status}",
                raw_value=event.status,
            )
        )
    if event.pricing_type not in ALLOWED_PRICING_TYPES:
        issues.append(
            RecordIssue(
                code="invalid_pricing_type",
                field_name="pricing_type",
                message=f"Unsupported pricing type: {event.pricing_type}",
                raw_value=event.pricing_type,
            )
        )
    for field_name, value in (("price_min", event.price_min), ("price_max", event.price_max)):
        if value is None:
            continue
        try:
            if Decimal(value) < 0:
                raise InvalidOperation
        except (InvalidOperation, ValueError):
            issues.append(
                RecordIssue(
                    code="invalid_price",
                    field_name=field_name,
                    message=f"{field_name} must be a non-negative decimal",
                    raw_value=str(value),
                )
            )
    return tuple(issues)
