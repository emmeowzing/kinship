"""Infer a provisional second parent from dated, sourced marriage evidence."""

from __future__ import annotations

import re
from collections import defaultdict

from kinship.analysis.history import date_window
from kinship.domain.events import LifeEvent, Lifespan
from kinship.graph.inference import PARENT_KINDS, RECORDED_PARENTS, SUPPORTED, InferredRelationship, _reachable
from kinship.graph.topology import RelationshipClaim, Topology

type Window = tuple[float, float]
type Evidence = tuple[Window, tuple[str, ...], str]
type Pair = frozenset[str]

_DATE = re.compile(r"\d{4}(?:-\d{2}(?:-\d{2})?|-\d{4})?")
_MARRIED = re.compile(r"Married\s+\S", re.I)
_BORN = re.compile(r"Born(?:[\s.,]|$)", re.I)
_ENDED = re.compile(r"(?:Divorced|Separated from|Marriage (?:ended|was annulled))(?:[\s.,]|$)", re.I)


def _bounds(value: str) -> Window | None:
    if not _DATE.fullmatch(value):
        return None
    try:
        window = date_window(value)
    except ValueError:
        return None
    return (window.start, window.end) if window.start is not None and window.end is not None else None


def _birth(
    person: str, timelines: dict[str, tuple[LifeEvent, ...]], lifespans: dict[str, Lifespan], sources: frozenset[str]
) -> Evidence | None:
    events = [
        (bounds, tuple(event.sources), f"timelines.json#/{person}/{index}")
        for index, event in enumerate(timelines.get(person, ()))
        if event.status == "recorded"
        and not event.context_for
        and _BORN.match(event.event.strip())
        and event.sources
        and sources.issuperset(event.sources)
        and (bounds := _bounds(event.date)) is not None
    ]
    register = lifespans.get(person)
    if register and register.sources and sources.issuperset(register.sources):
        interval = register.endpoint("birth")
        # A bounded age-derived interval is usable; a single circa year is not a bound.
        if interval and (not register.estimated_birth or register.birth_year_range is not None):
            events.append(
                ((float(interval[0]), float(interval[1] + 1)), tuple(register.sources), f"studies/lifetimes/lifespans.json#/{person}")
            )
    if not events:
        return None
    # An exact recorded birthday narrows a compatible year; incompatible dates block inference.
    lower = max(row[0][0] for row in events)
    upper = min(row[0][1] for row in events)
    if lower > upper or (lower == upper and not any(row[0] == (lower, upper) for row in events)):
        return None
    if any(row[0][0] != row[0][1] and lower >= row[0][1] for row in events):
        return None
    best = min(events, key=lambda row: (row[0][1] - row[0][0], row[2]))
    return (lower, upper), tuple(sorted({s for row in events for s in row[1]})), best[2]


def recorded_marriages(
    eligible: frozenset[str],
    sources: frozenset[str],
    timelines: dict[str, tuple[LifeEvent, ...]],
) -> tuple[tuple[str, str, LifeEvent, str], ...]:
    """
    Select explicit wedding observations without requiring a mirrored spouse entry.

    Args:
        eligible (frozenset[str]): Identities approved for this audience.
        sources (frozenset[str]): Registered citation identifiers.
        timelines (dict[str, tuple[LifeEvent, ...]]): Original reviewed timelines.

    Returns:
        tuple[tuple[str, str, LifeEvent, str], ...]: Dated claims and their original selectors.
    """
    return tuple(
        (person, event.related[0], event, f"timelines.json#/{person}/{index}")
        for person in sorted(eligible)
        for index, event in enumerate(timelines.get(person, ()))
        if event.status == "recorded"
        and not event.context_for
        and len(event.related) == 1
        and event.related[0] in eligible
        and event.related[0] != person
        and event.sources
        and sources.issuperset(event.sources)
        and _MARRIED.match(event.event.strip())
        and _bounds(event.date) is not None
    )


