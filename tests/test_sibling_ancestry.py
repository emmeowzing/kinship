"""Exercise transitive shared-parent evidence and public export boundaries."""

from kinship.compiler.sibling_ancestry import SiblingReview, infer_sibling_ancestry
from kinship.domain.people import Person
from kinship.domain.relationships import Relationship
from kinship.graph.topology import RelationshipClaim, Topology

from scripts.website.export import inferred_edges

IDS = frozenset({"parent", "other", "first", "second", "third"})
SOURCES = frozenset({"S01", "S02", "S03"})
PARENT = Relationship("parent", "first", "parent-child", "documented", ("S01",))


def _topology(*edges: Relationship) -> Topology:
    return Topology(
        tuple(Person(id_, id_, "example", "", "documented") for id_ in sorted(IDS)),
        (),
        (),
        tuple(RelationshipClaim(edge, f"records.json#/{edge.a}/{edge.b}") for edge in edges),
    )


def test_transitive_proof_names_one_parent_and_preserves_every_premise() -> None:
    """The named half-sibling link constrains all parentage further along the path."""
    full = SiblingReview("first", "second", ("S02",))
    named_half = SiblingReview("third", "second", ("S03",), "parent")
    other = Relationship("other", "first", "parent-child", "documented", ("S01",))
    reviews = (named_half, full)
    results = infer_sibling_ancestry(_topology(PARENT, other), IDS, SOURCES, reviews)
    assert results == infer_sibling_ancestry(_topology(other, PARENT), IDS, SOURCES, reviews)
    assert [(lead.a, lead.b) for lead in results] == [("other", "second"), ("parent", "second"), ("parent", "third")]
    assert results[-1].sources == ("S01", "S02", "S03")
    assert results[-1].premises == ("records.json#/parent/first", "studies/sibling-reviews.json#/0", "studies/sibling-reviews.json#/1")


def test_bare_sibling_labels_conflicts_and_private_endpoints_do_not_propagate() -> None:
    """Generic claims and contradicted or unpublished premises cannot extend the bloodline."""
    review = SiblingReview("second", "first", ("S02",))
    for kind in ("sibling", "half-sibling", "step-sibling", "sibling-in-law"):
        edge = Relationship("second", "first", kind, "documented", ("S02",))
        assert not infer_sibling_ancestry(_topology(PARENT, edge), IDS, SOURCES, ())
        if kind != "sibling":
            assert not infer_sibling_ancestry(_topology(PARENT, edge), IDS, SOURCES, (review,))
    assert not infer_sibling_ancestry(_topology(PARENT), IDS - {"second"}, SOURCES, (review,))
    assert not infer_sibling_ancestry(_topology(PARENT), IDS, SOURCES - {"S02"}, (review,))
    other_parent = Relationship("other", "second", "parent-child", "documented", ("S03",))
    reverse = Relationship("second", "parent", "parent-child", "documented", ("S03",))
    for edge in (other_parent, reverse):
        assert not infer_sibling_ancestry(_topology(PARENT, edge), IDS, SOURCES, (review,))


def test_public_projection_keeps_review_provenance_and_privacy() -> None:
    """Derived links reach the website without broadening the approved endpoint set."""
    reviews = (SiblingReview("first", "second", ("S02",), "parent"), SiblingReview("second", "third", ("S03",), "parent"))
    edges = inferred_edges(_topology(PARENT), IDS, SOURCES, {}, {}, reviews)
    assert {(edge.a, edge.b) for edge in edges} == {("parent", "second"), ("parent", "third")}
    assert all(edge.status == "inferred" and edge.kind == "parent-child" for edge in edges)
    assert edges[-1].sources == ("S01", "S02", "S03")
    assert "studies/sibling-reviews.json#/0" in edges[-1].basis
    assert "studies/sibling-reviews.json#/1" in edges[-1].basis
    assert not inferred_edges(_topology(PARENT), IDS - {"second"}, SOURCES, {}, {}, reviews)
