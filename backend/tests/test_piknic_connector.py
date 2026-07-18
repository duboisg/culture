import json
from datetime import date

from app.connectors.piknic_electronik import merge_locale_events, parse_response
from scrapy.http import HtmlResponse


def _response(locale: str, category: str, artist_path: str, ticket: bool) -> HtmlResponse:
    ticket_html = (
        '<a href="https://billets.piknicelectronik.com/shop?ec=PIKNIC260719">Billets</a>'
        if ticket
        else ""
    )
    html = f"""
    <html><body><details><div><summary>
      <div>dim. 19 juil.</div><span class="ml-40 opacity-50">{category}</span>
    </summary>{ticket_html}</div><div>
      <a href="/{locale}/{artist_path}/mandragora">
        <div><img src="/artist.jpg"></div><div>Mandragora</div><div>19H30</div>
      </a>
    </div></details></body></html>
    """
    return HtmlResponse(
        url=f"https://piknicelectronik.com/{locale}/lineup",
        body=html.encode(),
        encoding="utf-8",
    )


def test_parse_and_merge_bilingual_paid_event() -> None:
    french = parse_response(
        _response("fr", "Piknic", "artistes", True), locale="fr", today=date(2026, 7, 18)
    )
    english = parse_response(
        _response("en", "Piknic", "artists", True), locale="en", today=date(2026, 7, 18)
    )

    merged = merge_locale_events(french, english)

    assert len(merged) == 1
    assert merged[0].external_id == "PIKNIC260719"
    assert merged[0].pricing_type == "paid"
    assert merged[0].price_currency == "CAD"
    assert set(merged[0].translations) == {"fr", "en"}
    assert merged[0].image_url == "https://piknicelectronik.com/artist.jpg"


def test_petit_piknic_is_structurally_free() -> None:
    events = parse_response(
        _response("fr", "PETIT PIKNIC", "artistes", False),
        locale="fr",
        today=date(2026, 7, 18),
    )

    assert events[0].pricing_type == "free"
    assert events[0].cost == "Gratuit"
    assert events[0].ticket_url is None


def test_hydration_data_includes_non_rendered_months_and_merges_stages() -> None:
    data = {
        "entry": {
            "editions": [
                {
                    "id": "piknic",
                    "singleLineTitle": "Piknic",
                    "programGroups": [
                        {
                            "programs": [
                                {
                                    "startDate": "2026-09-06T20:00:00+00:00",
                                    "ticketsUrl": "https://tickets.test/?ec=PIKNIC260906",
                                    "shows": [
                                        {
                                            "title": "Artist One",
                                            "startDate": "2026-09-06T22:00:00+00:00",
                                            "artists": [{"image": [{"url": "https://img.test/one.jpg"}]}],
                                        }
                                    ],
                                },
                                {
                                    "startDate": "2026-09-06T20:00:00+00:00",
                                    "ticketsUrl": "https://tickets.test/?ec=PIKNIC260906",
                                    "shows": [
                                        {
                                            "title": "Artist Two",
                                            "startDate": "2026-09-07T00:00:00+00:00",
                                            "artists": [],
                                        }
                                    ],
                                },
                            ]
                        }
                    ],
                }
            ]
        }
    }
    html = f'<script type="application/json">{json.dumps(data)}</script>'
    response = HtmlResponse(
        url="https://piknicelectronik.com/fr/prog-complete",
        body=html.encode(),
        encoding="utf-8",
    )

    events = parse_response(response, locale="fr", today=date(2026, 7, 18))

    assert len(events) == 1
    assert events[0].external_id == "2026-09-06:piknic"
    assert events[0].starts_on == date(2026, 9, 6)
    assert events[0].title == "Piknic: Artist One, Artist Two"
    assert "18:00" in events[0].description
    assert "20:00" in events[0].description
