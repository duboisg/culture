from dataclasses import dataclass
from datetime import date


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


class ConnectorError(RuntimeError):
    pass

