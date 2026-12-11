"""
Validate and project reviewed, deceased-only peripheral tree evidence.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

from attrs import frozen
from kinship.domain.events import Lifespan
from kinship.domain.people import Person, Profile
from kinship.storage.schema import Codec

from scripts.website.models import ExtendedArchive, Point, WebEdge, WebPerson


@frozen
class PeripheralPerson:
    """
    A reviewed deceased identity outside the core dataset.

    A cited deceased-by year and its exact source locator are required
    before the record can be publicly included.
    """

    id: str
    name: str
    branch: str
    deceased_by_year: int
    source: str
    locator: str
    birth_year: int | None = None
    death_year: int | None = None


@frozen
class PeripheralLink:
    """
    An explicit relationship from a cited record, never an inferred identity.
    """

    a: str
    b: str
    kind: Literal["parent-child", "sibling", "half-sibling", "spouse", "former-spouse"]
    status: Literal["documented", "transcription-supported"]
    source: str
    locator: str


@frozen
class PeripheralInputs:
    """
    Keep optional peripheral evidence separate from Whole tree.
    """

    people: tuple[PeripheralPerson, ...]
    links: tuple[PeripheralLink, ...]


def build_extended(path: Path, core: tuple[WebPerson, ...], sources: frozenset[str]) -> ExtendedArchive | None:
    """
    Build only source-registered independent identities and direct relationships.

    Args:
        path (Path): Reviewed supplemental evidence, not a search result cache.
        core (tuple[WebPerson, ...]): Independent identities in Whole tree.
        sources (frozenset[str]): Source identifiers accepted for public use.

    Returns:
        ExtendedArchive | None: Approved peripheral evidence, if available.

    Raises:
        ValueError: A supplemental identity or link violates the archive contract.
    """
    if not path.is_file():
        return None
    inputs = Codec(PeripheralInputs).read(path)
    known = {row.person.id for row in core}
    branches = {row.person.branch for row in core}
    people = []
    edges = []
    for row in inputs.people:
        if (
            row.id in known
            or re.fullmatch(r"[a-z0-9][a-z0-9-]*", row.id) is None
            or not row.name.strip()
            or row.branch not in branches
            or row.source not in sources
            or not row.locator.strip()
            or not 1 <= row.deceased_by_year <= 9999
            or (row.death_year is not None and not 1 <= row.death_year <= row.deceased_by_year)
            or (row.birth_year is not None and not 1 <= row.birth_year <= (row.death_year or row.deceased_by_year))
        ):
            raise ValueError(f"Invalid reviewed peripheral identity: {row.id}")
        known.add(row.id)
        people.append(
            WebPerson(
                Person(row.id, row.name, row.branch, "", "documented"),
                Profile(person_id=row.id, sources=(row.source,), summary=row.locator),
                (),
                Lifespan([row.source], birth_year=row.birth_year, death_year=row.death_year),
                Point(0, 0),
            )
        )
    core_ids = {row.person.id for row in core}
    seen = set()
    for link in inputs.links:
        key = (link.a, link.b, link.kind) if link.kind == "parent-child" else (*sorted((link.a, link.b)), link.kind)
        if (
            link.a not in known
            or link.b not in known
            or link.a == link.b
            or {link.a, link.b} <= core_ids
            or key in seen
            or link.source not in sources
            or not link.locator.strip()
        ):
            raise ValueError(f"Invalid reviewed peripheral link: {link.a}, {link.b}")
        seen.add(key)
        edges.append(
            WebEdge(
                f"extended/{link.kind}/{link.a}/{link.b}",
                link.a,
                link.b,
                link.kind,
                link.status,
                "Peripheral relationship",
                link.locator,
                "",
                (link.source,),
            )
        )
    return ExtendedArchive(tuple(people), tuple(edges))
