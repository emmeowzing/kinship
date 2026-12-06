"""
Project the complete history through the website's approved personal-data boundary.
"""

from __future__ import annotations

from pathlib import Path

from kinship.analysis.history import DateWindow, load_history
from kinship.domain.events import LifeEvent

from scripts.website.models import WebHistoryEvent, WebPerson


def public_history(root: Path, people: tuple[WebPerson, ...]) -> tuple[WebHistoryEvent, ...]:
    """
    Keep every permitted observation and one undated placeholder per name-only person.

    Args:
        root (Path): Existing archive root, read without changing source records.
        people (tuple[WebPerson, ...]): Already scoped website profiles and independent identities.

    Returns:
        tuple[WebHistoryEvent, ...]: Newest-first observations followed by undated profiles.
    """
    allowed = {row.person.id for row in people if row.profile.search_allowed}
    events = [
        WebHistoryEvent(event.id, event.person.id, event.record, event.window, event.input)
        for event in load_history(root)
        if event.person.id in allowed
    ]

    # Rebuild restricted placeholders rather than copying any hidden dates or narrative.
    for row in people:
        if row.person.id in allowed:
            continue
        events.append(
            WebHistoryEvent(
                f"profile:{row.person.id}",
                row.person.id,
                LifeEvent("Undated", "Only approved names and recorded relationships are shown for this person.", row.person.status),
                DateWindow(None, None, "undated"),
                "",
            )
        )
    names = {row.person.id: row.person.name.casefold() for row in people}
    return tuple(
        sorted(events, key=lambda event: (event.window.anchor is None, -(event.window.anchor or 0), names[event.person_id], event.id))
    )
