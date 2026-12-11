"""Define research eligibility without loosening public publication scope."""

from __future__ import annotations

import json
from datetime import date
from stat import S_ISREG
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from kinship_questions.workflow.context import PersonContext

VITAL_QUESTIONS = frozenset({"vital.birth-date", "vital.birth-place", "family.father", "family.mother", "family.marriages"})
OLDER_QUESTIONS = frozenset({"life.public-office", "work.occupations", "military.service"})


def years_before(day: date, years: int) -> date:
    """Subtract whole calendar years, clamping Feb. 29 to Feb. 28."""
    try:
        return day.replace(year=day.year - years)
    except ValueError:
        return day.replace(year=day.year - years, day=28)


def possibly_underage(person: PersonContext, today: date) -> bool:
    """Protect recent birth years, including age ranges that might include a minor."""
    lifespan = person.payload.get("lifespan")
    if not isinstance(lifespan, dict):
        return False
    death = lifespan.get("death_year")
    if type(death) is int and not lifespan.get("estimated_death") and death < years_before(today, 18).year:
        return False
    bounds = lifespan.get("birth_year_range")
    last_year = bounds[-1] if isinstance(bounds, (list, tuple)) and bounds else lifespan.get("birth_year")
    # A year equal to the boundary cannot establish that the eighteenth birthday has passed.
    return type(last_year) is int and last_year >= years_before(today, 18).year


def standard_research(person: PersonContext) -> bool:
    """Keep restricted profiles and possible minors out of normal questionnaire output."""
    return person.profile.search_allowed and not possibly_underage(person, date.today())


def adult_review(path: Path, checkout: Path, person_id: str, today: date) -> bool:
    """Read an explicit owner-private prior adult review, never an age-discovery source."""
    source = path.resolve(strict=True)
    if source.is_relative_to(checkout.resolve()) or any(
        (parent / ".git").is_file() or (parent / ".git" / "HEAD").is_file() for parent in source.parents
    ):
        raise ValueError("Adult review must be stored outside the checkout")
    metadata = source.stat()
    if not S_ISREG(metadata.st_mode) or metadata.st_mode & 0o077:
        raise ValueError("Adult review must be a private regular file (permissions 0600 or stricter)")
    payload = json.loads(source.read_text())
    if not isinstance(payload, dict) or set(payload) != {"person_id", "confirmed_adult_on"}:
        raise ValueError("Adult review needs only person_id and confirmed_adult_on")
    if payload["person_id"] != person_id or not isinstance(payload["confirmed_adult_on"], str):
        return False
    reviewed = date.fromisoformat(payload["confirmed_adult_on"])
    return reviewed.isoformat() == payload["confirmed_adult_on"] and reviewed <= today


def private_questions(
    person: PersonContext,
    today: date,
    *,
    reviewed_adult: bool,
    event_from: date | None = None,
    event_through: date | None = None,
    related_adults_confirmed: bool = True,
) -> frozenset[str]:
    """Allow only explicitly scoped questions for verified adults, not evidence ingestion."""
    if person.profile.search_allowed or not reviewed_adult or possibly_underage(person, today):
        return frozenset()
    vital = VITAL_QUESTIONS if related_adults_confirmed else frozenset({"vital.birth-date", "vital.birth-place"})
    if event_from is not None and event_through is not None and event_from <= event_through < years_before(today, 10):
        return vital | OLDER_QUESTIONS
    return vital
