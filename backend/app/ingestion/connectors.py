from dataclasses import dataclass
from time import sleep

import httpx

from app.connectors.montreal_open_data import (
    CONNECTOR_VERSION,
    SOURCE_FEED,
    SOURCE_HOMEPAGE,
    SOURCE_NAME,
    SOURCE_SLUG,
    parse_events,
)
from app.connectors.piknic_electronik import (
    CONNECTOR_VERSION as PIKNIC_CONNECTOR_VERSION,
)
from app.connectors.piknic_electronik import SOURCE_FEEDS as PIKNIC_SOURCE_FEEDS
from app.connectors.piknic_electronik import SOURCE_HOMEPAGE as PIKNIC_SOURCE_HOMEPAGE
from app.connectors.piknic_electronik import SOURCE_NAME as PIKNIC_SOURCE_NAME
from app.connectors.piknic_electronik import SOURCE_SLUG as PIKNIC_SOURCE_SLUG
from app.connectors.piknic_electronik import merge_locale_events
from app.connectors.quartier_spectacles import (
    ALGOLIA_APPLICATION_ID,
    ALGOLIA_ENDPOINT,
    algolia_search_key,
    build_query_payload,
)
from app.connectors.quartier_spectacles import (
    CONNECTOR_VERSION as QDS_CONNECTOR_VERSION,
)
from app.connectors.quartier_spectacles import SOURCE_CALENDARS as QDS_SOURCE_CALENDARS
from app.connectors.quartier_spectacles import SOURCE_HOMEPAGE as QDS_SOURCE_HOMEPAGE
from app.connectors.quartier_spectacles import SOURCE_NAME as QDS_SOURCE_NAME
from app.connectors.quartier_spectacles import SOURCE_SLUG as QDS_SOURCE_SLUG
from app.connectors.quartier_spectacles import (
    merge_locale_events as merge_qds_locale_events,
)
from app.connectors.quartier_spectacles import (
    parse_response as parse_qds_response,
)
from app.ingestion.contracts import (
    CollectedResponse,
    CollectionBatch,
    ConnectorCapabilities,
    ConnectorDefinition,
    ExtractedRecord,
    FieldOrigin,
    RecordIssue,
)

USER_AGENT = "CultureMontrealBot/0.1 (+https://github.com/duboisg/culture)"
TRANSIENT_HTTP_STATUSES = {403, 408, 425, 429, 500, 502, 503, 504}


def get_with_status_retries(client: httpx.Client, url: str, *, attempts: int = 3):
    for attempt in range(attempts):
        response = client.get(url)
        if response.status_code not in TRANSIENT_HTTP_STATUSES or attempt == attempts - 1:
            response.raise_for_status()
            return response
        sleep(2**attempt)
    raise RuntimeError("HTTP retry loop ended unexpectedly")


@dataclass
class MontrealConnector:
    payload: bytes | None = None

    definition = ConnectorDefinition(
        slug=SOURCE_SLUG,
        name=SOURCE_NAME,
        homepage_url=SOURCE_HOMEPAGE,
        feed_url=SOURCE_FEED,
        connector_type="csv",
        version=CONNECTOR_VERSION,
        capabilities=ConnectorCapabilities(
            locales=("fr",),
            pricing="partial",
            pagination="complete-feed",
            expected_min_records=1,
            frequency_minutes=1440,
            collection_method="http",
        ),
    )

    def collect(self) -> CollectionBatch:
        status = 200
        content_type = "text/csv"
        payload = self.payload
        if payload is None:
            try:
                with httpx.Client(
                    timeout=30,
                    follow_redirects=True,
                    headers={"User-Agent": USER_AGENT},
                ) as client:
                    response = get_with_status_retries(client, self.definition.feed_url)
                    payload = response.content
                    status = response.status_code
                    content_type = response.headers.get("content-type", content_type)
            except httpx.HTTPError as exc:
                return CollectionBatch(
                    responses=(),
                    records=(),
                    issues=(
                        RecordIssue(
                            code="source_unavailable",
                            message=f"Montreal source unavailable after retries: {exc}",
                        ),
                    ),
                )
        try:
            events = parse_events(payload)
            issues = ()
        except Exception as exc:
            events = []
            issues = (
                RecordIssue(
                    code="extraction_failed",
                    message=f"Montreal parser failed: {exc}",
                ),
            )
        if not events and not issues:
            issues = (
                RecordIssue(
                    code="empty_extraction",
                    message="Montreal source returned no events in its expected horizon",
                ),
            )
        records = tuple(
            ExtractedRecord(
                event=event,
                locale="fr",
                field_origins={
                    "status": FieldOrigin.INFERRED,
                    "pricing_type": (
                        FieldOrigin.INFERRED
                        if event.pricing_type != "unknown"
                        else FieldOrigin.MISSING
                    ),
                },
            )
            for event in events
        )
        return CollectionBatch(
            responses=(
                CollectedResponse(
                    url=self.definition.feed_url,
                    status=status,
                    content_type=content_type,
                    body=payload,
                    locale="fr",
                ),
            ),
            records=records,
            issues=issues,
        )


