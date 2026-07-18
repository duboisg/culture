import hashlib
from datetime import date


def event_identity_key(title: str, starts_on: date, venue_name: str | None) -> str:
    material = "|".join(
        (
            title.casefold().strip(),
            starts_on.isoformat(),
            (venue_name or "").casefold().strip(),
        )
    )
    return hashlib.sha256(material.encode()).hexdigest()
