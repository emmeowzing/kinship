"""Verify dated one-sided marriage evidence and conservative graph projection."""

from kinship.compiler.spousal_parentage import infer_spousal_parentage
from kinship.domain.events import LifeEvent, Lifespan
from kinship.domain.people import Person
from kinship.domain.relationships import Relationship
from kinship.graph.topology import RelationshipClaim, Topology

from scripts.website.export import inferred_edges, marriage_edges

PEOPLE = frozenset({"known", "spouse", "child", "other"})
SOURCES = frozenset({"S01", "S02", "S03", "S04"})
PARENT = Relationship("known", "child", "parent-child", "documented", ("S01",))
MARRIAGE = LifeEvent("1885-02-10", "Married Spouse.", "recorded", ["S02"], related=["spouse"])
BIRTH = LifeEvent("1887-05-01", "Born in town.", "recorded", ["S03"])


def _topology(*edges: Relationship) -> Topology:
    return Topology(
        tuple(Person(id_, id_, "test", "", "documented") for id_ in sorted(PEOPLE)),
        (),
        (),
        tuple(RelationshipClaim(edge, f"relationships.json#/{i}") for i, edge in enumerate(edges)),
    )


def test_a_single_record_supports_the_marriage_and_the_inferred_plot_edge() -> None:
    """Use one spouse's record without promoting the inferred parent edge to documented."""
    topology = _topology(PARENT)
    timelines: dict[str, tuple[LifeEvent, ...]] = {"known": (MARRIAGE,), "child": (BIRTH,)}
    (marriage,) = marriage_edges(topology, PEOPLE, SOURCES, timelines)
    assert (marriage.a, marriage.b, marriage.kind, marriage.sources) == ("known", "spouse", "spouse", ("S02",))
    (edge,) = inferred_edges(topology, PEOPLE, SOURCES, timelines, {})
    assert (edge.a, edge.b, edge.status, edge.kind) == ("spouse", "child", "inferred", "biological-parent-child")
    assert edge.sources == ("S01", "S02", "S03")
    assert "timelines.json#/known/0" in edge.basis
    assert "timelines.json#/child/0" in edge.basis
    assert len(topology.relationships) == 1


def test_dates_must_support_the_whole_birth_window() -> None:
    """Permit a bounded age estimate only if no part straddles the wedding or exit."""
    wedding = Relationship("known", "spouse", "spouse", "documented", ("S02",), date="1885")
    topology = _topology(PARENT, wedding)
    assert infer_spousal_parentage(
        topology, PEOPLE, SOURCES, {}, {"child": Lifespan(["S03"], birth_year_range=(1886, 1888), estimated_birth=True)}
    )
    assert not infer_spousal_parentage(topology, PEOPLE, SOURCES, {}, {"child": Lifespan(["S03"], birth_year=1885)})
    assert not infer_spousal_parentage(topology, PEOPLE, SOURCES, {}, {"child": Lifespan(["S03"], birth_year=1887, estimated_birth=True)})
    death = {"child": Lifespan(["S03"], birth_year=1887), "spouse": Lifespan(["S04"], death_year=1887)}
    assert not infer_spousal_parentage(topology, PEOPLE, SOURCES, {}, death)
    assert not infer_spousal_parentage(topology, PEOPLE, SOURCES, {}, {})


def test_parent_records_other_unions_and_nonpublic_people_block_the_inference() -> None:
    """Leave family reports, stepfamilies and alternative marriages untouched."""
    timelines: dict[str, tuple[LifeEvent, ...]] = {"known": (MARRIAGE,), "child": (BIRTH,)}
    opposite = Relationship("spouse", "child", "parent-child", "family-reported", ("S04",))
    conflicting = Relationship("other", "child", "parent-child", "documented", ("S04",))
    step = Relationship("spouse", "child", "step-parent-stepchild", "documented", ("S04",))
    competitor = Relationship("known", "other", "spouse", "documented", ("S04",))
    for edge in (opposite, conflicting, step, competitor):
        assert not infer_spousal_parentage(_topology(PARENT, edge), PEOPLE, SOURCES, timelines, {})
    assert not infer_spousal_parentage(_topology(PARENT), PEOPLE - {"child"}, SOURCES, timelines, {})
    assert not infer_spousal_parentage(_topology(PARENT), PEOPLE, SOURCES - {"S02"}, timelines, {})
    divorce = LifeEvent("1886-05-01", "Divorced Spouse.", "recorded", ["S04"], related=["spouse"])
    assert not infer_spousal_parentage(_topology(PARENT), PEOPLE, SOURCES, {**timelines, "known": (MARRIAGE, divorce)}, {})
    assert not infer_spousal_parentage(_topology(PARENT), PEOPLE, SOURCES, timelines, {"child": Lifespan(["S04"], birth_year=1881)})
