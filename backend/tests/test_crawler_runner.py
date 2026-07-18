from datetime import date

import scrapy
from app.connectors.base import NormalizedEvent
from app.crawlers.runner import SpiderJob, crawl_spiders


def _event(name: str) -> NormalizedEvent:
    return NormalizedEvent(
        external_id=name,
        title=name,
        description=None,
        starts_on=date(2026, 7, 20),
        ends_on=None,
        event_url=f"https://example.com/{name}",
        venue_name=None,
        address=None,
        borough=None,
        event_type=None,
        audience=None,
        cost=None,
    )


class FirstSpider(scrapy.Spider):
    name = "foundation-first"

    async def start(self):
        yield _event("first")


class SecondSpider(scrapy.Spider):
    name = "foundation-second"

    async def start(self):
        yield _event("second")


def test_multiple_spiders_share_one_reactor_and_keep_separate_outputs() -> None:
    outputs = crawl_spiders(
        [
            SpiderJob(key="first", spider_class=FirstSpider),
            SpiderJob(key="second", spider_class=SecondSpider),
        ]
    )

    assert [item.external_id for item in outputs["first"].items] == ["first"]
    assert [item.external_id for item in outputs["second"].items] == ["second"]
    assert outputs["first"].errors == []
    assert outputs["second"].errors == []
