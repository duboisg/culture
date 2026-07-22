from datetime import date
from pathlib import Path

import httpx
from app.connectors.montreal_open_data import parse_events
from app.ingestion.connectors import MontrealConnector, get_with_status_retries


class _Response:
    def __init__(self, status_code: int):
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(str(self.status_code))


class _Client:
    def __init__(self, statuses: list[int]):
        self.responses = [_Response(status) for status in statuses]
        self.calls = 0

    def get(self, _url: str):
        response = self.responses[self.calls]
        self.calls += 1
        return response


def test_parse_events_keeps_only_horizon() -> None:
    payload = (Path(__file__).parent / "fixtures" / "montreal_events.csv").read_bytes()

    events = parse_events(payload, today=date(2026, 7, 17), horizon_days=14)

    assert [event.title for event in events] == ["Concert du quartier", "Atelier famille"]
    assert events[0].venue_name == "Maison de la culture"
    assert events[0].address == "6707 avenue de Lorimier, H2G2P8"


def test_parse_events_repairs_source_mojibake() -> None:
    payload = (
        "titre,url_fiche,date_debut\n"
        'Jeux dâÃ©checs gÃ©ants,https://montreal.ca/evenements/echecs,2026-07-20\n'
    ).encode()

    events = parse_events(payload, today=date(2026, 7, 17), horizon_days=14)

    assert events[0].title == "Jeux d'échecs géants"


def test_http_download_retries_transient_forbidden(monkeypatch) -> None:
    monkeypatch.setattr("app.ingestion.connectors.sleep", lambda _seconds: None)
    client = _Client([403, 403, 200])

    response = get_with_status_retries(client, "https://example.com/events.csv")

    assert response.status_code == 200
    assert client.calls == 3


def test_montreal_outage_degrades_without_replacing_catalog(monkeypatch) -> None:
    def unavailable(*_args, **_kwargs):
        raise httpx.ConnectError("temporary outage")

    monkeypatch.setattr("app.ingestion.connectors.get_with_status_retries", unavailable)

    batch = MontrealConnector().collect()

    assert batch.records == ()
    assert batch.issues[0].code == "source_unavailable"
