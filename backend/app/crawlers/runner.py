from collections.abc import Iterable
from dataclasses import dataclass
from time import monotonic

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
    errors: list[str]
    duration_ms: int


@dataclass(frozen=True)
class SpiderJob:
    key: str
    spider_class: type
    response_urls: tuple[str, ...] = ()


def crawl_spiders(jobs: Iterable[SpiderJob]) -> dict[str, CrawlOutput]:
    settings = Settings()
    settings.setmodule("app.crawlers.settings")
    process = CrawlerProcess(settings)
    outputs: dict[str, CrawlOutput] = {}
    started_at: dict[str, float] = {}

    for job in jobs:
        crawler = process.create_crawler(job.spider_class)
        output = CrawlOutput(items=[], responses=[], errors=[], duration_ms=0)
        outputs[job.key] = output
        observed_urls = set(job.response_urls)

        def spider_opened(spider, *, key=job.key) -> None:
            started_at[key] = monotonic()

        def spider_closed(spider, reason, *, key=job.key, result=output) -> None:
            started = started_at.get(key)
            if started is not None:
                result.duration_ms = int((monotonic() - started) * 1000)

        def collect_item(item, response, spider, *, result=output) -> None:
            result.items.append(item)

        def collect_response(
            response: Response,
            request,
            spider,
            *,
            result=output,
            allowed_urls=observed_urls,
        ) -> None:
            if allowed_urls and response.url not in allowed_urls:
                return
            content_type = response.headers.get(b"Content-Type", b"text/html").decode()
            result.responses.append(
                (response.url, response.status, response.body, content_type)
            )

        def collect_error(failure, response: Response, spider, *, result=output) -> None:
            result.errors.append(f"{response.url}: {failure.value}")

        crawler.signals.connect(spider_opened, signal=signals.spider_opened, weak=False)
        crawler.signals.connect(spider_closed, signal=signals.spider_closed, weak=False)
        crawler.signals.connect(collect_item, signal=signals.item_scraped, weak=False)
        crawler.signals.connect(
            collect_response, signal=signals.response_received, weak=False
        )
        crawler.signals.connect(collect_error, signal=signals.spider_error, weak=False)
        process.crawl(crawler)

    process.start()
    return outputs


def crawl_spider(spider_class, *, response_urls: Iterable[str] = ()) -> CrawlOutput:
    job = SpiderJob(key="single", spider_class=spider_class, response_urls=tuple(response_urls))
    return crawl_spiders([job])[job.key]


def crawl_piknic() -> CrawlOutput:
    return crawl_spider(PiknicSpider, response_urls=SOURCE_FEEDS.values())
