"""Exercise conservative one-pass sibling and biological parent derivation."""

from pathlib import Path

from kinship.domain.people import Person
from kinship.domain.relationships import Relationship
from kinship.graph.inference import SiblingProof, infer_relationships
from kinship.graph.topology import RelationshipClaim, Topology, load_topology

IDS = frozenset({"p1", "p2", "p3", "first", "second", "third"})
SOURCES = frozenset({"S01", "S02", "S03"})


def _topology(*edges: Relationship) -> Topology:
    return Topology(
        tuple(Person(id_, id_, "example", "", "documented") for id_ in sorted(IDS)),
        (),
        (),
        tuple(RelationshipClaim(edge, f"records.json#edges/{index}") for index, edge in enumerate(edges)),
    )


def test_two_recorded_parents_make_one_cited_sibling_lead_without_reversing_facts() -> None:
    rows = (
        Relationship("p1", "first", "parent-child", "documented", ("S01",)),
        Relationship("p2", "first", "parent-child", "documented", ("S01",)),
        Relationship("p1", "second", "parent-child", "documented", ("S02",)),
        Relationship("p2", "second", "parent-child", "transcription-supported", ("S02",)),
        Relationship("p1", "third", "parent-child", "documented", ("S02",)),
        Relationship("p2", "third", "parent-child", "family-reported", ("S02",)),
    )
    (sibling,) = infer_relationships(_topology(*rows), IDS, SOURCES)
    assert (sibling.a, sibling.b, sibling.kind) == ("first", "second", "sibling")
    assert sibling.sources == ("S01", "S02")
    assert len(sibling.premises) == 4
    assert infer_relationships(_topology(*reversed(rows)), IDS, SOURCES)[0].sources == sibling.sources
    assert not infer_relationships(_topology(*rows), IDS - {"second"}, SOURCES)
    assert not infer_relationships(_topology(*rows, Relationship("second", "first", "sibling", "documented", ("S03",))), IDS, SOURCES)


def test_parent_transfer_requires_explicit_biological_scope_and_is_not_transitive() -> None:
    topology = _topology(
        Relationship("p1", "first", "biological-parent-child", "documented", ("S01",)),
        Relationship("p2", "first", "biological-parent-child", "documented", ("S01",)),
        Relationship("second", "first", "sibling", "documented", ("S02",)),
    )
    assert not infer_relationships(topology, IDS, SOURCES)
    first_proof = SiblingProof("first", "second", ("S02",), "review.json#full")
    unchained = SiblingProof("second", "third", ("S03",), "review.json#second")
    inferred = infer_relationships(topology, IDS, SOURCES, (first_proof, unchained))
    assert [(lead.a, lead.b) for lead in inferred] == [("p1", "second"), ("p2", "second")]
    assert all(lead.sources == ("S01", "S02") and "review.json#full" in lead.premises for lead in inferred)
    named_half = SiblingProof("first", "second", ("S02",), "review.json#half", "p1")
    assert [(lead.a, lead.b) for lead in infer_relationships(topology, IDS, SOURCES, (named_half,))] == [("p1", "second")]
    missing_proof = SiblingProof("first", "second", ("S404",), "review.json#missing")
    assert not infer_relationships(topology, IDS, SOURCES, (missing_proof,))


def test_transfer_refuses_cycles_conflicting_parent_sets_and_nonbiological_premises() -> None:
    proof = SiblingProof("first", "second", ("S02",), "review.json#full")
    spouse = Relationship("first", "second", "step-sibling", "documented", ("S01",))
    direct = Relationship("p1", "first", "biological-parent-child", "documented", ("S01",))
    cyclic = Relationship("second", "p1", "parent-child", "documented", ("S03",))
    assert not infer_relationships(_topology(direct, cyclic), IDS, SOURCES, (proof,))
    assert not infer_relationships(_topology(direct, spouse), IDS, SOURCES, (proof,))
    second = Relationship("p2", "second", "biological-parent-child", "documented", ("S01",))
    third = Relationship("p3", "second", "biological-parent-child", "documented", ("S01",))
    assert not infer_relationships(_topology(direct, second, third), IDS, SOURCES, (proof,))
    adoption = Relationship("p1", "first", "adoptive-parent-child", "documented", ("S01",))
    assert not infer_relationships(_topology(adoption), IDS, SOURCES, (proof,))


def test_actual_fackler_records_can_derive_sibling_leads_without_unknown_parent_edges() -> None:
    root = Path(__file__).resolve().parents[1]
    data = load_topology(root)
    selected = frozenset({"jonathan-jr", "leonard", "jonathan-sr", "elizabeth-older"})
    (lead,) = infer_relationships(data, selected, frozenset({"S32"}))
    assert (lead.a, lead.b, lead.kind, lead.sources) == ("jonathan-jr", "leonard", "sibling", ("S32",))
    assert all(selector.startswith("studies/fackler-leads/relationships.json#edges/") for selector in lead.premises)
