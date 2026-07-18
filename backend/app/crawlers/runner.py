from dataclasses import dataclass

from scrapy import signals
from scrapy.crawler import CrawlerProcess
from scrapy.http import Response
from scrapy.settings import Settings

from app.connectors.base import NormalizedEvent
from app.connectors.piknic_electronik import SOURCE_FEEDS
from app.crawlers.spiders.piknic import PiknicSpider


@dataclass
class CrawlOutput:
    items: list[NormalizedEvent]
    responses: list[tuple[str, int, bytes, str]]


def crawl_piknic() -> CrawlOutput:
    settings = Settings()
    settings.setmodule("app.crawlers.settings")
    process = CrawlerProcess(settings)
    crawler = process.create_crawler(PiknicSpider)
    items: list[NormalizedEvent] = []
    responses: list[tuple[str, int, bytes, str]] = []

    def collect_item(item, response, spider) -> None:
        items.append(item)

    def collect_response(response: Response, request, spider) -> None:
        if response.url not in SOURCE_FEEDS.values():
            return
        content_type = response.headers.get(b"Content-Type", b"text/html").decode()
        responses.append((response.url, response.status, response.body, content_type))

    crawler.signals.connect(collect_item, signal=signals.item_scraped)
    crawler.signals.connect(collect_response, signal=signals.response_received)
    process.crawl(crawler)
    process.start()
    return CrawlOutput(items=items, responses=responses)
