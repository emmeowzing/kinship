"""
Group equivalent timeline observations without discarding their original records.
"""

from __future__ import annotations

import unicodedata

from attrs import evolve, frozen

from kinship.analysis.history import HistoryEvent
from kinship.domain.events import LifeEvent

type EventKey = tuple[str, str, str, str, tuple[str, ...]]


def record_key(record: LifeEvent) -> EventKey:
    """
    Key on wording, date, qualifications and people rather than date alone.

    Args:
        record (LifeEvent): Original reviewed event.

    Returns:
        EventKey: Canonical exact-match key, independent of citation order.
    """

    def normalize(value: str) -> str:
        return " ".join(unicodedata.normalize("NFC", value).casefold().split())

    return (
        normalize(record.date),
        normalize(record.event),
        record.status,
        normalize(record.basis),
        tuple(sorted(set(record.related))),
    )


def unique_life_events(records: tuple[LifeEvent, ...]) -> tuple[LifeEvent, ...]:
    """
    Consolidate identical event descriptions in an individual's detail panel.

    Args:
        records (tuple[LifeEvent, ...]): Already permitted observations in input order.

    Returns:
        tuple[LifeEvent, ...]: Stable first matching rows with combined citations.
    """
    result: dict[EventKey, LifeEvent] = {}
    for record in records:
        if record.context_for:
            continue
        key = record_key(record)
        first = result.get(key, record)
        result[key] = evolve(first, sources=list(dict.fromkeys([*first.sources, *record.sources])))
    return tuple(result.values())


@frozen
class ReviewedSummary:
    """
    Link an explicitly reviewed summary to the canonical dated observation.

    Attributes:
        source_id (str): Summary observation identifier.
        source_basis (str): Expected phrase supporting equivalence.
        person_id (str): Same independently identified person on both sides.
        date (str): Exact date of the detailed record.
        description (str): Exact detailed claim, not merely the year.
        citation (str): Source which supports the equivalence.
    """

    source_id: str
    source_basis: str
    person_id: str
    date: str
    description: str
    citation: str


def compile_timeline(events: list[HistoryEvent], reviewed: tuple[ReviewedSummary, ...] = ()) -> list[tuple[HistoryEvent, ...]]:
    """
    Compile duplicate public cards only, retaining all original source records.

    Args:
        events (list[HistoryEvent]): Already privacy-filtered source observations.
        reviewed (tuple[ReviewedSummary, ...]): Explicit matches, each checked against current evidence.

    Returns:
        list[tuple[HistoryEvent, ...]]: Canonical record first, followed by
            original observations that corroborate or summarize the same event.

    Raises:
        ValueError: A source-only note does not identify exactly one dated event.
    """
    groups: dict[tuple[str, EventKey], list[HistoryEvent]] = {}
    for event in events:
        if event.record.context_for:
            continue
        groups.setdefault((event.person.id, record_key(event.record)), []).append(event)
    for match in reviewed:
        summaries = [
            key
            for key, rows in groups.items()
            if any(
                event.id == match.source_id
                and event.person.id == match.person_id
                and match.source_basis in event.record.basis
                and match.citation in event.record.sources
                for event in rows
            )
        ]
        details = [
            key
            for key, rows in groups.items()
            if any(
                event.person.id == match.person_id
                and event.id.startswith("timeline:")
                and event.record.date == match.date
                and event.record.event == match.description
                and match.citation in event.record.sources
                for event in rows
            )
        ]
        if len(summaries) == len(details) == 1 and summaries[0] != details[0]:
            groups[details[0]].extend(groups.pop(summaries[0]))
    for event in events:
        target = event.record.context_for
        if not target:
            continue
        matches = [
            rows
            for (person_id, _), rows in groups.items()
            if person_id == event.person.id and rows[0].id.startswith("timeline:") and rows[0].record.date == target
        ]
        if len(matches) != 1:
            raise ValueError(f"Source-only note {event.id} must identify one dated event.")
        matches[0].append(event)
    return [tuple(group) for group in groups.values()]
