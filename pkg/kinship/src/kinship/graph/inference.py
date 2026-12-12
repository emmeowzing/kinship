"""Derive bounded relationship leads without rewriting reviewed evidence."""

from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
from typing import Literal

from attrs import frozen

from kinship.graph.topology import RelationshipClaim, Topology

SUPPORTED = frozenset({"documented", "transcription-supported"})
RECORDED_PARENTS = frozenset({"parent-child", "biological-parent-child"})
PARENT_KINDS = RECORDED_PARENTS | {"adoptive-parent-child", "foster-parent-child", "step-parent-stepchild"}
SIBLING_KINDS = frozenset({"sibling", "half-sibling", "step-sibling", "sibling-in-law"})


@frozen
class SiblingProof:
    """
    Record an explicitly reviewed biological sibling assertion.

    Attributes:
        first (str): First sibling identity.
        second (str): Second sibling identity.
        sources (tuple[str, ...]): Registered sources establishing the biological relationship.
        selector (str): Exact reviewed assertion selector.
        shared_parent (str | None): Named shared parent for a half-sibling assertion, or None for explicit full siblinghood.
    """

    first: str
    second: str
    sources: tuple[str, ...]
    selector: str
    shared_parent: str | None = None


@frozen
class InferredRelationship:
    """
    Retain a distinct cited graph lead, never a replacement for an original claim.

    Attributes:
        a (str): Parent or first sibling identity.
        b (str): Child or second sibling identity.
        kind (Literal["biological-parent-child", "parent-child", "sibling"]): Scoped derived relation.
        rule (str): Identifier for the derivation rule.
        sources (tuple[str, ...]): Registered citations supporting the premises.
        premises (tuple[str, ...]): Exact selectors for all original assertions used.
    """

    a: str
    b: str
    kind: Literal["biological-parent-child", "parent-child", "sibling"]
    rule: str
    sources: tuple[str, ...]
    premises: tuple[str, ...]


def _lead(
    a: str,
    b: str,
    kind: Literal["biological-parent-child", "parent-child", "sibling"],
    rule: str,
    claims: tuple[RelationshipClaim, ...],
    proof: SiblingProof | None = None,
) -> InferredRelationship:
    """
    Carry original citations and exact reviewed selectors into a lead.

    Args:
        a (str): Parent or first sibling identity.
        b (str): Child or second sibling identity.
        kind (Literal["biological-parent-child", "parent-child", "sibling"]): Derived relationship kind.
        rule (str): Stable derivation rule identifier.
        claims (tuple[RelationshipClaim, ...]): Original reviewed parent assertions.
        proof (SiblingProof | None): Explicit reviewer-supplied biological sibling assertion if required.

    Returns:
        InferredRelationship: Qualified lead with deduplicated provenance.
    """
    sources = {source for claim in claims for source in claim.relationship.sources}
    premises = {claim.input for claim in claims}
    if proof is not None:
        sources.update(proof.sources)
        premises.add(proof.selector)
    return InferredRelationship(a, b, kind, rule, tuple(sorted(sources)), tuple(sorted(premises)))


def _reachable(descendants: dict[str, set[str]], root: str, target: str) -> bool:
    """
    Detect paths through named parent assertions without assuming an acyclic source.

    Args:
        descendants (dict[str, set[str]]): Parent-to-children adjacency.
        root (str): Starting identity.
        target (str): Identity to detect.

    Returns:
        bool: Whether an explicit path reaches the target.
    """
    queue = [root]
    seen = {root}
    for person in queue:
        for child in descendants.get(person, ()):
            if child == target:
                return True
            if child not in seen:
                seen.add(child)
                queue.append(child)
    return False


