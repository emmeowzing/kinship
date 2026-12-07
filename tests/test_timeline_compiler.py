"""
Verify that timeline compilation retains conflicts, people and provenance.
"""

from kinship.analysis.history import HistoryEvent, date_window
from kinship.compiler.timeline import compile_timeline, unique_life_events
from kinship.domain.events import LifeEvent
from kinship.domain.people import Person


def test_compiler_groups_exact_claims_but_not_different_events_or_conflicts() -> None:
    """
    Exercise repeated claims with separate citation sets and independently held facts.

    Returns:
        None: Only exact equivalents combine, and their source records remain addressable.
    """
    a = Person("a", "A", "both", "", "unresolved")
    b = Person("b", "B", "both", "", "unresolved")
    records = (
        LifeEvent("1924-10-11", "Death recorded.", "inferred", ["S01"]),
        LifeEvent("1924-10-11", "death  recorded.", "inferred", ["S02", "S01"]),
        LifeEvent("1924-10-11", "Burial recorded.", "inferred", ["S01"]),
        LifeEvent("1924-10-11", "Death recorded.", "recorded", ["S01"]),
        LifeEvent("1924", "Death recorded.", "inferred", ["S01"]),
        LifeEvent("1924-10-11", "Death recorded.", "inferred", ["S01"], "Conflict with another record."),
    )
    events = [HistoryEvent(f"event:{i}", a, record, date_window(record.date), f"timelines.json#a/{i}") for i, record in enumerate(records)]
    other = HistoryEvent("event:b", b, records[0], date_window(records[0].date), "timelines.json#b/0")
    result = compile_timeline([*events, other])
    assert result[0] == tuple(events[:2])
    assert result[1:] == [(event,) for event in [*events[2:], other]]
    unique = unique_life_events(records)
    assert unique[0].sources == ["S01", "S02"]
    assert unique[1:] == records[2:]
    assert records[0].sources == ["S01"]
