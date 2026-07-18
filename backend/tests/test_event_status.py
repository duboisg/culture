from datetime import UTC, date, datetime, timedelta

from app.connectors.base import NormalizedEvent
from app.connectors.montreal_open_data import parse_events
from app.db import Base
from app.models import Event, Source
from app.services.ingestion import _upsert_events
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session


def test_montreal_promotes_cancellation_without_matching_conditions() -> None:
    payload = (
        "titre,url_fiche,description,date_debut\n"
        "ANNULÉ - Conseil,https://montreal.ca/evenements/conseil,,2026-07-20\n"
        'Parade,https://montreal.ca/evenements/parade,"Annulé en cas de pluie",2026-07-21\n'
        "Reporté - Audience,https://montreal.ca/evenements/audience,,2026-07-22\n"
    ).encode()

    events = parse_events(payload, today=date(2026, 7, 18), horizon_days=14)

    assert [event.status for event in events] == ["cancelled", "scheduled", "postponed"]


def test_missing_upcoming_event_is_retained_as_unavailable() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    first_seen = datetime(2026, 7, 18, tzinfo=UTC)
    item = NormalizedEvent(
        external_id="event-1",
        title="Visible event",
        description=None,
        starts_on=(first_seen + timedelta(days=2)).date(),
        ends_on=None,
        event_url="https://example.com/event-1",
        venue_name=None,
        address=None,
        borough=None,
        event_type=None,
        audience=None,
        cost=None,
    )

    with Session(engine) as session:
        source = Source(
            slug="volatile-source",
            name="Volatile source",
            homepage_url="https://example.com",
            feed_url="https://example.com/events",
            connector_type="test",
        )
        session.add(source)
        session.flush()
        _upsert_events(session, source, [item], first_seen)
        session.commit()

        _upsert_events(session, source, [], first_seen + timedelta(days=1))
        session.commit()

        event = session.scalar(select(Event).where(Event.external_id == "event-1"))
        assert event is not None
        assert event.status == "unavailable"
