from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass(frozen=True)
class NormalizedTranslation:
    title: str
    description: str | None
    event_url: str
    event_type: str | None = None
    audience: str | None = None


@dataclass(frozen=True)
class NormalizedEvent:
    external_id: str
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
    status: str = "scheduled"
    pricing_type: str = "unknown"
    price_min: str | None = None
    price_max: str | None = None
    price_currency: str | None = None
    ticket_url: str | None = None
    image_url: str | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    translations: dict[str, NormalizedTranslation] = field(default_factory=dict)


class ConnectorError(RuntimeError):
    pass
