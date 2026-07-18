import json
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs

import pytest
from app.connectors.base import ConnectorError
from app.connectors.quartier_spectacles import (
    algolia_search_key,
    build_query_payload,
    merge_locale_events,
    parse_response,
)

FIXTURES = Path(__file__).parent / "fixtures"


def _fixture(locale: str) -> bytes:
    return (FIXTURES / f"qds_{locale}.json").read_bytes()


def test_parse_and_merge_qds_bilingual_occurrences() -> None:
    french = parse_response(_fixture("fr"), locale="fr")
    english = parse_response(_fixture("en"), locale="en")

    events = merge_locale_events(french, english)

    assert len(events) == 2
    paid = events[0]
    assert paid.external_id == "9001"
    assert paid.starts_on == date(2026, 7, 20)
    assert paid.starts_at.hour == 20
    assert paid.description == "Un concert bilingue."
    assert paid.pricing_type == "paid"
    assert paid.price_min == "20.00"
    assert paid.price_max == "25.50"
    assert paid.price_currency == "CAD"
    assert paid.cost == "20,00 $ - 25,50 $"
    assert paid.venue_name == "Club Soda"
    assert paid.borough == "Ville-Marie"
    assert set(paid.translations) == {"fr", "en"}
    assert paid.translations["en"].title == "Quartier Concert"

    cancelled = events[1]
    assert cancelled.pricing_type == "free"
    assert cancelled.cost == "Gratuit"
    assert cancelled.status == "cancelled"


def test_query_payload_covers_horizon_with_bounded_windows() -> None:
    payload = build_query_payload("fr", today=date(2026, 7, 18), horizon_days=365)

    assert len(payload["requests"]) == 14
    assert {request["indexName"] for request in payload["requests"]} == {"prod_event_fr"}
    first = parse_qs(payload["requests"][0]["params"])
    last = parse_qs(payload["requests"][-1]["params"])
    assert first["hitsPerPage"] == ["1000"]
    assert json.loads(first["numericFilters"][0])[0].startswith("startDate>=")
    assert json.loads(last["numericFilters"][0])[1].startswith("startDate<")


def test_parser_rejects_a_window_over_algolia_limit() -> None:
    payload = json.loads(_fixture("fr"))
    payload["results"][0]["nbHits"] = 1001

    with pytest.raises(ConnectorError, match="pagination limit"):
        parse_response(json.dumps(payload).encode(), locale="fr")


def test_live_collection_requires_search_key(monkeypatch) -> None:
    monkeypatch.delenv("QDS_ALGOLIA_SEARCH_KEY", raising=False)

    with pytest.raises(ConnectorError, match="QDS_ALGOLIA_SEARCH_KEY"):
        algolia_search_key()
