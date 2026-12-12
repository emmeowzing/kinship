"""
Verify complete source projection, public scope and static publication boundaries.
"""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import pytest
import yaml
from kinship.domain.people import Person
from kinship.domain.relationships import Relationship
from kinship.domain.types import EvidenceStatus
from kinship.graph.hierarchy import hierarchy_levels
from kinship.graph.topology import Household, RelationshipClaim, Topology, load_topology
from kinship.validation.outputs import maintained_markdown, markdown_links
from scripts.ci.events import route
from scripts.website.layout import align_households

from scripts.website.export import export_archive, registered_sources, source_edges
from scripts.website.models import Point


def test_source_links_respect_markdown_destination_syntax() -> None:
    """
    Recognize angle URLs and nested parentheses without treating code as a live link.

    Returns:
        None: Standard destinations survive parsing with their complete meaning.
    """
    document = (
        "[Site](<https://example.org/page>) [File](record_(original).pdf) ![Scan](scan.png)\n"
        "`[Example](missing.md)`\n\n[^source]: [Original](source.pdf)\n"
    )
    assert set(markdown_links(document)) == {"https://example.org/page", "record_(original).pdf", "scan.png", "source.pdf"}


def test_source_link_validation_excludes_ignored_build_copies(tmp_path: Path) -> None:
    """
    Keep generated browser copies out while retaining newly authored source documents.

    Args:
        tmp_path (Path): Isolated temporary Git fixture.

    Returns:
        None: Maintained source links remain in scope before and after staging.
    """
    subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text("build/\n")
    (tmp_path / "README.md").write_text("[Guide](guide.md)\n")
    (tmp_path / "guide.md").write_text("# Guide\n")
    (tmp_path / "build").mkdir()
    (tmp_path / "build/copy.md").write_text("[Guide](guide.md)\n")
    (tmp_path / "linked.md").symlink_to(tmp_path / "guide.md")
    expected = (tmp_path / "README.md", tmp_path / "guide.md")
    assert maintained_markdown(tmp_path) == expected
    subprocess.run(["git", "add", "README.md"], cwd=tmp_path, check=True)
    assert maintained_markdown(tmp_path) == expected


def test_projection_preserves_parallel_claims_and_membership_meaning() -> None:
    """
    Keep independently sourced relationships separate from a household connector.

    Returns:
        None: Direction, evidence and every source selector remain intact.
    """
    people = tuple(Person(identity, identity.upper(), "both", "", "unresolved") for identity in ("a", "b"))
    statuses: tuple[EvidenceStatus, ...] = ("unresolved", "documented")
    graph = Topology(
        people,
        (Household("home", ("a", "b"), "family.json#/household"),),
        (),
        tuple(
            RelationshipClaim(Relationship("a", "b", "spouse", status, (f"S{i}",)), f"input/{i}") for i, status in enumerate(statuses, 1)
        ),
    )
    edges = source_edges(graph)
    assert len(edges) == 4
    assert [(edge.a, edge.b, edge.status) for edge in edges[:2]] == [("a", "b", "unresolved"), ("a", "b", "documented")]
    assert all(edge.kind == "membership" and edge.status == "layout-only" and not edge.sources for edge in edges[2:])


