import json
import os
import re
import unicodedata
from dataclasses import replace
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from app.connectors.base import ConnectorError, NormalizedEvent, NormalizedTranslation

SOURCE_SLUG = "quartier-des-spectacles"
SOURCE_NAME = "Quartier des spectacles"
SOURCE_HOMEPAGE = "https://www.quartierdesspectacles.com/"
SOURCE_CALENDARS = {
    "fr": "https://www.quartierdesspectacles.com/fr/calendrier",
    "en": "https://www.quartierdesspectacles.com/en/calendar",
}
ALGOLIA_ENDPOINT = "https://5q4e2jkitm-dsn.algolia.net/1/indexes/*/queries"
ALGOLIA_APPLICATION_ID = "5Q4E2JKITM"
CONNECTOR_VERSION = "1"
MONTREAL_TIME = ZoneInfo("America/Toronto")
WINDOW_DAYS = 28

_ATTRIBUTES = (
    "objectID",
    "craft_identifier",
    "startDate",
    "endDate",
    "audiences",
    "vitrineMainCategory",
    "vitrineEventMainLocation",
    "vitrineIsFree",
    "vitrinePrice",
    "vitrineMinimalPrice",
    "reservationLink",
    "description",
    "image",
    "title",
    "language",
    "uri",
    "localAlert",
    "vitrineCta",
)


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _clean(value: object) -> str:
    return " ".join(str(value or "").split())


def _plain_text(value: object) -> str | None:
    raw = _clean(value)
    if not raw:
        return None
    parser = _TextExtractor()
    parser.feed(raw)
    cleaned = _clean(" ".join(parser.parts))
    return cleaned or None


def _list_text(value: object) -> str | None:
    if isinstance(value, list):
        cleaned = [_clean(item) for item in value if _clean(item)]
        return ", ".join(cleaned) or None
    return _clean(value) or None


def _status_text(value: object) -> str:
    if isinstance(value, dict):
        return " ".join(_status_text(item) for item in value.values())
    if isinstance(value, list):
        return " ".join(_status_text(item) for item in value)
    return _clean(value)


