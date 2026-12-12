"""
Own the website's generated JSON and TypeScript contract.
"""

from __future__ import annotations

from typing import Literal

from attrs import frozen
from kinship.analysis.history import DateWindow
from kinship.domain.events import LifeEvent, Lifespan
from kinship.domain.people import Person, Profile


@frozen
class Point:
    """
    Locate a display node without implying a historical date or relationship.

    Attributes:
        x (float): Horizontal Graphviz coordinate in points.
        y (float): Vertical Graphviz coordinate in points.
    """

    x: float
    y: float


@frozen
class WebPerson:
    """
    Compose an independent identity and its permitted reviewed evidence.

    Attributes:
        person (Person): Original identity classification and source directory.
        profile (Profile): Reviewed profile, narrowed for name-only subjects.
        events (tuple[LifeEvent, ...]): Historical observations, empty for name-only subjects.
        lifespan (Lifespan | None): Qualified dates, absent for name-only subjects.
        position (Point): Display coordinate, never a genealogical claim.
    """

    person: Person
    profile: Profile
    events: tuple[LifeEvent, ...]
    lifespan: Lifespan | None
    position: Point


@frozen
class WebHousehold:
    """
    Preserve a non-person navigation connector and its recorded members.

    Attributes:
        id (str): Original connector ID.
        members (tuple[str, ...]): Independent member identities.
        position (Point): Display coordinate.
    """

    id: str
    members: tuple[str, ...]
    position: Point


@frozen
class WebEdge:
    """
    Preserve one source statement without merging parallel claims.

    Attributes:
        id (str): Stable source selector, with member suffix for memberships.
        a (str): Source person or household ID.
        b (str): Target person or household ID.
        kind (str): Relationship type or explicit layout/membership classification.
        status (str): Original evidence qualification.
        label (str): Original relationship wording.
        basis (str): Limits or explanation from the source record.
        date (str): Original date expression.
        sources (tuple[str, ...]): Registered citation IDs, including empty legacy gaps.
    """

    id: str
    a: str
    b: str
    kind: str
    status: str
    label: str
    basis: str
    date: str
    sources: tuple[str, ...]


@frozen
class Source:
    """
    Retain a source-register row with all original links and qualifications.

    Attributes:
        id (str): Registered citation identifier.
        record (str): Original Markdown describing the citation.
        note (str): Original Markdown describing retained records and limitations.
    """

    id: str
    record: str
    note: str


@frozen
class Document:
    """
    Describe an allowlisted, separately fetched Markdown document.

    Attributes:
        path (str): Repository-relative source path.
        title (str): First Markdown heading or a filename fallback.
        url (str): Build-relative content URL.
        sha256 (str): Digest of the original UTF-8 bytes.
    """

    path: str
    title: str
    url: str
    sha256: str


@frozen
class WebHistoryReference:
    """
    Preserve the full evidence behind a consolidated card.

    Attributes:
        id (str): Original source observation identifier and permalink target.
        input (str): Original repository record selector.
        record (LifeEvent): Original claim, precision, citations and qualifications.
    """

    id: str
    input: str
    record: LifeEvent


@frozen
class WebHistoryEvent:
    """
    Retain one permitted timeline, lifespan, travel or undated observation.

    Attributes:
        id (str): Stable source-based observation identifier for direct links.
        person_id (str): Independent identity in the website's people index.
        record (LifeEvent): Original date wording, evidence and source references.
        window (DateWindow): Calendar precision and open bounds, never invented dates.
        input (str): Source record selector, empty for a name-only placeholder.
        references (tuple[WebHistoryReference, ...]): Other original observations grouped on this card.
    """

    id: str
    person_id: str
    record: LifeEvent
    window: DateWindow
    input: str
    references: tuple[WebHistoryReference, ...] = ()


@frozen
class TimelineDetail:
    """
    Attach a separately reviewed transcription to one exact cited timeline observation.

    Attributes:
        person_id (str): Person to whom this exact observation applies.
        date (str): Date wording of the source observation.
        claim (str): Original event wording, not a fuzzy or year-only match.
        source_id (str): Registered citation supporting the enrichment.
        summary (str): Concise source-backed summary.
        place (str): Historical location as established by this record.
        locator (str): Page, line or equivalent position in the cited document.
        related (tuple[str, ...]): Other public historical profiles named by the record.
    """

    person_id: str
    date: str
    claim: str
    source_id: str
    summary: str
    place: str
    locator: str
    related: tuple[str, ...]


@frozen
class ExtendedArchive:
    """
    Keep approved collateral evidence separate from the core archive and plots.

    Attributes:
        people (tuple[WebPerson, ...]): Additional, independently identified deceased people.
        edges (tuple[WebEdge, ...]): Documented links to these peripheral identities.
    """

    people: tuple[WebPerson, ...]
    edges: tuple[WebEdge, ...]


@frozen
class WebLocality:
    """
    Retain one public, matched location observation at the precision of its source.

    Attributes:
        person_id (str): Historical subject identity.
        place_id (str): Stable reviewed place identifier.
        name (str): Source-supported, geographically scoped display name.
        kind (Literal["birth", "death", "residence"]): Meaning of the observed location.
        window (DateWindow): Date bounds without invented precision.
        sources (tuple[str, ...]): Registered citations that support the location.
    """

    person_id: str
    place_id: str
    name: str
    kind: Literal["birth", "death", "residence"]
    window: DateWindow
    sources: tuple[str, ...]


@frozen
class WebWork:
    """A supported work or service observation selected for the public archive."""

    person_id: str
    kind: str
    category: str
    role: str
    sources: tuple[str, ...]


@frozen
class WebArchive:
    """
    Describe the complete static tree, its documents and source-bound provenance.

    Attributes:
        version (int): Website payload contract version.
        repository (str): Explicit public GitHub owner/name for source links.
        revision (str): Full source commit, with dirty working builds separately identified.
        dirty (bool): Whether the local build included uncommitted changes.
        people (tuple[WebPerson, ...]): Every independent identity exactly once.
        households (tuple[WebHousehold, ...]): Non-person membership connectors.
        edges (tuple[WebEdge, ...]): Every original source edge, without deduplication.
        sources (tuple[Source, ...]): Citation register rows.
        history (tuple[WebHistoryEvent, ...]): Complete permitted observations, newest first and then undated.
        timeline_details (tuple[TimelineDetail, ...]): Reviewed supplementary evidence keyed to a cited observation.
        documents (tuple[Document, ...]): Allowlisted document index; content is loaded on demand.
        files (tuple[str, ...]): Tracked, public archive paths available through source links.
        input_sha256 (dict[str, str]): Reviewed input hashes for rebuild/freshness checks.
        extended (ExtendedArchive | None): Reviewed additions reserved for Extended tree.
        localities (tuple[WebLocality, ...]): Matched, cited historical presence locations.
        work (tuple[WebWork, ...]): Supported work and service observations for historical people.
    """

    version: int
    repository: str
    revision: str
    dirty: bool
    people: tuple[WebPerson, ...]
    households: tuple[WebHousehold, ...]
    edges: tuple[WebEdge, ...]
    sources: tuple[Source, ...]
    history: tuple[WebHistoryEvent, ...]
    timeline_details: tuple[TimelineDetail, ...]
    documents: tuple[Document, ...]
    files: tuple[str, ...]
    input_sha256: dict[str, str]
    extended: ExtendedArchive | None = None
    localities: tuple[WebLocality, ...] = ()
    work: tuple[WebWork, ...] = ()