@dataclass
class PiknicConnector:
    from app.crawlers.spiders.piknic import PiknicSpider

    spider_class = PiknicSpider
    response_urls = tuple(PIKNIC_SOURCE_FEEDS.values())
    definition = ConnectorDefinition(
        slug=PIKNIC_SOURCE_SLUG,
        name=PIKNIC_SOURCE_NAME,
        homepage_url=PIKNIC_SOURCE_HOMEPAGE,
        feed_url=PIKNIC_SOURCE_FEEDS["fr"],
        connector_type="scrapy-html",
        version=PIKNIC_CONNECTOR_VERSION,
        capabilities=ConnectorCapabilities(
            locales=("fr", "en"),
            pricing="partial",
            pagination="embedded-season",
            expected_min_records=1,
            frequency_minutes=1440,
            collection_method="scrapy",
        ),
    )

    def collect(self) -> CollectionBatch:
        from app.crawlers.runner import crawl_piknic

        return self.batch_from_output(crawl_piknic())

    def batch_from_output(self, output) -> CollectionBatch:
        if len(output.responses) != len(PIKNIC_SOURCE_FEEDS):
            raise RuntimeError("Piknic crawl did not return both language pages")
        locale_by_url = {url: locale for locale, url in PIKNIC_SOURCE_FEEDS.items()}
        responses = tuple(
            CollectedResponse(
                url=url,
                status=status,
                content_type=content_type,
                body=body,
                locale=locale_by_url.get(url),
            )
            for url, status, body, content_type in output.responses
        )
        merged_events = merge_locale_events(output.items)
        issues = tuple(
            RecordIssue(code="extraction_failed", message=message) for message in output.errors
        )
        if not merged_events and not issues:
            issues = (
                RecordIssue(
                    code="empty_extraction",
                    message="Piknic source returned no upcoming events",
                ),
            )
        records = tuple(
            ExtractedRecord(
                event=event,
                field_origins={
                    "title": FieldOrigin.INFERRED,
                    "description": FieldOrigin.INFERRED,
                    "venue": FieldOrigin.INFERRED,
                    "address": FieldOrigin.INFERRED,
                    "borough": FieldOrigin.INFERRED,
                    "event_type": FieldOrigin.INFERRED,
                    "audience": FieldOrigin.INFERRED,
                    "status": FieldOrigin.INFERRED,
                    "pricing_type": FieldOrigin.INFERRED,
                    "price_currency": (
                        FieldOrigin.INFERRED
                        if event.price_currency
                        else FieldOrigin.MISSING
                    ),
                },
            )
            for event in merged_events
        )
        return CollectionBatch(responses=responses, records=records, issues=issues)


@dataclass
class QuartierSpectaclesConnector:
    payloads: dict[str, bytes] | None = None

    definition = ConnectorDefinition(
        slug=QDS_SOURCE_SLUG,
        name=QDS_SOURCE_NAME,
        homepage_url=QDS_SOURCE_HOMEPAGE,
        feed_url=ALGOLIA_ENDPOINT,
        connector_type="algolia-json",
        version=QDS_CONNECTOR_VERSION,
        capabilities=ConnectorCapabilities(
            locales=("fr", "en"),
            pricing="exact",
            pagination="28-day-windows",
            expected_min_records=100,
            frequency_minutes=1440,
            collection_method="http",
            volume_baseline_min=100,
        ),
    )

    def collect(self) -> CollectionBatch:
        responses = []
        localized_events = []
        issues = []
        payloads = self.payloads or {}
        for locale in QDS_SOURCE_CALENDARS:
            payload = payloads.get(locale)
            status = 200
            content_type = "application/json"
            if payload is None:
                with httpx.Client(
                    timeout=60,
                    follow_redirects=True,
                    headers={
                        "User-Agent": USER_AGENT,
                        "X-Algolia-Application-Id": ALGOLIA_APPLICATION_ID,
                        "X-Algolia-API-Key": algolia_search_key(),
                    },
                ) as client:
                    response = client.post(
                        ALGOLIA_ENDPOINT,
                        json=build_query_payload(locale),
                    )
                    response.raise_for_status()
                    payload = response.content
                    status = response.status_code
                    content_type = response.headers.get("content-type", content_type)
            responses.append(
                CollectedResponse(
                    url=f"{ALGOLIA_ENDPOINT}#{locale}",
                    status=status,
                    content_type=content_type,
                    body=payload,
                    locale=locale,
                )
            )
            try:
                localized_events.append(parse_qds_response(payload, locale=locale))
            except Exception as exc:
                localized_events.append([])
                issues.append(
                    RecordIssue(
                        code="extraction_failed",
                        message=f"QDS {locale} parser failed: {exc}",
                    )
                )

        merged_events = merge_qds_locale_events(*localized_events)
        if not merged_events and not issues:
            issues.append(
                RecordIssue(
                    code="empty_extraction",
                    message="QDS source returned no upcoming events",
                )
            )
        records = tuple(
            ExtractedRecord(
                event=event,
                field_origins={
                    "address": FieldOrigin.MISSING,
                    "borough": FieldOrigin.INFERRED,
                    "organizer": FieldOrigin.MISSING,
                    "coordinates": FieldOrigin.MISSING,
                    "status": (
                        FieldOrigin.INFERRED
                        if event.status == "scheduled"
                        else FieldOrigin.NATIVE
                    ),
                    "price_text": (
                        FieldOrigin.INFERRED if event.cost else FieldOrigin.MISSING
                    ),
                },
            )
            for event in merged_events
        )
        return CollectionBatch(
            responses=tuple(responses),
            records=records,
            issues=tuple(issues),
        )


CONNECTORS = {
    MontrealConnector.definition.slug: MontrealConnector,
    PiknicConnector.definition.slug: PiknicConnector,
    QuartierSpectaclesConnector.definition.slug: QuartierSpectaclesConnector,
}
