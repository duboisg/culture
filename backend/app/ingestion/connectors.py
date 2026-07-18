from dataclasses import dataclass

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
            with httpx.Client(
                timeout=30,
                follow_redirects=True,
                headers={"User-Agent": USER_AGENT},
            ) as client:
                response = client.get(self.definition.feed_url)
                response.raise_for_status()
                payload = response.content
                status = response.status_code
                content_type = response.headers.get("content-type", content_type)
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


CONNECTORS = {
    MontrealConnector.definition.slug: MontrealConnector,
    PiknicConnector.definition.slug: PiknicConnector,
}
