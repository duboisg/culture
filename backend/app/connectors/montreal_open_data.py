import csv
import io
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from ftfy import fix_text

from app.connectors.base import ConnectorError, NormalizedEvent, NormalizedTranslation

SOURCE_SLUG = "ville-montreal-evenements-publics"
SOURCE_NAME = "Ville de Montreal - Evenements publics"
SOURCE_HOMEPAGE = "https://donnees.montreal.ca/dataset/evenements-publics"
SOURCE_FEED = (
    "https://donnees.montreal.ca/dataset/6a4cbf2c-c9b7-413a-86b1-e8f7081e2578/"
    "resource/6decf611-6f11-4f34-bb36-324d804c9bad/download/evenements.csv"
)
CONNECTOR_VERSION = "1"
MONTREAL_TIME = ZoneInfo("America/Toronto")


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = fix_text(value).strip()
    if not cleaned or cleaned.lower() in {"nan", "none"}:
        return None
    return cleaned


def _parse_date(value: str | None) -> date | None:
    cleaned = _clean(value)
    if not cleaned:
        return None
    try:
        return date.fromisoformat(cleaned[:10])
    except ValueError as exc:
        raise ConnectorError(f"Invalid event date: {cleaned}") from exc


def _parse_datetime(value: str | None) -> datetime | None:
    cleaned = _clean(value)
    if not cleaned or "T" not in cleaned:
        return None
    try:
        parsed = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ConnectorError(f"Invalid event datetime: {cleaned}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=MONTREAL_TIME)
    return parsed.astimezone(MONTREAL_TIME)


def _event_status(title: str) -> str:
    normalized = _clean(title) or ""
    normalized = normalized.casefold()
    if normalized.startswith(("annule", "annulé", "[annule", "[annulé")) or normalized.endswith(
        ("- annule", "- annulé")
    ):
        return "cancelled"
    if normalized.startswith(("reporte", "reporté", "[reporte", "[reporté")):
        return "postponed"
    return "scheduled"


def parse_events(
    payload: bytes,
    *,
    today: date | None = None,
    horizon_days: int = 14,
) -> list[NormalizedEvent]:
    current_day = today or date.today()
    horizon = current_day + timedelta(days=horizon_days)
    text = payload.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    required = {"titre", "url_fiche", "date_debut"}
    if not reader.fieldnames or not required.issubset(reader.fieldnames):
        raise ConnectorError("CSV schema changed: required columns are missing")

    events: list[NormalizedEvent] = []
    for row in reader:
        starts_on = _parse_date(row.get("date_debut"))
        title = _clean(row.get("titre"))
        event_url = _clean(row.get("url_fiche"))
        if not starts_on or starts_on < current_day or starts_on > horizon:
            continue
        if not title or not event_url:
            continue
        ends_on = _parse_date(row.get("date_fin"))
        starts_at = _parse_datetime(row.get("date_debut"))
        ends_at = _parse_datetime(row.get("date_fin"))
        address_parts = [
            part
            for part in (
                _clean(row.get("adresse_principale")),
                _clean(row.get("code_postal")),
            )
            if part
        ]
        description = _clean(row.get("description"))
        event_type = _clean(row.get("type_evenement"))
        audience = _clean(row.get("public_cible"))
        cost = _clean(row.get("cout"))
        pricing_type = "free" if cost and "gratuit" in cost.lower() else "unknown"
        events.append(
            NormalizedEvent(
                external_id=event_url,
                title=title,
                description=description,
                starts_on=starts_on,
                ends_on=ends_on,
                event_url=event_url,
                venue_name=_clean(row.get("titre_adresse")),
                address=", ".join(address_parts) or None,
                borough=_clean(row.get("arrondissement")),
                event_type=event_type,
                audience=audience,
                cost=cost,
                status=_event_status(title),
                pricing_type=pricing_type,
                starts_at=starts_at,
                ends_at=ends_at,
                translations={
                    "fr": NormalizedTranslation(
                        title=title,
                        description=description,
                        event_url=event_url,
                        event_type=event_type,
                        audience=audience,
                    )
                },
            )
        )
    return events
