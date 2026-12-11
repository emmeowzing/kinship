"""
Track public marriage-record searches separately from relationship claims.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from attrs import frozen
from kinship.graph.topology import load_topology
from kinship.research.inventory import profiles
from kinship.storage.paths import data_root
from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER

from kinship_questions.workflow.context import load_context
from kinship_questions.workflow.privacy import standard_research

QUESTION = "family.marriages"
LEDGER = Path("research/questions/marriage-searches.json")
NY = re.compile(r"(?:^|,\s*)(?:New York(?: State)?|NY)(?:$|,)|\bNew York City\b", re.I)
Disposition = Literal[
    "original-inspected", "index-match", "other-evidence", "search-incomplete", "searched-no-match", "coverage-or-access-gap", "outside-ny"
]


@frozen
class Search:
    """
    Preserve the citation and bounded public coverage of one reviewed search.

    Attributes:
        people (tuple[str, str]): Sorted exact identity IDs.
        searched_on (str): Day when evidence was reviewed.
        disposition (Disposition): What the actual inspection supports.
        source (str): HTTPS URL of the public record, search interface or policy.
        locator (str): Image, entry, collection or policy locator.
        coverage (str): Names, jurisdiction, dates and coverage, without private details.
        finding (str): Precise support for the disposition, or why a record remains absent.
    """

    people: tuple[str, str]
    searched_on: str
    disposition: Disposition
    source: str
    locator: str
    coverage: str
    finding: str


def marriage_docket(root: Path) -> dict[str, object]:
    """
    Derive one docket per known spouse pair without assuming the marriage venue.

    Args:
        root (Path): Existing Kinship archive or repository.

    Returns:
        dict[str, object]: Full docket, disposition counts and binding completion state.


    """
    path = data_root(root) / LEDGER
    return _compile(root, Codec(list[Search]).read(path) if path.exists() else [])


def _compile(root: Path, searches: list[Search]) -> dict[str, object]:
    """
    Reconcile stored public searches with the current validated spouse claims.

    Args:
        root (Path): Existing Kinship archive or repository.
        searches (list[Search]): Stored, bounded source inspections.

    Returns:
        dict[str, object]: A deterministic docket covering all known spouse pairs.

    Raises:
        ValueError: An entry has no current couple, scope or public source, or is duplicated.
    """
    topology = load_topology(root)
    people = {p.id: p for p in topology.people}
    profile = profiles(root)
    pairs: dict[tuple[str, str], set[str]] = defaultdict(set)
    for claim in topology.relationships:
        edge = claim.relationship
        if edge.kind in {"spouse", "former-spouse"}:
            left, right = sorted((edge.a, edge.b))
            pairs[left, right].update(edge.sources)

    # Exact record evidence can identify a couple before the graph is updated.
    for search in searches:
        left, right = search.people
        if search.disposition in {"original-inspected", "index-match"} and left < right and left in people and right in people:
            pairs.setdefault(search.people, set())

    context = load_context(root)
    eligible = {person_id for person_id, person in context.people.items() if standard_research(person)}
    evidence: dict[tuple[str, str], list[Search]] = defaultdict(list)
    seen: set[tuple[tuple[str, str], str, str, str, Disposition]] = set()
    for search in searches:
        key = (search.people, search.searched_on, search.source, search.locator, search.disposition)
        url = urlsplit(search.source)
        if (
            search.people not in pairs
            or date.fromisoformat(search.searched_on).isoformat() != search.searched_on
            or url.scheme != "https"
            or not url.hostname
            or url.username
            or url.password
            or not all(value.strip() for value in (search.locator, search.coverage, search.finding))
            or key in seen
        ):
            raise ValueError(f"Invalid or duplicate marriage search: {search.people}")
        seen.add(key)
        evidence[search.people].append(search)

    rows = []
    counts: Counter[str] = Counter()
    for pair, sources in sorted(pairs.items()):
        if not all(person in eligible for person in pair):
            continue
        reviewed = evidence[pair]
        places = sorted({place for pid in pair for place in profile[pid].places if NY.search(place)})
        findings = {search.disposition for search in reviewed}
        # Only a reviewed outside-NY venue can remove an otherwise plausible pair.
        # Unknown locality remains in the docket rather than silently escaping the gate.
        status = (
            "original-inspected"
            if "original-inspected" in findings
            else "index-match"
            if "index-match" in findings
            else "outside-ny"
            if "outside-ny" in findings and len(findings) == 1
            else "searched-no-match"
            if "searched-no-match" in findings
            else "coverage-or-access-gap"
            if "coverage-or-access-gap" in findings
            else "needs-public-search"
            if places
            else "needs-locality-review"
        )
        counts[status] += 1
        rows.append(
            {
                "people": pair,
                "names": [people[pid].name for pid in pair],
                "ny_clues": places,
                "relationship_sources": sorted(sources),
                "status": status,
                "original_verified": status == "original-inspected",
                "searches": [CONVERTER.unstructure(search) for search in reviewed],
            }
        )
    # Keep possible household pairs as leads, never as inferred legal spouses.
    household_leads = sorted(
        {
            (left, right)
            for group in topology.households
            if len(group.members) == 2
            for left, right in [sorted(group.members)]
            if (left, right) not in pairs and left in eligible and right in eligible
        }
    )
    unresolved = counts["needs-public-search"] + counts["needs-locality-review"]
    return {
        "question": QUESTION,
        "pairs": len(rows),
        "ny_clue_pairs": sum(bool(row["ny_clues"]) for row in rows),
        "unresolved": unresolved,
        "by_status": dict(counts),
        "complete": unresolved == 0,
        "couples": rows,
        "household_lead_count": len(household_leads),
        "household_leads": household_leads,
    }
