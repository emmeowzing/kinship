"""
Project the complete history through the website's approved personal-data boundary.
"""

from __future__ import annotations

from pathlib import Path

from kinship.analysis.history import DateWindow, load_history
from kinship.compiler.timeline import ReviewedSummary, compile_timeline, unique_life_events
from kinship.domain.events import LifeEvent

from scripts.website.models import WebHistoryEvent, WebHistoryReference, WebPerson

# The register repeats the cited detailed death. Its competing 1846–1847
# birth evidence remains separate; a matching year alone is never sufficient.
REVIEWED_SUMMARIES = (
    ReviewedSummary(
        "lifespan:sarah-collier:death_year",
        "Death October 11, 1924 is compiled",
        "sarah-collier",
        "1924-10-11",
        "Death at Carlton, New York, recorded in the cemetery compilation.",
        "S75",
    ),
)


def public_history(root: Path, people: tuple[WebPerson, ...]) -> tuple[WebHistoryEvent, ...]:
    """
    Group equivalent permitted observations and keep all their evidence.

    Args:
        root (Path): Existing archive root, read without changing source records.
        people (tuple[WebPerson, ...]): Already scoped website profiles and independent identities.

    Returns:
        tuple[WebHistoryEvent, ...]: Newest-first observations followed by undated profiles.
    """
    allowed = {row.person.id for row in people if row.profile.search_allowed}
    events = []
    for group in compile_timeline(
        [event for event in load_history(root, include_context=True) if event.person.id in allowed], REVIEWED_SUMMARIES
    ):
        first, *repeats = group
        primary = unique_life_events(tuple(event.record for event in group))[0]
        references = tuple(WebHistoryReference(event.id, event.input, event.record) for event in repeats)
        events.append(WebHistoryEvent(first.id, first.person.id, primary, first.window, first.input, references))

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
