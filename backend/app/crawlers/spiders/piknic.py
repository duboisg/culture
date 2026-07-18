import scrapy

from app.connectors.piknic_electronik import SOURCE_FEEDS, parse_response


class PiknicSpider(scrapy.Spider):
    name = "piknic"
    allowed_domains = ["piknicelectronik.com"]

    async def start(self):
        for locale, url in SOURCE_FEEDS.items():
            yield scrapy.Request(url, callback=self.parse, cb_kwargs={"locale": locale})

    def parse(self, response, locale: str):
        yield from parse_response(response, locale=locale)
