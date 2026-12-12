"""
Project validated archive records into a bounded static website payload.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import subprocess
from pathlib import Path

from attrs import evolve, frozen
from cattrs import Converter
from kinship.analysis.geography import load_geography
from kinship.analysis.history import date_window
from kinship.analysis.work import load_work
from kinship.compiler.sibling_ancestry import SiblingReview, infer_sibling_ancestry
from kinship.compiler.spousal_parentage import infer_spousal_parentage, recorded_marriages
from kinship.compiler.timeline import chronological_life_events
from kinship.domain.events import LifeEvent, Lifespan
from kinship.graph.hierarchy import hierarchy_levels
from kinship.graph.inference import infer_relationships
from kinship.graph.topology import Topology, load_topology, validate_topology
from kinship.research.inventory import profiles, source_urls
from kinship.storage.paths import data_root
from kinship.storage.schema import Codec, schema_for, validate_value
from kinship.storage.serialization import CONVERTER

from scripts.ci.common import digest, repository_name
from scripts.website.extended import build_extended
from scripts.website.history import public_history
from scripts.website.layout import align_households
from scripts.website.models import (
    Document,
    Point,
    Source,
    TimelineDetail,
    WebArchive,
    WebEdge,
    WebHousehold,
    WebLocality,
    WebPerson,
    WebWork,
)

LOGGER = logging.getLogger(__name__)
ARCHIVE = "pkg/kinship-data/src/kinship_data"


@frozen
class LayoutNode:
    """
    Read only the official Graphviz JSON fields needed for node positions.

    Attributes:
        name (str): Original node ID.
        pos (str): Comma-separated coordinates in points; empty for subgraphs.
    """

    name: str
    pos: str = ""


@frozen
class LayoutResult:
    """
    Decode Graphviz's node array while leaving unrelated drawing operations unused.

    Attributes:
        objects (tuple[LayoutNode, ...]): Node and subgraph records emitted by Graphviz.
    """

    objects: tuple[LayoutNode, ...]


def source_edges(topology: Topology) -> tuple[WebEdge, ...]:
    """
    Preserve relationship, lineage and membership layers independently.

    Args:
        topology (Topology): Validated source graph, unchanged by this projection.

    Returns:
        tuple[WebEdge, ...]: Source-bound edges with exact wording and multiplicity.
    """
    edges = [
        WebEdge(
            claim.input,
            relation.a,
            relation.b,
            relation.kind,
            relation.status,
            relation.wording,
            relation.basis,
            relation.date,
            relation.sources,
        )
        for claim in topology.relationships
        for relation in (claim.relationship,)
    ]
    edges.extend(
        WebEdge(link.input, link.ancestor, link.child, "lineage", link.status, "Recorded ancestry layout", "", "", link.sources)
        for link in topology.lineage
    )
    edges.extend(
        WebEdge(
            f"{group.input}/{member}",
            member,
            group.id,
            "membership",
            "layout-only",
            "Household membership",
            "A shared household is not itself proof of marriage or parentage.",
            "",
            (),
        )
        for group in topology.households
        for member in group.members
    )
    return tuple(edges)


def inferred_edges(
    topology: Topology,
    eligible: frozenset[str],
    sources: frozenset[str],
    timelines: dict[str, tuple[LifeEvent, ...]],
    lifespans: dict[str, Lifespan],
    sibling_reviews: tuple[SiblingReview, ...] = (),
) -> tuple[WebEdge, ...]:
    """
    Export derived leads separately from original source edges and layout constraints.

    Args:
        topology (Topology): Validated reviewed archive.
        eligible (frozenset[str]): People whose evidence can appear in public without additional approval.
        sources (frozenset[str]): Valid registered citation identifiers.
        timelines (dict[str, tuple[LifeEvent, ...]]): Original reviewed life records.
        lifespans (dict[str, Lifespan]): Registered birth and death bounds.
        sibling_reviews (tuple[SiblingReview, ...]): Reviewed source assertions about shared parents.

    Returns:
        tuple[WebEdge, ...]: Inferred edges with the rule and exact supporting claim selectors.
    """
    reviewed = infer_relationships(topology, eligible, sources)
    siblings = infer_sibling_ancestry(topology, eligible, sources, sibling_reviews)
    spousal = infer_spousal_parentage(topology, eligible, sources, timelines, lifespans, reviewed + siblings)
    labels = {
        "birth-during-recorded-marriage": "Possible parent: birth during a recorded marriage",
        "reviewed-sibling-ancestry": "Possible parent: reviewed shared-parent evidence",
        "two-shared-recorded-parents": "Shares two recorded parents",
        "reviewed-shared-biological-parent": "Shared biological parent from reviewed sibling evidence",
    }
    return tuple(
        WebEdge(
            f"derived/{lead.rule}/{lead.a}/{lead.b}",
            lead.a,
            lead.b,
            lead.kind,
            "inferred",
            labels[lead.rule],
            "Derived lead, not an original record. Supporting claims: " + "; ".join(lead.premises),
            "",
            lead.sources,
        )
        for lead in reviewed + siblings + spousal
    )


def marriage_edges(
    topology: Topology,
    eligible: frozenset[str],
    sources: frozenset[str],
    timelines: dict[str, tuple[LifeEvent, ...]],
) -> tuple[WebEdge, ...]:
    """
    Project explicit one-sided timeline observations as cited marriages.

    Args:
        topology (Topology): Existing graph, including explicit marriage relationships.
        eligible (frozenset[str]): Identities approved for this audience.
        sources (frozenset[str]): Registered citations.
        timelines (dict[str, tuple[LifeEvent, ...]]): Reviewed timeline records.

    Returns:
        tuple[WebEdge, ...]: One edge per otherwise-unrepresented couple with a consistent recorded wedding date.
    """
    existing = {
        frozenset((claim.relationship.a, claim.relationship.b))
        for claim in topology.relationships
        if claim.relationship.kind in {"spouse", "former-spouse"}
    }
    grouped: dict[tuple[str, str], list[tuple[LifeEvent, str]]] = {}
    for first, second, event, selector in recorded_marriages(eligible, sources, timelines):
        a, b = sorted((first, second))
        if frozenset((a, b)) not in existing:
            grouped.setdefault((a, b), []).append((event, selector))
    return tuple(
        WebEdge(
            f"derived/recorded-marriage/{a}/{b}",
            a,
            b,
            "spouse",
            "transcription-supported",
            "Marriage",
            "Recorded marriage. Supporting timeline observations: " + "; ".join(sorted(selector for _, selector in records)),
            records[0][0].date,
            tuple(sorted({source for event, _ in records for source in event.sources})),
        )
        for (a, b), records in sorted(grouped.items())
        if len({event.date for event, _ in records}) == 1
    )


def quote(value: str) -> str:
    """
    Quote an archive label for Graphviz without turning backslashes into commands.

    Args:
        value (str): Literal node identifier or display name.

    Returns:
        str: Double-quoted UTF-8 text with escaped quotes and backslashes.
    """
    return json.dumps(value, ensure_ascii=False)


def positions(topology: Topology, edges: tuple[WebEdge, ...]) -> dict[str, Point]:
    """
    Place every identity and household using declared relative generation constraints.

    Args:
        topology (Topology): Validated source graph.
        edges (tuple[WebEdge, ...]): Complete source edges, retained even when layout constraints conflict.

    Returns:
        dict[str, Point]: Finite positions for every person and connector.

    Raises:
        ValueError: Graphviz omits a node or returns a nonfinite coordinate.
    """
    from math import isfinite

    levels = hierarchy_levels(topology, "tree-proband").levels
    graph = ["digraph family {", "graph [rankdir=TB,nodesep=0.35,ranksep=1.1,splines=line];"]
    for person in topology.people:
        graph.append(f"{quote(person.id)} [label={quote(person.name)},shape=box,width=2.7,height=0.7,fontsize=14];")
    for group in topology.households:
        graph.append(f'{quote(group.id)} [label="",shape=point,width=0.1];')

    # Display levels preserve existing generation semantics, including uncertain routes.
    for level in sorted(set(levels.values())):
        nodes = ";".join(quote(node) for node in sorted(node for node, value in levels.items() if value == level))
        graph.append(f"{{rank=same;{quote(f'@level:{level}')} [shape=point,style=invis];{nodes};}}")
    ordered_levels = sorted(set(levels.values()))
    for earlier, later in zip(ordered_levels, ordered_levels[1:]):
        graph.append(f"{quote(f'@level:{earlier}')} -> {quote(f'@level:{later}')} [style=invis,weight=1000];")
    for edge in edges:
        graph.append(f"{quote(edge.a)} -> {quote(edge.b)} [constraint=false];")
    graph.append("}")
    completed = subprocess.run(
        ["dot", "-Tjson"],
        input="\n".join(graph),
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    result = Converter().structure(json.loads(completed.stdout), LayoutResult)
    points = {
        node.name: Point(*map(float, node.pos.split(","))) for node in result.objects if node.pos and not node.name.startswith("@level:")
    }
    expected = {person.id for person in topology.people} | {group.id for group in topology.households}
    if set(points) != expected or any(not isfinite(point.x) or not isfinite(point.y) for point in points.values()):
        raise ValueError("The website layout must retain finite coordinates for every node")
    return align_households(topology, points)


def registered_sources(text: str) -> tuple[Source, ...]:
    """
    Preserve canonical Markdown table rows without flattening their record links.

    Args:
        text (str): Original source register Markdown.

    Returns:
        tuple[Source, ...]: Every registered source row in source order.

    Raises:
        ValueError: A source row is malformed or duplicated.
    """
    rows: list[Source] = []
    for line in text.splitlines():
        if re.match(r"^\| [SL]\d+ \|", line):
            cells = re.split(r"(?<!\\)\|", line)[1:-1]
            if len(cells) != 3:
                raise ValueError("Source register rows must retain three Markdown columns")
            rows.append(Source(*(cell.strip() for cell in cells)))
    if len({row.id for row in rows}) != len(rows):
        raise ValueError("Source identifiers must be unique")
    return tuple(rows)


def public_files(root: Path) -> tuple[str, ...]:
    """
    Allowlist tracked family records and study assets, never repository or developer guides.

    Args:
        root (Path): Existing Git workspace.

    Returns:
        tuple[str, ...]: Sorted repository-relative files safe for public source links.
    """
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
    return tuple(
        sorted(
            path
            for path in tracked
            if path
            and path.startswith((f"{ARCHIVE}/", "studies/"))
            and not path.startswith(("studies/land-records/", f"{ARCHIVE}/research/follow-up-reviews/"))
            and path != f"{ARCHIVE}/research/scope.md"
            and Path(path).suffix not in {".py", ".jsonl"}
            and "/questions/" not in path
            and (root / path).is_file()
            and not (root / path).is_symlink()
        )
    )


def timeline_details(root: Path, people: tuple[WebPerson, ...]) -> tuple[TimelineDetail, ...]:
    """
    Validate supplemental observations against the same public event and people scope.

    Args:
        root (Path): Data package root.
        people (tuple[WebPerson, ...]): Profiles after publication scoping.

    Returns:
        tuple[TimelineDetail, ...]: Exact, cited details for public historical observations.

    Raises:
        ValueError: A detail duplicates another, loses its exact citation or names a restricted profile.
    """
    historical = {row.person.id: row for row in people if row.profile.search_allowed}
    details = Codec(tuple[TimelineDetail, ...]).read(root / "sources/timeline-details.json")
    seen: set[tuple[str, str, str, str]] = set()
    for detail in details:
        key = (detail.person_id, detail.date, detail.claim, detail.source_id)
        row = historical.get(detail.person_id)
        if (
            key in seen
            or row is None
            or not set(detail.related) <= historical.keys()
            or not any(
                record.date == detail.date and record.event == detail.claim and detail.source_id in record.sources for record in row.events
            )
        ):
            raise ValueError(f"Timeline detail must match one unique, public, cited observation: {key}")
        seen.add(key)
    return details


def export_archive(root: Path, output: Path, repository: str, revision: str, dirty: bool) -> WebArchive:
    """
    Export reviewed static data and Markdown with exact source hashes and narrow privacy scope.

    Args:
        root (Path): Existing source checkout with its validated archive.
        output (Path): Task-owned generated directory for JSON and Markdown payloads.
        repository (str): Explicit GitHub owner/name for published source links.
        revision (str): Full source commit hash.
        dirty (bool): Whether the source includes local unpublished edits.

    Returns:
        WebArchive: Validated payload, also written to archive.json with its generated schema.

    Raises:
        ValueError: Source identity, citation coverage, or archive contracts are inconsistent.
    """
    repository_name(repository)
    if re.fullmatch(r"[0-9a-f]{40}", revision) is None:
        raise ValueError("Website source identity requires a full Git commit")
    LOGGER.info("Exporting the reviewed family archive")
    archive_root = data_root(root)
    topology = load_topology(root)
    sources = registered_sources((archive_root / "sources/README.md").read_text())
    validate_topology(topology, frozenset(source_urls(root)))
    reviewed = profiles(root)
    timelines = Codec(dict[str, tuple[LifeEvent, ...]]).read(archive_root / "timelines.json")
    lifespans = Codec(dict[str, Lifespan]).read(archive_root / "studies/lifetimes/lifespans.json")
    eligible = frozenset(person_id for person_id, profile in reviewed.items() if profile.search_allowed)
    supported_sources = frozenset(source.id for source in sources)
    recorded_edges = source_edges(topology) + marriage_edges(topology, eligible, supported_sources, timelines)
    points = positions(topology, recorded_edges)
    sibling_review_path = archive_root / "studies/sibling-reviews.json"
    inferred = inferred_edges(
        topology,
        eligible,
        supported_sources,
        timelines,
        lifespans,
        Codec(tuple[SiblingReview, ...]).read(sibling_review_path) if sibling_review_path.is_file() else (),
    )
    edges = recorded_edges + inferred
    people: list[WebPerson] = []

    # Apply the public scope at this boundary even if an input later gains extra fields.
    for person in sorted(topology.people, key=lambda item: item.id):
        profile = reviewed[person.id]
        historical = profile.search_allowed
        if not historical:
            profile = evolve(
                profile,
                aliases=(),
                places=(),
                obituaries=(),
                breadcrumb="",
                next_steps=(),
                summary="Only approved names and recorded relationships are shown for this person.",
            )
        people.append(
            WebPerson(
                person,
                profile,
                chronological_life_events(timelines.get(person.id, ())) if historical else (),
                lifespans.get(person.id) if historical else None,
                points[person.id],
            )
        )

    files = public_files(root)
    output.mkdir(parents=True, exist_ok=True)
    document_root = output / "documents"
    document_root.mkdir(exist_ok=True)
    documents: list[Document] = []
    hashes = {path: digest(root / path) for path in files if path.endswith((".json", ".md", ".csv", ".sha256"))}
    for path in files:
        if not path.endswith(".md"):
            continue
        content = (root / path).read_bytes()
        identity = hashlib.sha256(content).hexdigest()
        filename = f"documents/{identity}.md"
        (output / filename).write_bytes(content)
        heading = re.search(r"^# (.+)$", content.decode(), re.M)
        documents.append(Document(path, heading[1] if heading else Path(path).stem, f"data/{filename}", identity))
    # Rebuilds must not serve a previously generated document that has left the allowlist.
    retained_documents = {Path(document.url).name for document in documents}
    for artifact in document_root.iterdir():
        if artifact.is_file() and re.fullmatch(r"[0-9a-f]{64}\.md", artifact.name) and artifact.name not in retained_documents:
            artifact.unlink()
    geography = load_geography(root)
    place_names = {place.id: place.name for place in geography.places}
    localities = tuple(
        WebLocality(row.person_id, row.place_id, place_names[row.place_id], row.kind, date_window(row.date), row.sources)
        for row in geography.observations
        if row.person_id in eligible
        and row.identity == "matched"
        and row.role == "presence"
        and (row.kind == "birth" or row.kind == "death" or row.kind == "residence")
        and row.sources
        and set(row.sources) <= supported_sources
    )
    work = tuple(
        WebWork(row.person_id, row.kind, row.category, row.role, row.sources)
        for row in load_work(archive_root)
        if row.person_id in eligible and row.status == "supported" and row.sources and set(row.sources) <= supported_sources
    )
    payload = WebArchive(
        1,
        repository,
        revision,
        dirty,
        tuple(people),
        tuple(WebHousehold(group.id, group.members, points[group.id]) for group in topology.households),
        edges,
        sources,
        public_history(root, tuple(people)),
        timeline_details(archive_root, tuple(people)),
        tuple(documents),
        files,
        hashes,
        build_extended(archive_root / "research/extended-tree.json", tuple(people), supported_sources),
        localities,
        work,
    )
    plain = CONVERTER.unstructure(payload)
    validate_value(plain, WebArchive)
    (output / "archive.json").write_text(json.dumps(plain, ensure_ascii=True, separators=(",", ":")) + "\n")
    (output / "schema.json").write_text(json.dumps(schema_for(WebArchive), indent=2) + "\n")
    LOGGER.info(
        "Exported %d people, %d source edges, %d inferred leads and %d documents",
        len(people),
        len(recorded_edges),
        len(inferred),
        len(documents),
    )
    return payload