def test_export_retains_every_identity_and_excludes_restricted_life_details(tmp_path: Path) -> None:
    """
    Exercise the real archive through schema validation and the public-data boundary.

    Args:
        tmp_path (Path): Test-owned static output directory.

    Returns:
        None: Complete geometry, source edges, document bytes and restricted profiles pass.
    """
    root = Path(__file__).resolve().parents[1]
    topology = load_topology(root)
    stale_markdown = (root / "README.md").read_bytes()
    stale_path = tmp_path / "documents" / f"{hashlib.sha256(stale_markdown).hexdigest()}.md"
    stale_path.parent.mkdir()
    stale_path.write_bytes(stale_markdown)
    payload = export_archive(root, tmp_path, "example/kinship", "a" * 40, False)
    exposed_paths = {document.path for document in payload.documents}
    for path in ("README.md", "SKILL.md", "docs/development.md", "studies/land-records/adapter-contracts.md"):
        assert path not in payload.files
        assert path not in payload.input_sha256
        assert path not in exposed_paths
    assert not stale_path.exists()
    archive_prefix = "pkg/kinship-data/src/kinship_data"
    assert f"{archive_prefix}/sources/README.md" in exposed_paths
    assert f"{archive_prefix}/research/README.md" in exposed_paths
    assert any(path.startswith(f"{archive_prefix}/trees/") for path in exposed_paths)
    assert "studies/press-and-land/README.md" in exposed_paths
    assert {row.person.id for row in payload.people} == {person.id for person in topology.people}
    recorded = source_edges(topology)
    assert payload.edges[: len(recorded)] == recorded
    derived = payload.edges[len(recorded) :]
    allowed = {row.person.id for row in payload.people if row.profile.search_allowed}
    assert all(edge.sources and {edge.a, edge.b} <= allowed for edge in derived)
    assert payload.work
    public_source_ids = {source.id for source in payload.sources}
    assert all(row.person_id in allowed and row.sources and set(row.sources) <= public_source_ids for row in payload.work)
    assert any(row.person_id == "bonnie" and row.category == "Care work" for row in payload.work)
    marriage = next(edge for edge in derived if {edge.a, edge.b} == {"elizabeth-allis", "thomas-allis"})
    assert (marriage.kind, marriage.status, marriage.date) == ("spouse", "transcription-supported", "1824-11-18")
    assert "timelines.json#/thomas-allis/3" in marriage.basis
    assert all(edge.status == "inferred" or edge.kind == "spouse" for edge in derived)
    assert len({edge.id for edge in payload.edges}) == len(payload.edges)
    assert len({(row.position.x, row.position.y) for row in payload.people}) == len(payload.people)
    levels = hierarchy_levels(topology, "tree-proband").levels
    rows: dict[int, set[float]] = {}
    for row in payload.people:
        rows.setdefault(levels[row.person.id], set()).add(row.position.y)
    ordered = sorted(rows)
    assert all(len(values) == 1 for values in rows.values())
    assert all(min(rows[earlier]) > max(rows[later]) for earlier, later in zip(ordered, ordered[1:]))
    assert all(not path.endswith(".jsonl") and "/questions/" not in path for path in payload.files)
    for row in payload.people:
        if not row.profile.search_allowed:
            assert not row.events and row.lifespan is None
            assert not row.profile.places and not row.profile.aliases and not row.profile.obituaries
            assert row.profile.summary == "Only approved names and recorded relationships are shown for this person."
    for document in payload.documents:
        exported = tmp_path / document.url.removeprefix("data/")
        assert hashlib.sha256(exported.read_bytes()).hexdigest() == document.sha256
        assert exported.read_bytes() == (root / document.path).read_bytes()
    assert {source.id for source in payload.sources} >= {source for edge in payload.edges for source in edge.sources}
    assert {"S06", "L01", "L02", "L03"} <= {source.id for source in payload.sources}
    assert {event.person_id for event in payload.history} == {person.id for person in topology.people}
    assert len({event.id for event in payload.history}) == len(payload.history)
    sarah = [event for event in payload.history if event.person_id == "sarah-collier"]
    death = next(event for event in sarah if event.record.date == "1924-10-11")
    assert not any(event.id == "lifespan:sarah-collier:death_year" for event in sarah)
    assert any(event.id == "lifespan:sarah-collier:birth_year_range" for event in sarah)
    assert death.record.sources == ["S75"]
    assert [reference.id for reference in death.references] == ["lifespan:sarah-collier:death_year"]
    assert death.references[0].record.sources == ["S74", "S75"]
    bonnie = [event for event in payload.history if event.person_id == "bonnie"]
    assert bonnie[0].record.date == "2026-10-15"
    assert bonnie[0].record.sources == ["S09"]
    assert {reference.id for reference in bonnie[0].references} == {"lifespan:bonnie:death_year"}
    assert bonnie[0].references[0].record.sources == ["S09", "S11"]
    assert not any(event.id in {"lifespan:bonnie:death_year", "lifespan:bonnie:birth_year"} for event in bonnie)
    assert all(event.record.event != "Predeceased daughter Janet." for event in payload.history)
    assert all(event.record.event != "Predeceased his son James." for event in payload.history)
    marguerite = next(row for row in payload.people if row.person.id == "marguerite")
    relation_note = "Named as a sister who predeceased Bonnie."
    assert all(event.event != relation_note for event in marguerite.events)
    assert all(event.record.event != relation_note for event in payload.history)
    assert any(event.date == "1950" and event.sources == ["S12"] for event in marguerite.events)
    assert any(source.id == "S09" for source in payload.sources)
    janet = next(row for row in payload.people if row.person.id == "janet-barry")
    obituary_context = "Her first husband Earl predeceased her; the obituary names their son Jim Doyle."
    assert all(event.event != obituary_context for event in janet.events)
    assert all(event.record.event != obituary_context for event in payload.history)
    janet_death = next(event for event in payload.history if event.person_id == "janet-barry" and event.record.date == "2021-08-01")
    context = next(reference for reference in janet_death.references if reference.record.event == obituary_context)
    assert context.record.context_for == janet_death.record.date
    assert context.record.date == "Before 2021"
    assert context.record.sources == janet_death.record.sources == ["S38"]
    earl_death = next(event for event in payload.history if event.person_id == "earl-james-doyle" and event.record.date == "1999-11-24")
    assert earl_death.record.sources == ["S07", "S152"]
    assert "Medina Memorial" in earl_death.record.event
    assert "janet-barry" in earl_death.record.related
    for person_id in ("ivan-barry", "pauline-lewis"):
        row = next(row for row in payload.people if row.person.id == person_id)
        assert all(event.event != "Predeceased daughter Janet." for event in row.events)
        assert any("burial" in event.record.event.casefold() for event in payload.history if event.person_id == person_id)
    notice_only_fragments = ("as a sibling who predeceased him.", "siblings she joins in death.")
    assert not any(fragment in event.record.event for event in payload.history for fragment in notice_only_fragments)
    affected = {
        "william-doyle",
        "irene-doyle",
        "stanley-doyle",
        "edward-doyle",
        "thomas-doyle",
        "celeste",
        "irene",
        "mildred",
        "norman",
        "john-jr",
        "nelson",
        "joseph-piazza-sr",
    }
    for row in payload.people:
        if row.person.id in affected:
            assert row.events
            assert not any(fragment in event.event for event in row.events for fragment in notice_only_fragments)
    assert any(event.person_id == "william-doyle" and event.record.date == "1994-07-14" for event in payload.history)
    pearl = [event for event in payload.history if event.person_id == "pearl-allis"]
    assert all(event.record.date != "2026-12-05" for event in pearl)
    historical = next(event for event in pearl if event.id == "timeline:pearl-allis:2")
    assert historical.record.date == "1950" and "daughter Phyllis" in historical.record.event
    assert historical.references[0].id == "timeline:pearl-allis:4"
    assert historical.references[0].record.context_for == "1950"
    assert any(event.id == "timeline:pearl-allis:5" for event in pearl)
    restricted = {row.person.id for row in payload.people if not row.profile.search_allowed}
    for person_id in restricted:
        entries = [event for event in payload.history if event.person_id == person_id]
        assert len(entries) == 1
        assert entries[0].window.anchor is None
        assert not entries[0].record.sources and not entries[0].record.related and not entries[0].record.basis
        assert not entries[0].input
        assert entries[0].record.event == "Only approved names and recorded relationships are shown for this person."
    points = {row.person.id: row.position for row in payload.people}
    for group in payload.households:
        left, right = (points[member] for member in group.members)
        assert group.position.x == pytest.approx((left.x + right.x) / 2)
        assert group.position.y == left.y == right.y
        assert not any(
            min(left.x, right.x) < point.x < max(left.x, right.x) and point.y == left.y
            for person_id, point in points.items()
            if person_id not in group.members
        )