def infer_relationships(
    topology: Topology,
    eligible: frozenset[str],
    registered_sources: frozenset[str],
    proofs: tuple[SiblingProof, ...] = (),
) -> tuple[InferredRelationship, ...]:
    """
    Project conservative leads from original assertions in one pass.

    Args:
        topology (Topology): Reviewed graph, not mutated by the compiler.
        eligible (frozenset[str]): Identities permitted in the output's audience.
        registered_sources (frozenset[str]): Exact admissible source register keys.
        proofs (tuple[SiblingProof, ...]): Separately reviewed biological sibling assertions, not inferred from labels.

    Returns:
        tuple[InferredRelationship, ...]: Stable deduplicated leads, separate from original assertions.
    """
    people = eligible & {person.id for person in topology.people}
    parent_claims: dict[str, dict[str, RelationshipClaim]] = defaultdict(dict)
    biological: dict[str, dict[str, RelationshipClaim]] = defaultdict(dict)
    descendants: dict[str, set[str]] = defaultdict(set)
    sibling_claims: set[frozenset[str]] = set()
    contradictory_siblings: set[frozenset[str]] = set()
    existing_parents: set[tuple[str, str]] = set()
    existing_biological: dict[str, set[str]] = defaultdict(set)
    incompatible_pairs: set[frozenset[str]] = set()

    for claim in sorted(topology.relationships, key=lambda item: item.input):
        edge = claim.relationship
        if edge.kind in {"step-sibling", "sibling-in-law", "spouse", "former-spouse", "partner", "former-partner"}:
            incompatible_pairs.add(frozenset({edge.a, edge.b}))
        if edge.kind in SIBLING_KINDS:
            pair = frozenset({edge.a, edge.b})
            sibling_claims.add(pair)
            if edge.kind != "sibling":
                contradictory_siblings.add(pair)
        if edge.kind not in PARENT_KINDS or edge.a == edge.b:
            continue
        existing_parents.add((edge.a, edge.b))
        if edge.kind == "biological-parent-child":
            existing_biological[edge.b].add(edge.a)
        # Include reported and unresolved parent edges for cycle avoidance, never as premises.
        descendants[edge.a].add(edge.b)
        if (
            edge.kind not in RECORDED_PARENTS
            or edge.status not in SUPPORTED
            or not edge.sources
            or not set(edge.sources) <= registered_sources
            or not {edge.a, edge.b} <= people
        ):
            continue
        parent_claims[edge.b].setdefault(edge.a, claim)
        if edge.kind == "biological-parent-child":
            biological[edge.b].setdefault(edge.a, claim)

    families: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for person, parents in parent_claims.items():
        if len(parents) == 2:
            families[tuple(sorted(parents))].append(person)
    siblings = []
    for parent_pair, children in sorted(families.items()):
        for first, second in combinations(sorted(children), 2):
            if (
                frozenset({first, second}) in sibling_claims | incompatible_pairs
                or _reachable(descendants, first, second)
                or _reachable(descendants, second, first)
            ):
                continue
            premises = tuple(parent_claims[child][parent] for child in (first, second) for parent in parent_pair)
            siblings.append(_lead(first, second, "sibling", "two-shared-recorded-parents", premises))

    proposed: dict[tuple[str, str], InferredRelationship] = {}
    for proof in sorted(proofs, key=lambda item: item.selector):
        first, second = proof.first, proof.second
        if (
            first == second
            or not {first, second} <= people
            or not proof.selector
            or not proof.sources
            or not set(proof.sources) <= registered_sources
            or frozenset({first, second}) in incompatible_pairs
            or (proof.shared_parent is None and frozenset({first, second}) in contradictory_siblings)
        ):
            continue
        for given, other in ((first, second), (second, first)):
            for parent, claim in biological.get(given, {}).items():
                if (proof.shared_parent is not None and parent != proof.shared_parent) or parent == other:
                    continue
                if (parent, other) in existing_parents or _reachable(descendants, other, parent):
                    continue
                lead = _lead(parent, other, "biological-parent-child", "reviewed-shared-biological-parent", (claim,), proof)
                key = (parent, other)
                previous = proposed.get(key)
                if previous:
                    lead = InferredRelationship(
                        *key,
                        lead.kind,
                        lead.rule,
                        tuple(sorted(set(previous.sources) | set(lead.sources))),
                        tuple(sorted(set(previous.premises) | set(lead.premises))),
                    )
                proposed[key] = lead

    counts = Counter(child for _, child in proposed)
    allowed = {(parent, child): lead for (parent, child), lead in proposed.items() if len(existing_biological[child]) + counts[child] <= 2}
    # Check simultaneous proposals against one another: a batch cannot close a cycle.
    for parent, child in allowed:
        descendants[parent].add(child)
    parent_leads = [lead for (parent, child), lead in sorted(allowed.items()) if not _reachable(descendants, child, parent)]
    return tuple(parent_leads + siblings)