def _ascii(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(char for char in normalized if not unicodedata.combining(char)).lower()


def _status(hit: dict) -> str:
    text = _ascii(
        " ".join(
            (
                _clean(hit.get("title")),
                _status_text(hit.get("localAlert")),
                _status_text(hit.get("vitrineCta")),
            )
        )
    )
    patterns = (
        ("cancelled", ("annule", "cancelled", "canceled")),
        ("postponed", ("reporte", "postponed")),
        ("rescheduled", ("reprogramme", "rescheduled")),
        ("sold_out", ("complet", "sold out")),
    )
    for status, markers in patterns:
        if any(re.search(rf"\b{re.escape(marker)}\b", text) for marker in markers):
            return status
    return "scheduled"


def _amount(value: object) -> tuple[str | None, str | None]:
    if not isinstance(value, dict) or value.get("amount") in (None, ""):
        return None, None
    try:
        amount = Decimal(str(value["amount"])) / 100
    except (InvalidOperation, TypeError, ValueError):
        return None, None
    return f"{amount.quantize(Decimal('0.01'))}", _clean(value.get("currency")) or None


def _cost(
    locale: str,
    pricing_type: str,
    price_min: str | None,
    price_max: str | None,
) -> str | None:
    if pricing_type == "free":
        return "Gratuit" if locale == "fr" else "Free"
    if not price_min:
        return None
    amount = price_min.replace(".", ",") if locale == "fr" else price_min
    if price_max and price_max != price_min:
        maximum = price_max.replace(".", ",") if locale == "fr" else price_max
        return f"{amount} $ - {maximum} $" if locale == "fr" else f"${amount} - ${maximum}"
    return f"{amount} $" if locale == "fr" else f"${amount}"


def _image_url(hit: dict) -> str | None:
    images = hit.get("image")
    if not isinstance(images, list) or not images or not isinstance(images[0], dict):
        return None
    return _clean(images[0].get("url")) or None


def build_query_payload(
    locale: str,
    *,
    today: date | None = None,
    horizon_days: int = 365,
) -> dict:
    if locale not in SOURCE_CALENDARS:
        raise ConnectorError(f"Unsupported QDS locale: {locale}")
    first_day = today or date.today()
    start = datetime.combine(first_day, time.min, tzinfo=MONTREAL_TIME)
    horizon = start + timedelta(days=horizon_days + 1)
    requests = []
    cursor = start
    while cursor < horizon:
        window_end = min(cursor + timedelta(days=WINDOW_DAYS), horizon)
        params = urlencode(
            {
                "attributesToRetrieve": json.dumps(_ATTRIBUTES, separators=(",", ":")),
                "hitsPerPage": 1000,
                "numericFilters": json.dumps(
                    [
                        f"startDate>={int(cursor.timestamp())}",
                        f"startDate<{int(window_end.timestamp())}",
                    ],
                    separators=(",", ":"),
                ),
                "page": 0,
                "query": "",
            }
        )
        requests.append({"indexName": f"prod_event_{locale}", "params": params})
        cursor = window_end
    return {"requests": requests}


def algolia_search_key() -> str:
    key = os.environ.get("QDS_ALGOLIA_SEARCH_KEY", "").strip()
    if not key:
        raise ConnectorError("QDS_ALGOLIA_SEARCH_KEY is required for live collection")
    return key


def parse_response(payload: bytes, *, locale: str) -> list[NormalizedEvent]:
    if locale not in SOURCE_CALENDARS:
        raise ConnectorError(f"Unsupported QDS locale: {locale}")
    try:
        data = json.loads(payload)
        results = data["results"]
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise ConnectorError("Invalid QDS Algolia response") from exc
    if not isinstance(results, list):
        raise ConnectorError("Invalid QDS Algolia results")

    events: dict[str, NormalizedEvent] = {}
    for result in results:
        if not isinstance(result, dict) or not isinstance(result.get("hits"), list):
            raise ConnectorError("QDS Algolia window is missing hits")
        if result.get("nbHits", 0) > len(result["hits"]):
            raise ConnectorError("QDS Algolia window exceeded its pagination limit")
        for hit in result["hits"]:
            if not isinstance(hit, dict):
                continue
            external_id = _clean(hit.get("objectID"))
            title = _clean(hit.get("title"))
            uri = _clean(hit.get("uri"))
            raw_start = hit.get("startDate")
            if not external_id or not title or not uri or raw_start is None:
                continue
            try:
                starts_at = datetime.fromtimestamp(int(raw_start), tz=MONTREAL_TIME)
            except (OSError, TypeError, ValueError):
                continue
            ends_at = None
            if hit.get("endDate") is not None:
                try:
                    candidate = datetime.fromtimestamp(int(hit["endDate"]), tz=MONTREAL_TIME)
                    ends_at = candidate if candidate >= starts_at else None
                except (OSError, TypeError, ValueError):
                    pass

            is_free = hit.get("vitrineIsFree")
            pricing_type = "free" if is_free is True else "paid" if is_free is False else "unknown"
            listed_price, listed_currency = _amount(hit.get("vitrinePrice"))
            minimum_price, minimum_currency = _amount(hit.get("vitrineMinimalPrice"))
            price_min = minimum_price or listed_price
            price_max = listed_price if listed_price and listed_price != price_min else price_min
            currency = minimum_currency or listed_currency
            event_url = f"https://www.quartierdesspectacles.com/{locale}/{uri.lstrip('/')}"
            description = _plain_text(hit.get("description"))
            event_type = _list_text(hit.get("vitrineMainCategory"))
            audience = _list_text(hit.get("audiences"))
            translation = NormalizedTranslation(
                title=title,
                description=description,
                event_url=event_url,
                event_type=event_type,
                audience=audience,
            )
            events[external_id] = NormalizedEvent(
                external_id=external_id,
                title=title,
                description=description,
                starts_on=starts_at.date(),
                ends_on=ends_at.date() if ends_at else None,
                event_url=event_url,
                venue_name=_list_text(hit.get("vitrineEventMainLocation")),
                address=None,
                borough="Ville-Marie",
                event_type=event_type,
                audience=audience,
                cost=_cost(locale, pricing_type, price_min, price_max),
                status=_status(hit),
                pricing_type=pricing_type,
                price_min=price_min,
                price_max=price_max,
                price_currency=currency,
                ticket_url=_clean(hit.get("reservationLink")) or None,
                image_url=_image_url(hit),
                starts_at=starts_at,
                ends_at=ends_at,
                translations={locale: translation},
            )
    return sorted(events.values(), key=lambda event: (event.starts_at, event.external_id))


def merge_locale_events(*event_groups: list[NormalizedEvent]) -> list[NormalizedEvent]:
    grouped: dict[str, dict[str, NormalizedEvent]] = {}
    for events in event_groups:
        for event in events:
            locale = next(iter(event.translations))
            grouped.setdefault(event.external_id, {})[locale] = event

    merged = []
    for localized in grouped.values():
        canonical = localized.get("fr") or localized.get("en")
        if canonical is None:
            continue
        translations = {
            locale: event.translations[locale] for locale, event in localized.items()
        }
        merged.append(replace(canonical, translations=translations))
    return sorted(merged, key=lambda event: (event.starts_at, event.external_id))