def infer_spousal_parentage(
    topology: Topology,
    eligible: frozenset[str],
    sources: frozenset[str],
    timelines: dict[str, tuple[LifeEvent, ...]],
    lifespans: dict[str, Lifespan],
    earlier: tuple[InferredRelationship, ...] = (),
) -> tuple[InferredRelationship, ...]:
    """
    Add only unambiguous spouse candidates from original, dated evidence.

    Args:
        topology (Topology): The original graph, unchanged by compilation.
        eligible (frozenset[str]): Identities approved for this inference audience.
        sources (frozenset[str]): Registered citation identifiers.
        timelines (dict[str, tuple[LifeEvent, ...]]): Original dated timeline observations.
        lifespans (dict[str, Lifespan]): Cited birth and death bounds.
        earlier (tuple[InferredRelationship, ...]): Prior compiler leads, used only to prevent collisions.

    Returns:
        tuple[InferredRelationship, ...]: Deterministic provisional parent leads with source provenance.
    """
    eligible &= frozenset(person.id for person in topology.people if person.status != "unresolved")
    parents: dict[str, dict[str, list[RelationshipClaim]]] = defaultdict(lambda: defaultdict(list))
    descendants: dict[str, set[str]] = defaultdict(set)
    marriages: dict[Pair, list[Evidence]] = defaultdict(list)
    ends: dict[Pair, list[Evidence]] = defaultdict(list)
    partners: dict[str, set[str]] = defaultdict(set)
    former: set[Pair] = set()
    incompatible: set[Pair] = set()

    for claim in topology.relationships:
        edge = claim.relationship
        pair = frozenset({edge.a, edge.b})
        if edge.kind in PARENT_KINDS | {"guardian-ward"}:
            parents[edge.b][edge.a].append(claim)
            descendants[edge.a].add(edge.b)
        if edge.kind in {"spouse", "former-spouse", "partner", "former-partner"}:
            partners[edge.a].add(edge.b)
            partners[edge.b].add(edge.a)
            incompatible.add(pair)
            if edge.kind == "former-spouse":
                former.add(pair)
            if edge.kind in {"spouse", "former-spouse"} and edge.status in SUPPORTED and edge.sources and sources.issuperset(edge.sources):
                if (window := _bounds(edge.date)) is not None:
                    # A former-spouse relationship's date is not necessarily its wedding date.
                    if edge.kind == "spouse":
                        marriages[pair].append((window, edge.sources, claim.input))
        if edge.kind in {"sibling", "half-sibling", "step-sibling", "sibling-in-law", "possible-same-person"}:
            incompatible.add(pair)

    for person, spouse, event, selector in recorded_marriages(eligible, sources, timelines):
        window = _bounds(event.date)
        if window is None:
            continue
        pair = frozenset({person, spouse})
        partners[person].add(spouse)
        partners[spouse].add(person)
        incompatible.add(pair)
        marriages[pair].append((window, tuple(event.sources), selector))

    for person in sorted(eligible):
        for index, event in enumerate(timelines.get(person, ())):
            if event.status != "recorded" or event.context_for or not event.sources or not sources.issuperset(event.sources):
                continue
            if len(event.related) != 1 or event.related[0] == person or not _ENDED.match(event.event.strip()):
                continue
            pair = frozenset({person, event.related[0]})
            former.add(pair)
            if (window := _bounds(event.date)) is not None:
                ends[pair].append((window, tuple(event.sources), f"timelines.json#/{person}/{index}"))

    prior_children = {lead.b for lead in earlier if lead.kind == "biological-parent-child"}
    for lead in earlier:
        if lead.kind == "biological-parent-child":
            descendants[lead.a].add(lead.b)

    proposals: dict[str, InferredRelationship] = {}
    for child, by_parent in sorted(parents.items()):
        if child not in eligible or child in prior_children or len(by_parent) != 1:
            continue
        known, claims = next(iter(by_parent.items()))
        if known not in eligible or any(c.relationship.kind not in RECORDED_PARENTS for c in claims):
            continue
        named = [
            claim
            for claim in claims
            if claim.relationship.status in SUPPORTED and claim.relationship.sources and sources.issuperset(claim.relationship.sources)
        ]
        birth = _birth(child, timelines, lifespans, sources)
        if not named or birth is None:
            continue
        (born_first, born_last), birth_sources, birth_input = birth
        candidates = []
        for spouse in sorted(partners[known] & eligible - {child}):
            pair = frozenset({known, spouse})
            starts = marriages[pair]
            if not starts or (pair in former and not ends[pair]):
                continue
            # Both dates must describe the same union; an unknown competing union is not ruled out.
            earliest_start = max(item[0][0] for item in starts)
            latest_start = min(item[0][1] for item in starts)
            if earliest_start > latest_start or latest_start > born_first:
                continue
            if any(born_last >= item[0][0] for item in ends[pair]):
                continue
            if any(
                (life := lifespans.get(parent)) is not None
                and life.sources
                and sources.issuperset(life.sources)
                and (death := life.endpoint("death")) is not None
                and born_last >= death[0]
                for parent in (known, spouse)
            ):
                continue
            other_pairs = {frozenset({parent, other}) for parent in (known, spouse) for other in partners[parent] - {known, spouse}}
            if any(
                not marriages[other]
                or (any(item[0][0] <= born_last for item in marriages[other]) and not any(item[0][1] < born_first for item in ends[other]))
                for other in other_pairs
            ):
                continue
            if frozenset({child, spouse}) in incompatible or _reachable(descendants, child, spouse):
                continue
            premises = {birth_input, *(item[2] for item in starts), *(claim.input for claim in named)}
            citations = {
                *birth_sources,
                *(s for item in starts for s in item[1]),
                *(s for claim in named for s in claim.relationship.sources),
            }
            candidates.append(
                InferredRelationship(
                    spouse,
                    child,
                    "biological-parent-child",
                    "birth-during-recorded-marriage",
                    tuple(sorted(citations)),
                    tuple(sorted(premises)),
                )
            )
        if len(candidates) == 1:
            proposals[child] = candidates[0]
    for lead in proposals.values():
        descendants[lead.a].add(lead.b)
    return tuple(lead for lead in proposals.values() if not _reachable(descendants, lead.b, lead.a))
