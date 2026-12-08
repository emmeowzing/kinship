"""
Merge the archive's independent life-event records without inventing dates.

Date bounds describe plotting precision, not confidence in an identity. Every
input observation is retained; duplicate record summaries are not unique events.
"""

from __future__ import annotations

import calendar
import json
import re
from datetime import date
from pathlib import Path

from attrs import define
from cattrs import Converter

from kinship.analysis.travel import load_records
from kinship.domain.events import LifeEvent, Lifespan
from kinship.domain.people import Person, Profile
from kinship.research.inventory import inventory
from kinship.storage.paths import data_root

CONVERTER = Converter(forbid_extra_keys=True)


@define(frozen=True)
class DateWindow:
    """
    Retain known calendar bounds and the original precision category.

    Attributes:
        start (float | None): Earliest plotted calendar coordinate, if bounded.
        end (float | None): Latest plotted calendar coordinate, if bounded.
        kind (str): Exact, year, month, range, approximate, before, by or undated.
    """

    start: float | None
    end: float | None
    kind: str

    @property
    def anchor(self) -> float | None:
        """
        Locate the dated anchor without assigning a year to undated evidence.

        Returns:
            float | None: Midpoint of a closed window, upper bound, or None.
        """
        if self.start is None:
            return self.end
        return (self.start + self.end) / 2 if self.end is not None else self.start


@define(frozen=True)
class HistoryEvent:
    """
    Bind an annotation to its person and exact input location.

    Attributes:
        id (str): Stable source-based identifier.
        person (Person): Independent person identity, including unresolved leads.
        record (LifeEvent): Original or explicitly labelled register observation.
        window (DateWindow): Calendar bounds; undated records remain unplaced.
        input (str): Repository-relative input and record selector.
    """

    id: str
    person: Person
    record: LifeEvent
    window: DateWindow
    input: str


def calendar_position(value: date) -> float:
    """
    Convert a date into a fractional calendar year using that year's length.

    Args:
        value (date): Valid calendar date.

    Returns:
        float: Year plus the elapsed fraction of its 365 or 366 days.
    """
    return value.year + (value - date(value.year, 1, 1)).days / (366 if calendar.isleap(value.year) else 365)


