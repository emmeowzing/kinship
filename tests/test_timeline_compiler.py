"""
Verify that timeline compilation retains conflicts, people and provenance.
"""

from kinship.analysis.history import HistoryEvent, date_window
from kinship.compiler.timeline import chronological_life_events, compile_timeline, unique_life_events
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


def test_nearby_vital_duplicates_require_equivalent_claims_and_shared_citations() -> None:
    """
    Keep dates, distinct events, and unresolved evidence without transitive merges.

    Returns:
        None: A two-day repeat collapses, but other adjacent records remain.
    """
    person = Person("a", "A", "both", "", "unresolved")
    records = (
        LifeEvent("2026-10-15", "Died at age 75.", "recorded", ["S09"]),
        LifeEvent("2026-10-17", "died at age 75.", "recorded", ["S09", "S11"]),
        LifeEvent("2026-10-17", "Died at age 75.", "recorded", ["S09"]),
        LifeEvent("2026-10-18", "Died at age 75.", "recorded", ["S12"]),
        LifeEvent("2026-10-19", "Died at age 75.", "recorded", ["S09"]),
        LifeEvent("2026-10-16", "Death notice published.", "recorded", ["S09"]),
        LifeEvent("2026-10-17", "Funeral held.", "recorded", ["S09"]),
        LifeEvent("2026-10-18", "Burial recorded.", "recorded", ["S09"]),
    )
    events = [HistoryEvent(f"event:{i}", person, record, date_window(record.date), str(i)) for i, record in enumerate(records)]
    assert compile_timeline(events) == [tuple(events[:3]), *((event,) for event in events[3:])]
    compiled = unique_life_events(records)
    assert compiled[0].date == "2026-10-15"
    assert "2026-10-17" in compiled[0].basis
    assert compiled[0].sources == ["S09", "S11"]
    assert compiled[1:] == records[3:]


def test_relationship_only_obituary_note_is_not_a_life_event() -> None:
    """
    Keep actual death or other dated facts beside the omitted relationship note.

    Returns:
        None: The raw record remains available but isn't emitted as a card.
    """
    omitted = LifeEvent("Before 2021", "Predeceased daughter Janet.", "recorded", ["S38"])
    exact = LifeEvent("1963-02-01", "Predeceased daughter Janet.", "recorded", ["S64"])
    further_fact = LifeEvent("Before 2021", "Predeceased daughter Janet; buried in Yates.", "recorded", ["S38"])
    assert unique_life_events((omitted, exact, further_fact)) == (exact, further_fact)
    assert omitted.sources == ["S38"]

    variants = (
        "Named as a sister who predeceased Bonnie.",
        "Listed as a son who predeceased James.",
        "Described as a wife who predeceased Ivan.",
    )
    obit_mentions = tuple(LifeEvent("Before 2026", text, "recorded", ["S09"]) for text in variants)
    dated = LifeEvent("1975-04-03", variants[0], "recorded", ["S09"])
    with_prose = LifeEvent("Before 2026", "Named as a sister who predeceased Bonnie. She lived in Yates.", "recorded", ["S09"])
    with_basis = LifeEvent("Before 2026", variants[0], "recorded", ["S09"], "Burial recorded in Yates.")
    assert unique_life_events((*obit_mentions, dated, with_prose, with_basis)) == (dated, with_prose, with_basis)
    assert obit_mentions[0].event == variants[0]
    assert obit_mentions[0].sources == ["S09"]


def test_individual_order_uses_calendar_bounds_preserving_labels_and_ties() -> None:
    """
    Sort mixed date precision without upgrading it to invented exact dates.

    Returns:
        None: Chronological cards preserve labels, and ties and undated rows stay stable.
    """
    records = tuple(
        LifeEvent(label, f"Review {index}.", "recorded", ["S09"])
        for index, label in enumerate(("Undated", "2021-03", "1950", "Before 1950", "2021-03-03", "Date not stated", "2021-03"))
    )
    assert chronological_life_events(records) == tuple(records[i] for i in (2, 3, 1, 6, 4, 0, 5))


def test_relative_death_notice_mentions_do_not_create_dated_cards() -> None:
    """
    Exclude pure mentions both when dated to the notice and when open-ended.

    Returns:
        None: Independently dated observations and additional facts remain.
    """
    notice = "Named in Jay’s death notice as a sibling who predeceased him."
    joined = "Anna Bernice Piazza's obituary names this relative among the husband and siblings she joins in death."
    context_basis = (
        "The matched family obituary establishes a reported death before Anna's November 7, 2020 death, "
        "without an exact date or an individual obituary."
    )
    omitted_sibling = LifeEvent("2004", notice, "recorded", ["S08"])
    omitted_relative = LifeEvent("Before 2020-11-07", joined, "inferred", ["S04"], context_basis)
    same_notice_with_fact = LifeEvent("2004", f"{notice} Was buried at Yates.", "recorded", ["S08"])
    same_text_independent_date = LifeEvent("1994-07-14", notice, "recorded", ["S08"])
    other_basis = LifeEvent("Before 2020-11-07", joined, "inferred", ["S04"], "Burial independently reported at Yates.")
    assert unique_life_events((omitted_sibling, omitted_relative, same_notice_with_fact, same_text_independent_date, other_basis)) == (
        same_notice_with_fact,
        same_text_independent_date,
        other_basis,
    )
    assert omitted_relative.sources == ["S04"] and omitted_relative.basis == context_basis
