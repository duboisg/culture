import json
import re
import unicodedata
from datetime import date, datetime, timedelta
from urllib.parse import parse_qs, urljoin, urlparse
from zoneinfo import ZoneInfo

from ftfy import fix_text
from scrapy.http import HtmlResponse
from scrapy.selector import Selector

from app.connectors.base import ConnectorError, NormalizedEvent, NormalizedTranslation

SOURCE_SLUG = "piknic-electronik"
SOURCE_NAME = "Piknic Electronik"
SOURCE_HOMEPAGE = "https://piknicelectronik.com/"
SOURCE_FEEDS = {
    "fr": "https://piknicelectronik.com/fr/prog-complete",
    "en": "https://piknicelectronik.com/en/full-lineup",
}
CONNECTOR_VERSION = "1"
MONTREAL_TIME = ZoneInfo("America/Toronto")

_MONTHS = {
    "jan": 1,
    "janv": 1,
    "january": 1,
    "feb": 2,
    "fevr": 2,
    "february": 2,
    "mar": 3,
    "mars": 3,
    "march": 3,
    "apr": 4,
    "avr": 4,
    "april": 4,
    "may": 5,
    "mai": 5,
    "jun": 6,
    "juin": 6,
    "june": 6,
    "jul": 7,
    "juil": 7,
    "july": 7,
    "aug": 8,
    "aou": 8,
    "aout": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}


def _clean(value: str) -> str:
    return " ".join(fix_text(value).split())


