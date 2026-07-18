import json
from datetime import date, timedelta
from pathlib import Path

import pytest
from app.connectors.base import NormalizedEvent, NormalizedTranslation
from app.crawlers.runner import CrawlOutput
from app.ingestion.connectors import (
    CONNECTORS,
    MontrealConnector,
    PiknicConnector,
    QuartierSpectaclesConnector,
)
from app.ingestion.contracts import TRACKED_FIELDS, enforce_batch_contract
from app.ingestion.source_policy import SOURCE_POLICIES


def _montreal_batch():
    starts_on = date.today() + timedelta(days=1)
    payload = (
        "titre,url_fiche,date_debut,cout\n"
        f"Contract event,https://example.com/montreal,{starts_on.isoformat()},Gratuit\n"
    ).encode()
    return MontrealConnector(payload=payload).collect()


def _piknic_batch():
    event = NormalizedEvent(
        external_id="contract-piknic",
        title="Piknic contract event",
        description="Lineup",
        starts_on=date.today() + timedelta(days=1),
        ends_on=None,
        event_url="https://piknicelectronik.com/fr/prog-complete",
        venue_name="Parc Jean-Drapeau",
        address="Parc Jean-Drapeau, Montreal, QC",
        borough="Ville-Marie",
        event_type="Musique electronique",
        audience="Tous publics",
        cost=None,
        pricing_type="paid",
        ticket_url="https://tickets.example.com",
        translations={
            "fr": NormalizedTranslation(
                title="Événement Piknic",
                description="Programmation",
                event_url="https://piknicelectronik.com/fr/prog-complete",
            ),
            "en": NormalizedTranslation(
                title="Piknic event",
                description="Lineup",
                event_url="https://piknicelectronik.com/en/full-lineup",
            ),
        },
    )
    output = CrawlOutput(
        items=[event],
        responses=[
            (
                "https://piknicelectronik.com/fr/prog-complete",
                200,
                b"fr",
                "text/html",
            ),
            (
                "https://piknicelectronik.com/en/full-lineup",
                200,
                b"en",
                "text/html",
            ),
        ],
        errors=[],
        duration_ms=1,
    )
    return PiknicConnector().batch_from_output(output)


def _qds_payload(locale: str) -> bytes:
    fixture = Path(__file__).parent / "fixtures" / f"qds_{locale}.json"
    data = json.loads(fixture.read_bytes())
    template = data["results"][0]["hits"][0]
    data["results"][0]["hits"] = [
        {**template, "objectID": str(9000 + index), "startDate": template["startDate"] + index}
        for index in range(100)
    ]
    data["results"][0]["nbHits"] = 100
    return json.dumps(data).encode()


def _qds_batch():
    return QuartierSpectaclesConnector(
        payloads={locale: _qds_payload(locale) for locale in ("fr", "en")}
    ).collect()


CASES = {
    MontrealConnector.definition.slug: _montreal_batch,
    PiknicConnector.definition.slug: _piknic_batch,
    QuartierSpectaclesConnector.definition.slug: _qds_batch,
}


def test_every_registered_connector_has_a_contract_fixture() -> None:
    assert set(CASES) == set(CONNECTORS)


def test_every_registered_connector_has_a_source_policy() -> None:
    assert set(SOURCE_POLICIES) == set(CONNECTORS)


@pytest.mark.parametrize("slug", sorted(CASES))
def test_connector_contract_fixture_is_compliant(slug: str) -> None:
    connector = CONNECTORS[slug]()
    batch = enforce_batch_contract(connector.definition, CASES[slug]())

    assert not [issue for issue in batch.issues if issue.severity == "error"]
    assert batch.responses
    assert batch.records
    for record in batch.records:
        assert set(record.origins()) == set(TRACKED_FIELDS)
