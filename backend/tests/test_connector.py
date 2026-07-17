from datetime import date
from pathlib import Path

from app.connectors.montreal_open_data import parse_events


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