def _ascii(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(character for character in normalized if not unicodedata.combining(character))


def _text(selector: Selector, xpath: str = ".//text()") -> str:
    return _clean(" ".join(selector.xpath(xpath).getall()))


def _parse_date(value: str, year: int) -> date:
    cleaned = _ascii(_clean(value)).lower().replace(".", "")
    match = re.search(r"\b(\d{1,2})\s+([a-z]+)", cleaned)
    if not match:
        raise ConnectorError(f"Invalid Piknic date: {value}")
    month_key = match.group(2)
    month = _MONTHS.get(month_key) or _MONTHS.get(month_key[:4]) or _MONTHS.get(month_key[:3])
    if not month:
        raise ConnectorError(f"Unknown Piknic month: {match.group(2)}")
    return date(year, month, int(match.group(1)))


def _event_code(ticket_url: str | None) -> str | None:
    if not ticket_url:
        return None
    values = parse_qs(urlparse(ticket_url).query).get("ec")
    return values[0] if values else None


def _hydration_data(response: HtmlResponse) -> dict | None:
    for payload in response.xpath('//script[@type="application/json"]/text()').getall():
        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and isinstance(data.get("entry", {}).get("editions"), list):
            return data
    return None


def _parse_hydrated_events(
    response: HtmlResponse,
    *,
    locale: str,
    current_day: date,
    horizon: date,
) -> list[NormalizedEvent] | None:
    data = _hydration_data(response)
    if data is None:
        return None
    grouped: dict[str, dict] = {}
    for edition in data["entry"]["editions"]:
        category = _clean(edition.get("singleLineTitle") or "")
        if not category:
            continue
        category_key = re.sub(r"[^a-z0-9]+", "-", _ascii(category).lower()).strip("-")
        for program_group in edition.get("programGroups", []):
            for program in program_group.get("programs", []):
                raw_start = program.get("startDate")
                if not raw_start:
                    continue
                starts_at = datetime.fromisoformat(raw_start).astimezone(MONTREAL_TIME)
                starts_on = starts_at.date()
                if starts_on < current_day or starts_on > horizon:
                    continue
                ticket_url = program.get("ticketsUrl") or None
                external_id = f"{starts_on.isoformat()}:{edition.get('id', category_key)}"
                event = grouped.setdefault(
                    external_id,
                    {
                        "starts_on": starts_on,
                        "starts_at": starts_at,
                        "category": category,
                        "category_key": category_key,
                        "ticket_url": ticket_url,
                        "artists": [],
                        "image_url": None,
                    },
                )
                if not event["ticket_url"] and ticket_url:
                    event["ticket_url"] = ticket_url
                for show in program.get("shows", []):
                    artist = _clean(show.get("title") or "")
                    if not artist:
                        continue
                    raw_show_start = show.get("startDate")
                    time = ""
                    if raw_show_start:
                        local_start = datetime.fromisoformat(raw_show_start).astimezone(
                            MONTREAL_TIME
                        )
                        time = local_start.strftime("%H:%M")
                    artist_key = (artist, time)
                    if artist_key not in event["artists"]:
                        event["artists"].append(artist_key)
                    if event["image_url"] is None:
                        artists = show.get("artists") or []
                        images = artists[0].get("image") or [] if artists else []
                        if images:
                            event["image_url"] = images[0].get("url")

    events: list[NormalizedEvent] = []
    for external_id, data in grouped.items():
        artists = [artist for artist, _ in data["artists"]]
        if not artists:
            continue
        title = f"{data['category']}: {', '.join(artists[:3])}"
        if len(artists) > 3:
            title += f" +{len(artists) - 3}"
        lineup = ", ".join(
            f"{artist} ({time})" if time else artist for artist, time in data["artists"]
        )
        is_free = "petit" in data["category_key"]
        if locale == "fr":
            description = f"Programmation: {lineup}."
            event_type = "Musique electronique"
            audience = "Familles" if is_free else "Tous publics"
        else:
            description = f"Lineup: {lineup}."
            event_type = "Electronic music"
            audience = "Families" if is_free else "All audiences"
        pricing_type = "free" if is_free else "paid"
        translation = NormalizedTranslation(
            title=title,
            description=description,
            event_url=SOURCE_FEEDS[locale],
            event_type=event_type,
            audience=audience,
        )
        events.append(
            NormalizedEvent(
                external_id=external_id,
                title=title,
                description=description,
                starts_on=data["starts_on"],
                ends_on=None,
                event_url=SOURCE_FEEDS[locale],
                venue_name="Parc Jean-Drapeau",
                address="Parc Jean-Drapeau, Montreal, QC",
                borough="Ville-Marie",
                event_type=event_type,
                audience=audience,
                cost="Gratuit" if is_free and locale == "fr" else None,
                pricing_type=pricing_type,
                price_currency="CAD" if pricing_type == "paid" else None,
                ticket_url=data["ticket_url"],
                image_url=data["image_url"],
                starts_at=data["starts_at"],
                translations={locale: translation},
            )
        )
    return sorted(events, key=lambda event: (event.starts_on, event.external_id))


def parse_response(
    response: HtmlResponse,
    *,
    locale: str,
    today: date | None = None,
    horizon_days: int = 365,
) -> list[NormalizedEvent]:
    if locale not in SOURCE_FEEDS:
        raise ConnectorError(f"Unsupported locale: {locale}")
    current_day = today or date.today()
    horizon = current_day + timedelta(days=horizon_days)
    hydrated_events = _parse_hydrated_events(
        response,
        locale=locale,
        current_day=current_day,
        horizon=horizon,
    )
    if hydrated_events is not None:
        if not hydrated_events:
            raise ConnectorError("Piknic hydration schema changed: no upcoming events found")
        return hydrated_events
    season_year = current_day.year
    events: list[NormalizedEvent] = []

    for details in response.xpath("//details"):
        summary = details.xpath(".//summary[1]")
        if not summary:
            continue
        try:
            starts_on = _parse_date(_text(summary), season_year)
        except ConnectorError:
            continue
        if starts_on < current_day or starts_on > horizon:
            continue
        category = _text(
            summary,
            './/span[contains(concat(" ", normalize-space(@class), " "), " ml-40 ")]//text()',
        )
        if not category:
            continue

        artists: list[str] = []
        times: list[str] = []
        image_url: str | None = None
        artist_path = "artistes" if locale == "fr" else "artists"
        for link in details.xpath(f'.//a[contains(@href, "/{locale}/{artist_path}/")]'):
            name = _text(link, "./div[2]//text()")
            time = _text(link, "./div[last()]//text()")
            if not name:
                continue
            artists.append(name)
            times.append(time if re.fullmatch(r"\d{1,2}H\d{2}", time) else "")
            if image_url is None:
                src = link.xpath("./div[1]//img/@src").get()
                if src:
                    image_url = urljoin(SOURCE_HOMEPAGE, src)
        if not artists:
            continue

        ticket_url = details.xpath(
            './/a[contains(@href, "billets.piknicelectronik.com")]/@href'
        ).get()
        category_key = re.sub(r"[^a-z0-9]+", "-", _ascii(category).lower()).strip("-")
        external_id = _event_code(ticket_url) or f"{starts_on.isoformat()}:{category_key}"
        title = f"{category}: {', '.join(artists[:3])}"
        if len(artists) > 3:
            title += f" +{len(artists) - 3}"
        lineup = ", ".join(
            f"{artist} ({time.replace('H', ':')})" if time else artist
            for artist, time in zip(artists, times, strict=True)
        )
        if locale == "fr":
            description = f"Programmation: {lineup}."
            event_type = "Musique electronique"
            audience = "Familles" if "petit" in category_key else "Tous publics"
        else:
            description = f"Lineup: {lineup}."
            event_type = "Electronic music"
            audience = "Families" if "petit" in category_key else "All audiences"
        pricing_type = (
            "free"
            if "petit" in category_key
            else "paid"
            if "piknic" in category_key or ticket_url
            else "unknown"
        )
        translation = NormalizedTranslation(
            title=title,
            description=description,
            event_url=SOURCE_FEEDS[locale],
            event_type=event_type,
            audience=audience,
        )
        events.append(
            NormalizedEvent(
                external_id=external_id,
                title=title,
                description=description,
                starts_on=starts_on,
                ends_on=None,
                event_url=SOURCE_FEEDS[locale],
                venue_name="Parc Jean-Drapeau",
                address="Parc Jean-Drapeau, Montreal, QC",
                borough="Ville-Marie",
                event_type=event_type,
                audience=audience,
                cost="Gratuit" if pricing_type == "free" and locale == "fr" else None,
                pricing_type=pricing_type,
                price_currency="CAD" if pricing_type == "paid" else None,
                ticket_url=ticket_url,
                image_url=image_url,
                translations={locale: translation},
            )
        )
    if not events:
        raise ConnectorError("Piknic HTML schema changed: no upcoming events found")
    return events


def merge_locale_events(*locale_events: list[NormalizedEvent]) -> list[NormalizedEvent]:
    merged: dict[str, NormalizedEvent] = {}
    items = [item for events in locale_events for item in events]
    items.sort(key=lambda item: ("fr" not in item.translations, item.external_id))
    for item in items:
        existing = merged.get(item.external_id)
        if existing is None:
            merged[item.external_id] = item
            continue
        merged[item.external_id] = NormalizedEvent(
            external_id=existing.external_id,
            title=existing.title,
            description=existing.description,
            starts_on=existing.starts_on,
            ends_on=existing.ends_on,
            event_url=existing.event_url,
            venue_name=existing.venue_name,
            address=existing.address,
            borough=existing.borough,
            event_type=existing.event_type,
            audience=existing.audience,
            cost=existing.cost,
            pricing_type=existing.pricing_type,
            price_min=existing.price_min,
            price_max=existing.price_max,
            price_currency=existing.price_currency,
            ticket_url=existing.ticket_url,
            image_url=existing.image_url,
            starts_at=existing.starts_at,
            ends_at=existing.ends_at,
            translations={**existing.translations, **item.translations},
        )
    return sorted(merged.values(), key=lambda event: (event.starts_on, event.external_id))