def test_household_layout_keeps_interleaved_people_outside_the_couple() -> None:
    """
    Reproduce a connector on the wrong side with an unrelated person between partners.

    Returns:
        None: Partners and midpoint remain adjacent without changing inputs or generations.
    """
    people = tuple(Person(identity, identity.upper(), "both", "", "unresolved") for identity in ("a", "b", "c"))
    topology = Topology(people, (Household("home", ("a", "b"), "family.json#/household"),), (), ())
    original = {"a": Point(0, 10), "c": Point(250, 10), "b": Point(500, 10), "home": Point(750, 10)}
    result = align_households(topology, original)
    assert original["home"] == Point(750, 10)
    assert result["a"].x < result["home"].x < result["b"].x
    assert result["home"].x == (result["a"].x + result["b"].x) / 2
    assert not result["a"].x < result["c"].x < result["b"].x
    assert {point.y for point in result.values()} == {10}
    assert result == align_households(topology, dict(reversed(list(original.items()))))


@pytest.mark.parametrize("register", ["| S1 | malformed |", "| S1 | [Record](https://example.org) | Note |\n" * 2])
def test_source_register_rejects_missing_columns_and_duplicate_ids(register: str) -> None:
    """
    Reject source input drift rather than silently dropping links or qualifications.

    Args:
        register (str): Malformed or duplicate synthetic source rows.

    Returns:
        None: The exporter reports a domain error.
    """
    with pytest.raises(ValueError):
        registered_sources(register)


