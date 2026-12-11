"""
Retain typed, reviewed peripheral people and relationship evidence.
"""

from typing import Literal

from attrs import frozen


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
