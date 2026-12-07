"""
Protect chronology precision, coverage and annotation packing invariants.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
from kinship.analysis.history import calendar_position, date_window, load_history, pack_labels
from kinship.domain.events import Lifespan
from kinship.research.inventory import inventory
from kinship.storage.paths import data_root


@pytest.mark.parametrize(
    ("value", "kind", "start", "end"),
    [
        ("1882", "year", 1882, 1883),
        ("c. 1886\u20131887", "approximate", 1886, 1888),
        ("1959\u20131963", "range", 1959, 1964),
        ("1940s (World War II)", "range", 1940, 1950),
        ("Before 2020", "before", None, 2020),
        ("By 1927", "by", None, 1928),
        ("1854 (reported in 1900)", "year", 1854, 1855),
        ("See cited records", "undated", None, None),
        ("Date not stated", "undated", None, None),
        ("1842-09-10; 1862-1865", "undated", None, None),
    ],
)
def test_date_precision(value: str, kind: str, start: float | None, end: float | None) -> None:
    """
    Preserve ranges and one-sided bounds instead of inventing exact dates.

    Args:
        value (str): Date expression under test.
        kind (str): Expected precision class.
        start (float | None): Expected lower boundary.
        end (float | None): Expected upper boundary.

    Returns:
        None: Asserts the independent expected calendar boundaries.
    """
    result = date_window(value)
    assert (result.kind, result.start, result.end) == (kind, start, end)


def test_calendar_days_and_months() -> None:
    """
    Distinguish a leap-year day from month precision and reject invalid dates.

    Returns:
        None: Asserts exact-day geometry and invalid-domain diagnostics.
    """
    leap_day = date_window("2000-02-29")
    assert leap_day.anchor == pytest.approx(2000 + 59 / 366)
    assert leap_day.start == leap_day.end
    month = date_window("1882-12")
    assert month.start == calendar_position(date(1882, 12, 1))
    assert month.end == 1883
    for value in ("1900-02-29", "1920-1890", "1900-13"):
        with pytest.raises(ValueError):
            date_window(value)


def test_same_year_lifespan_and_invalid_bounds() -> None:
    """
    Preserve an infant's same-year endpoints without accepting reversed dates.

    Returns:
        None: Verifies a one-year marker, open dates and invalid evidence bounds.
    """
    assert Lifespan(["S01"], 1932, 1932).bounds({"S01"}) == (1932, 1932)
    assert Lifespan([]).bounds(set()) is None
    for record in (
        Lifespan(["S01"], 1933, 1932),
        Lifespan(["S01"], 1932, 1932, [1933]),
        Lifespan([], 1932),
        Lifespan(["S99"], 1932),
    ):
        with pytest.raises(ValueError):
            record.bounds({"S01"})


def test_every_input_and_person_survives() -> None:
    """
    Verify actual archive coverage, unique IDs, newest-first order and no writes.

    Returns:
        None: Asserts that source observations and all independent people remain.
    """
    root = data_root(Path(__file__).resolve().parents[1])
    source = root / "timelines.json"
    before = source.read_bytes()
    events = load_history(root)
    assert source.read_bytes() == before
    assert events == load_history(root)
    assert len({entry.id for entry in events}) == len(events)
    assert {entry.person.id for entry in events} == {person.id for person in inventory(root)}
    timelines = json.loads(before)
    expected_events = sum(not row.get("context_for") for series in timelines.values() for row in series)
    assert sum(entry.id.startswith("timeline:") for entry in events) == expected_events
    with_sources = load_history(root, include_context=True)
    assert sum(entry.id.startswith("timeline:") for entry in with_sources) == sum(len(series) for series in timelines.values())
    assert any(entry.id == "timeline:pearl-allis:4" and entry.record.context_for == "1950" for entry in with_sources)
    spans = json.loads((root / "studies/lifetimes/lifespans.json").read_text())
    expected = sum(
        sum(row.get(key) is not None for key in ("birth_year", "death_year", "birth_year_range", "death_year_range"))
        + len(row.get("observed_years", []))
        for row in spans.values()
    )
    assert sum(entry.id.startswith("lifespan:") for entry in events) == expected
    assert sum(entry.id.startswith("travel:") for entry in events) == len(json.loads((root / "research/travel.json").read_text()))
    anchors = [entry.window.anchor for entry in events if entry.window.anchor is not None]
    assert anchors == sorted(anchors, reverse=True)
    subject = [entry for entry in events if entry.person.id == "tree-proband"]
    assert subject and all(entry.window.anchor is None for entry in subject)


def test_dense_labels_fit_without_moving_anchors() -> None:
    """
    Exercise tied dates, crowded ends and uneven blocks under a fixed budget.

    Returns:
        None: Asserts ordering, clearance, bounds and caller input preservation.
    """
    desired = [0.0, 0.0, 1.0, 9.9, 10.0]
    heights = [1.0, 2.0, 0.5, 1.0, 1.0]
    positions = pack_labels(desired, heights, 10)
    assert desired == [0.0, 0.0, 1.0, 9.9, 10.0]
    assert positions[0] >= heights[0] / 2
    assert positions[-1] + heights[-1] / 2 <= 10
    for index in range(1, len(positions)):
        assert positions[index] - positions[index - 1] >= (heights[index] + heights[index - 1]) / 2
    assert pack_labels([], [], 0) == []
    with pytest.raises(ValueError):
        pack_labels([0.0], [2.0], 1)
