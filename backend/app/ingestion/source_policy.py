from dataclasses import dataclass
from enum import StrEnum


class SourceRole(StrEnum):
    DIRECT = "direct"
    TERRITORIAL_AGGREGATOR = "territorial_aggregator"
    CONTROL = "control"


@dataclass(frozen=True)
class SourcePolicy:
    role: SourceRole
    publication_priority: int
    overlap_scope: str
    rationale: str


# Lower priorities win when a future catalogue resolver has several provenances.
SOURCE_POLICIES: dict[str, SourcePolicy] = {
    "ville-montreal-evenements-publics": SourcePolicy(
        role=SourceRole.DIRECT,
        publication_priority=20,
        overlap_scope="Municipal activities published by Ville de Montreal",
        rationale="Official municipal feed; authoritative inside its declared scope.",
    ),
    "piknic-electronik": SourcePolicy(
        role=SourceRole.DIRECT,
        publication_priority=10,
        overlap_scope="Piknic Electronik and OFF Piknic programming",
        rationale="Organizer source; preferred over venue and territorial aggregators.",
    ),
    "quartier-des-spectacles": SourcePolicy(
        role=SourceRole.TERRITORIAL_AGGREGATOR,
        publication_priority=60,
        overlap_scope="Events presented in the Quartier des spectacles territory",
        rationale="Useful territorial coverage, but direct organizers remain authoritative.",
    ),
}


def policy_for(source_slug: str) -> SourcePolicy:
    try:
        return SOURCE_POLICIES[source_slug]
    except KeyError as exc:
        raise KeyError(f"Missing source policy for connector {source_slug!r}") from exc