def test_source_register_keeps_nested_links_and_escaped_pipes() -> None:
    """
    Preserve URLs containing parentheses and literal pipes in archive explanations.

    Returns:
        None: Every original Markdown cell remains byte-preserved after trimming.
    """
    record = "[Archive](https://example.org/file_(original).pdf)"
    note = r"[Original image](page.jpg), column A \| B."
    source = registered_sources(f"| S1 | {record} | {note} |\n")[0]
    assert source.record == record
    assert source.note == note


def test_pages_deployment_uses_same_run_artifact_and_required_gates() -> None:
    """
    Bind the website producer and protected deployment to the same tested source.

    Returns:
        None: The actual workflow retains source checks, event/ref limits and OIDC permissions.
    """
    root = Path(__file__).resolve().parents[1]
    workflow = yaml.load((root / ".github/workflows/ci.yml").read_text(), Loader=yaml.BaseLoader)
    jobs = workflow["jobs"]
    assert "website" in jobs["gate"]["needs"]
    assert "needs" not in jobs["website"]
    assert jobs["pages"]["needs"] == ["gate", "website"]
    condition = jobs["pages"]["if"]
    for requirement in (
        "!cancelled()",
        "github.event_name == 'push'",
        "github.event_name == 'workflow_dispatch'",
        "github.ref == 'refs/heads/master'",
        "needs.gate.result == 'success'",
        "needs.website.result == 'success'",
    ):
        assert requirement in condition
    assert jobs["pages"]["permissions"] == {"contents": "read", "pages": "write", "id-token": "write"}
    assert jobs["pages"]["environment"]["name"] == "github-pages"
    assert jobs["pages"]["steps"][-1]["with"]["artifact_name"] == "github-pages-${{ github.sha }}"
    assert jobs["website"]["with"]["revision"] == "${{ github.sha }}"


@pytest.mark.parametrize(
    "event,ref,action,expected",
    [
        ("push", "refs/heads/master", "", True),
        ("workflow_dispatch", "refs/heads/master", "", True),
        ("push", "refs/heads/example", "", False),
        ("workflow_dispatch", "refs/heads/example", "", False),
        ("push", "refs/tags/v0.0.2", "", False),
        ("pull_request", "refs/pull/7/merge", "opened", False),
    ],
)
def test_pages_event_routes(event: str, ref: str, action: str, expected: bool) -> None:
    """
    Require an explicit primary-branch event before Pages is even eligible.

    Args:
        event (str): Synthetic GitHub trigger.
        ref (str): Synthetic immutable event reference.
        action (str): PR activity, when relevant.
        expected (bool): Whether website publication is eligible before source gates.

    Returns:
        None: Feature, PR and tag events cannot publish the website.
    """
    assert route(event, ref, action)["pages"] is expected