def date_window(value: str) -> DateWindow:
    """
    Parse the archive's explicit date forms, keeping unknown expressions unplaced.

    Args:
        value (str): Original date expression, never edited by this function.

    Returns:
        DateWindow: Calendar bounds with retained precision and open-bound status.

    Raises:
        ValueError: A recognized numeric expression is an invalid or reversed date.
    """
    normalized = value.strip().replace("\u2013", "-")
    if normalized == "World War II":
        return DateWindow(1939, 1946, "range")
    # Parenthetical qualifications remain in the displayed label. They do not
    # replace the primary date with a later source-publication year.
    primary = normalized.split(" (")[0]
    approximate = primary.startswith("c. ")
    primary = primary.removeprefix("c. ")
    boundary = re.fullmatch(r"(Before|By) (\d{4})", primary)
    if boundary:
        year = int(boundary[2])
        date(year, 1, 1)
        return DateWindow(None, float(year + (boundary[1] == "By")), boundary[1].lower())
    decade = re.fullmatch(r"(\d{3})0s", primary)
    if decade:
        start = int(decade[1]) * 10
        return DateWindow(float(start), float(start + 10), "range")
    interval = re.fullmatch(r"(\d{4})-(\d{4})", primary)
    if interval:
        start_year, end_year = map(int, interval.groups())
        date(start_year, 1, 1)
        date(end_year, 1, 1)
        if start_year > end_year:
            raise ValueError(f"Reversed year range: {value}")
        return DateWindow(float(start_year), float(end_year + 1), "approximate" if approximate else "range")
    numeric = re.fullmatch(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", primary)
    if numeric:
        year_text, month, day = numeric.groups()
        first = date(int(year_text), int(month or 1), int(day or 1))
        if day:
            end = first
            kind = "exact"
        elif month:
            end = date(first.year + (first.month == 12), first.month % 12 + 1, 1)
            kind = "month"
        else:
            end = date(first.year + 1, 1, 1)
            kind = "year"
        return DateWindow(calendar_position(first), calendar_position(end), "approximate" if approximate else kind)
    return DateWindow(None, None, "undated")


def load_history(root: Path, *, include_context: bool = False) -> list[HistoryEvent]:
    """
    Read all life timelines, lifespan observations, travel and uncovered people.

    Args:
        root (Path): Existing repository root containing reviewed source records.
        include_context (bool): Keep provenance-only rows for website link resolution, not plot dates.

    Returns:
        list[HistoryEvent]: Newest-first records followed by undated evidence.

    Raises:
        ValueError: The inventory is empty or an input has an unknown reference.

    """
    root = data_root(root)
    people = {person.id: person for person in inventory(root)}
    if not people:
        raise ValueError("History requires at least one recorded person")
    timelines = CONVERTER.structure(json.loads((root / "timelines.json").read_text()), dict[str, list[LifeEvent]])
    lifespans = CONVERTER.structure(json.loads((root / "studies/lifetimes/lifespans.json").read_text()), dict[str, Lifespan])
    profiles = CONVERTER.structure(json.loads((root / "research/people.json").read_text()), list[Profile])
    sources = set(re.findall(r"^\| (S\d+) \|", (root / "sources/README.md").read_text(), re.M))
    result: list[HistoryEvent] = []

    def append(person_id: str, identifier: str, origin: str, record: LifeEvent) -> None:
        """
        Validate references before adding one independently sourced observation.

        Args:
            person_id (str): Owning person's stable identifier.
            identifier (str): Unique observation identifier.
            origin (str): Input file and record selector.
            record (LifeEvent): Event retained without mutating caller-owned data.

        Returns:
            None: Appends a validated history observation.

        Raises:
            ValueError: A person, related person or source is unknown.
        """
        if person_id not in people or not set(record.related).issubset(people) or not set(record.sources).issubset(sources):
            raise ValueError(f"Unknown history reference in {identifier}")
        result.append(HistoryEvent(identifier, people[person_id], record, date_window(record.date), origin))

    for person_id, series in timelines.items():
        for index, record in enumerate(series):
            if record.context_for and not include_context:
                continue
            append(person_id, f"timeline:{person_id}:{index}", f"timelines.json#{person_id}/{index}", record)

    # Keep register observations distinct from detailed events. A common year
    # cannot establish that two independent records describe the same occurrence.
    for person_id, span in lifespans.items():
        for key, interval, estimated in (
            ("birth_year", span.endpoint("birth"), span.estimated_birth),
            ("death_year", span.endpoint("death"), span.estimated_death),
        ):
            if interval is None:
                continue
            label = "Birth" if key == "birth_year" else "Death"
            ranged = interval[0] != interval[1]
            year_label = f"{interval[0]}-{interval[1]}" if ranged else str(interval[0])
            key = f"{key}_range" if ranged else key
            record = LifeEvent(
                f"{'c. ' if estimated else ''}{year_label}",
                f"{label} {'year range' if ranged else 'year'} in the lifespan register.",
                "approximate" if estimated or ranged else "register",
                span.sources,
                span.note or "Year-level summary; see the cited record for its precision and identity assessment.",
            )
            append(person_id, f"lifespan:{person_id}:{key}", f"studies/lifetimes/lifespans.json#{person_id}/{key}", record)
        for observed_year in span.observed_years:
            append(
                person_id,
                f"lifespan:{person_id}:observed:{observed_year}",
                f"studies/lifetimes/lifespans.json#{person_id}/observed_years",
                LifeEvent(str(observed_year), "Dated observation in the lifespan register.", "register", span.sources, span.note),
            )

    for travel in load_records(root):
        if travel.kind == "manifest":
            description = f"Passenger record as {travel.recorded_name}: {travel.departure} to {travel.arrival}, aboard {travel.vessel}."
        else:
            description = f"Reported immigration to {travel.destination}; recorded birthplace: {travel.origin}."
        append(
            travel.person_id,
            f"travel:{travel.id}",
            f"research/travel.json#{travel.id}",
            LifeEvent(travel.date, description, travel.identity, travel.sources, travel.note),
        )

    # Name-only and unlinked profiles must survive even when no date is known.
    covered = {entry.person.id for entry in result}
    profiles_by_id = {profile.person_id: profile for profile in profiles}
    for person_id in sorted(people.keys() - covered):
        profile = profiles_by_id[person_id]
        append(
            person_id,
            f"profile:{person_id}",
            f"research/people.json#{person_id}",
            LifeEvent("Undated", profile.summary, people[person_id].status, list(profile.sources)),
        )
    return sorted(
        result,
        key=lambda item: (
            item.window.anchor is None,
            -(item.window.anchor or 0),
            item.person.name.casefold(),
            item.id,
        ),
    )


def pack_labels(desired: list[float], heights: list[float], limit: float) -> list[float]:
    """
    Place chronological annotations without changing the calendar anchors.

    Args:
        desired (list[float]): Ordered desired label centers in inches.
        heights (list[float]): Positive reserved heights in matching order.
        limit (float): Available vertical space in inches.

    Returns:
        list[float]: Ordered centers that do not overlap or exceed the space.

    Raises:
        ValueError: Inputs are mismatched, unordered or cannot fit.
    """
    if len(desired) != len(heights) or any(height <= 0 for height in heights) or sum(heights) > limit:
        raise ValueError("Annotation heights cannot fit the available timeline")
    if desired != sorted(desired):
        raise ValueError("Annotation anchors must be chronological")
    centers: list[float] = []
    bottom = 0.0
    for anchor, height in zip(desired, heights, strict=True):
        center = max(anchor, bottom + height / 2)
        centers.append(center)
        bottom = center + height / 2
    # Preserve order while pulling only overflowing labels back into the frame.
    bottom = limit
    for index in range(len(centers) - 1, -1, -1):
        centers[index] = min(centers[index], bottom - heights[index] / 2)
        bottom = centers[index] - heights[index] / 2
    return centers
