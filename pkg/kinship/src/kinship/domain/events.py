"""
Model reviewed life events and qualified lifespan endpoints.
"""

from __future__ import annotations

from typing import Literal

from attrs import field, frozen

__all__ = ["LifeEvent", "Lifespan"]


@frozen
class LifeEvent:
    """
    Decode one reviewed timeline record in its original wording.

    Attributes:
        date (str): Original date expression.
        event (str): Recorded event description.
        status (str): Existing evidence classification.
        sources (list[str]): Registered evidence identifiers.
        basis (str): Limitations and supporting interpretation.
        related (list[str]): Other people explicitly named by identifier.
        context_for (str): Date of the same person’s unique life event supported by this source-only note.
    """

    date: str
    event: str
    status: str
    sources: list[str] = field(factory=list)
    basis: str = ""
    related: list[str] = field(factory=list)
    context_for: str = ""


@frozen
class Lifespan:
    """
    Decode the existing year-level lifespan register without widening precision.

    Attributes:
        sources (list[str]): Supporting source identifiers.
        birth_year (int | None): Recorded birth year, if available.
        death_year (int | None): Recorded death year, if available.
        observed_years (list[int]): Dated observations, never inferred endpoints.
        estimated_birth (bool): Whether the birth endpoint is estimated.
        estimated_death (bool): Whether the death endpoint is estimated.
        note (str): Existing qualifications.
        birth_year_range (tuple[int, int] | None): Inclusive envelope of supported birth years, with its basis in note.
        death_year_range (tuple[int, int] | None): Inclusive envelope of supported death years, with its basis in note.
    """

    sources: list[str]
    birth_year: int | None = None
    death_year: int | None = None
    observed_years: list[int] = field(factory=list)
    estimated_birth: bool = False
    estimated_death: bool = False
    note: str = ""
    birth_year_range: tuple[int, int] | None = None
    death_year_range: tuple[int, int] | None = None

    def endpoint(self, event: Literal["birth", "death"]) -> tuple[int, int] | None:
        """
        Return the retained endpoint without selecting a preferred conflicting year.

        Args:
            event (Literal["birth", "death"]): Endpoint to read.

        Returns:
            tuple[int, int] | None: Inclusive year envelope, or None for an unknown endpoint.
        """
        year = self.birth_year if event == "birth" else self.death_year
        interval = self.birth_year_range if event == "birth" else self.death_year_range
        return interval if interval is not None else ((year, year) if year is not None else None)

    def bounds(self, sources: set[str]) -> tuple[int, int] | None:
        """
        Validate a year-level record and retain its supported interval.

        Args:
            sources (set[str]): Source identifiers registered in this archive.

        Returns:
            tuple[int, int] | None: Earliest and latest observed years, or None
                when no dates are recorded. Equal endpoints remain one year.

        Raises:
            ValueError: Dates are reversed, outside the supported calendar, lack
                citations, or include observations outside recorded endpoints.
        """
        # An interval is an explicit envelope, not a second competing canonical value.
        for year, interval in ((self.birth_year, self.birth_year_range), (self.death_year, self.death_year_range)):
            if interval is not None:
                if (
                    len(interval) != 2
                    or any(type(value) is not int for value in interval)
                    or year is not None
                    or interval[0] >= interval[1]
                    or not self.note.strip()
                ):
                    raise ValueError("Lifespan ranges require increasing bounds, a basis, and no single-year endpoint")
        birth, death = self.endpoint("birth"), self.endpoint("death")
        values = self.observed_years + [year for interval in (birth, death) if interval is not None for year in interval]
        if any(type(year) is not int or not 1400 <= year <= 2100 for year in values):
            raise ValueError("Lifespan years must be integers between 1400 and 2100")
        if birth is not None and death is not None and birth[0] > death[1]:
            raise ValueError("Lifespan death precedes birth")
        if any((birth is not None and year < birth[0]) or (death is not None and year > death[1]) for year in self.observed_years):
            raise ValueError("Lifespan observation falls outside recorded endpoints")
        if not set(self.sources) <= sources or (values and not self.sources):
            raise ValueError("Dated lifespan records require registered sources")
        return (min(values), max(values)) if values else None
