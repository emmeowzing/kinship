"""Propagate parentage only along reviewed, source-bound sibling paths."""

from __future__ import annotations

from collections import defaultdict, deque

from attrs import frozen

from kinship.graph.inference import (
    PARENT_KINDS,
    RECORDED_PARENTS,
    SUPPORTED,
    InferredRelationship,
    _reachable,
)
from kinship.graph.topology import RelationshipClaim, Topology


@frozen
class SiblingReview:
    """
    Name the shared parent, or leave it empty for explicit full siblings.

    Attributes:
        first (str): First reviewed sibling identity.
        second (str): Second reviewed sibling identity.
        sources (tuple[str, ...]): Citations that establish the scope of the sibling relationship.
        shared_parent (str): Explicit shared parent identity, empty only for explicit full siblinghood.
    """

    first: str
    second: str
    sources: tuple[str, ...]
    shared_parent: str = ""


def infer_sibling_ancestry(
    topology: Topology,
    eligible: frozenset[str],
    sources: frozenset[str],
    reviews: tuple[SiblingReview, ...],
) -> tuple[InferredRelationship, ...]:
    """
    Reach a fixed point from recorded parents while preserving original evidence.

    Args:
        topology (Topology): Original relationship graph, unchanged by compilation.
        eligible (frozenset[str]): Identities already approved for this output.
        sources (frozenset[str]): Source IDs registered for this archive.
        reviews (tuple[SiblingReview, ...]): Reviewed sibling evidence, never inferred from a label.

    Returns:
        tuple[InferredRelationship, ...]: Acyclic, provisional parent edges with original selectors.
    """
    eligible &= frozenset(person.id for person in topology.people if person.status != "unresolved")
    parents: dict[str, set[str]] = defaultdict(set)
    descendants: dict[str, set[str]] = defaultdict(set)
    incompatible: set[frozenset[str]] = set()
    half: set[frozenset[str]] = set()
    seeds: dict[str, list[RelationshipClaim]] = defaultdict(list)
    for claim in topology.relationships:
        edge = claim.relationship
        pair = frozenset((edge.a, edge.b))
        if edge.kind in {
            "step-sibling",
            "sibling-in-law",
            "spouse",
            "former-spouse",
            "partner",
            "former-partner",
            "possible-same-person",
        }:
            incompatible.add(pair)
        if edge.kind == "half-sibling":
            half.add(pair)
        if edge.kind in PARENT_KINDS | {"guardian-ward"}:
            descendants[edge.a].add(edge.b)
            if edge.kind in RECORDED_PARENTS:
                parents[edge.b].add(edge.a)
                if edge.status in SUPPORTED and edge.sources and sources.issuperset(edge.sources) and {edge.a, edge.b} <= eligible:
                    seeds[edge.a].append(claim)

    links: dict[str, list[tuple[str, str, SiblingReview]]] = defaultdict(list)
    for index, review in enumerate(reviews):
        left, right = sorted((review.first, review.second))
        pair = frozenset((left, right))
        if (
            left == right
            or not pair <= eligible
            or not review.sources
            or not sources.issuperset(review.sources)
            or pair in incompatible
            or (not review.shared_parent and pair in half)
            or (review.shared_parent and review.shared_parent not in eligible - pair)
            or _reachable(descendants, left, right)
            or _reachable(descendants, right, left)
        ):
            continue
        selector = f"studies/sibling-reviews.json#/{index}"
        links[left].append((right, selector, review))
        links[right].append((left, selector, review))

    proposals: dict[tuple[str, str], InferredRelationship] = {}
    for parent, claims in sorted(seeds.items()):
        for claim in sorted(claims, key=lambda item: item.input):
            root = claim.relationship.b
            # Unweighted shortest proof, with stable ordering independent of topology traversal.
            queue: deque[tuple[str, tuple[str, ...], tuple[str, ...]]] = deque(
                [(root, tuple(claim.relationship.sources), (claim.input,))]
            )
            seen = {root}
            while queue:
                child, citations, premises = queue.popleft()
                for peer, selector, review in sorted(links[child], key=lambda item: (item[0], item[1])):
                    if (
                        peer in seen
                        or peer == parent
                        or frozenset((peer, parent)) in incompatible
                        or (review.shared_parent and review.shared_parent != parent)
                        or _reachable(descendants, peer, parent)
                        or (peer in descendants[parent] and parent not in parents[peer])
                        # An explicit full-sibling assertion with nonoverlapping named parents is a conflict,
                        # not authorization to complete both sets. A named shared parent is narrower.
                        or (not review.shared_parent and parents[child] and parents[peer] and not parents[child] & parents[peer])
                        or (parent not in parents[peer] and len(parents[peer]) >= 2)
                    ):
                        continue
                    seen.add(peer)
                    support = tuple(sorted(set(citations) | set(review.sources)))
                    evidence = (*premises, selector)
                    queue.append((peer, support, evidence))
                    if parent in parents[peer]:
                        continue
                    candidate = InferredRelationship(
                        parent,
                        peer,
                        "parent-child",
                        "reviewed-sibling-ancestry",
                        support,
                        tuple(sorted(evidence)),
                    )
                    key = (parent, peer)
                    previous = proposals.get(key)
                    if previous is None or (len(candidate.premises), candidate.premises) < (len(previous.premises), previous.premises):
                        proposals[key] = candidate

    by_child: dict[str, set[str]] = defaultdict(set)
    for parent, child in proposals:
        by_child[child].add(parent)
    candidates = {key: lead for key, lead in proposals.items() if len(by_child[lead.b] | parents[lead.b]) <= 2}
    for parent, child in candidates:
        descendants[parent].add(child)
    return tuple(lead for (parent, child), lead in sorted(candidates.items()) if not _reachable(descendants, child, parent))
