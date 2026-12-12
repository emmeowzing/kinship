"""
Read graph context and source fingerprints without performing external research.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import deque
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from attrs import field, frozen
from kinship.domain.events import LifeEvent, Lifespan
from kinship.domain.people import Person, Profile
from kinship.graph.topology import load_topology
from kinship.research.inventory import profiles
from kinship.research.periphery import PeripheralInputs
from kinship.storage.json import array, object_map, read_json
from kinship.storage.paths import data_root
from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER

from kinship_questions.exceptions import QuestionError

if TYPE_CHECKING:
    from kinship.graph.topology import Topology


def digest(value: object) -> str:
    """
    Hash a canonical JSON value without mutating the caller's data.

    Args:
        value (object): JSON-compatible value.

    Returns:
        str: SHA-256 digest independent of mapping order and formatting.
    """
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def traversal(topology: Topology) -> tuple[str, ...]:
    """
    Traverse every component once in stable breadth-first order.

    Args:
        topology (Topology): Validated person graph, including cycles and isolates.

    Returns:
        tuple[str, ...]: All independent person IDs; household connectors are excluded.
    """
    neighbors = topology.neighbors()
    visited: set[str] = set()
    ordered: list[str] = []
    for start in sorted(neighbors):
        if start in visited:
            continue
        queue = deque([start])
        visited.add(start)
        while queue:
            person = queue.popleft()
            ordered.append(person)
            for neighbor in sorted(neighbors[person] - visited):
                visited.add(neighbor)
                queue.append(neighbor)
    return tuple(ordered)


@frozen
class PersonContext:
    """
    Retain supported local observations separately from question-specific answers.

    Attributes:
        person (Person): Stable identity and evidence classification.
        profile (Profile): Existing scope, summary and next records.
        payload (dict[str, object]): Structured local evidence offered to the researcher.
        digest (str): Exact context identity for stale-response rejection.
    """

    person: Person
    profile: Profile
    payload: dict[str, object]
    digest: str


@frozen
class Context:
    """
    Own one local graph snapshot and its per-person research inputs.

    Attributes:
        root (Path): Resolved editable archive directory.
        people (dict[str, PersonContext]): All people in deterministic traversal order.
        peripheral (frozenset[str]): Reviewed identities held outside the Whole tree.
    """

    root: Path
    people: dict[str, PersonContext]
    peripheral: frozenset[str] = field(factory=frozenset)


def load_context(root: Path) -> Context:
    """
    Load every person and retained evidence without narrowing the graph.

    Args:
        root (Path): Existing repository or flat archive.

    Returns:
        Context: Current immutable observations with content fingerprints.

    Raises:
        QuestionError: An empty graph would make completeness vacuous.
    """
    archive = data_root(root)
    topology = load_topology(archive)
    if not topology.people:
        raise QuestionError("The questionnaire requires at least one person")
    metadata = profiles(archive)
    timelines = Codec(dict[str, list[LifeEvent]]).read(archive / "timelines.json")
    extra: dict[str, list[dict[str, object]]] = {}
    for filename in ("research/travel.json", "research/historical-records.json", "research/work.json"):
        path = archive / filename
        extra[filename] = [object_map(row) for row in array(read_json(path))] if path.exists() else []
    lifespan_path = archive / "studies/lifetimes/lifespans.json"
    lifespans = Codec(dict[str, Lifespan]).read(lifespan_path) if lifespan_path.exists() else {}

    # Include local relation evidence, without deriving parentage from folders.
    people = {person.id: person for person in topology.people}
    contexts: dict[str, PersonContext] = {}
    for person_id in traversal(topology):
        memberships = tuple(group for group in topology.households if person_id in group.members)
        owners = {person_id, *(group.id for group in memberships)}
        payload: dict[str, object] = {
            "person": CONVERTER.unstructure(people[person_id]),
            "profile": CONVERTER.unstructure(metadata[person_id]),
            "timeline": CONVERTER.unstructure(timelines.get(person_id, [])),
            "lifespan": CONVERTER.unstructure(lifespans.get(person_id)),
            "relationships": CONVERTER.unstructure(
                tuple(claim for claim in topology.relationships if person_id in (claim.relationship.a, claim.relationship.b))
            ),
            "households": CONVERTER.unstructure(memberships),
            "lineage_layout": CONVERTER.unstructure(
                tuple(link for link in topology.lineage if link.ancestor in owners or link.child == person_id)
            ),
            "other_records": {
                filename: [
                    row
                    for row in rows
                    if row.get("person_id") == person_id
                    or row.get("id") == person_id
                    or (isinstance(row.get("people"), list) and person_id in array(row["people"]))
                ]
                for filename, rows in extra.items()
                if filename != "research/work.json" or any(row.get("person_id") == person_id for row in rows)
            },
        }
        contexts[person_id] = PersonContext(people[person_id], metadata[person_id], payload, digest(payload))
    peripheral = peripheral_contexts(archive, frozenset(contexts))
    return Context(archive, {**contexts, **peripheral}, frozenset(peripheral))


def peripheral_contexts(archive: Path, core_ids: frozenset[str]) -> dict[str, PersonContext]:
    """
    Prepare PDF-review packets from the same retained peripheral inputs as the website.

    Args:
        archive (Path): Editable archive that owns the optional peripheral register.
        core_ids (frozenset[str]): Existing Whole tree identities that must not be overwritten.

    Returns:
        dict[str, PersonContext]: Reviewed peripheral people and their directly recorded links.

    Raises:
        QuestionError: A peripheral entry duplicates a known person or lacks deceased-source evidence.
    """
    path = archive / "research/extended-tree.json"
    if not path.is_file():
        return {}
    inputs = Codec(PeripheralInputs).read(path)
    contexts: dict[str, PersonContext] = {}
    for row in sorted(inputs.people, key=lambda item: item.id):
        if row.id in core_ids or row.id in contexts or not 1 <= row.deceased_by_year <= 9999 or not row.locator.strip():
            raise QuestionError("Invalid or duplicate reviewed peripheral identity")
        evidence_digest(archive, row.source)
        person = Person(row.id, row.name, row.branch, "", "documented")
        profile = Profile(person_id=row.id, summary=row.locator, sources=(row.source,))
        payload: dict[str, object] = {
            "person": CONVERTER.unstructure(person),
            "profile": CONVERTER.unstructure(profile),
            "lifespan": {"birth_year": row.birth_year, "death_year": row.death_year, "deceased_by_year": row.deceased_by_year},
            "relationships": CONVERTER.unstructure(tuple(link for link in inputs.links if row.id in (link.a, link.b))),
        }
        contexts[row.id] = PersonContext(person, profile, payload, digest(payload))
    return contexts


def evidence_digest(root: Path, reference: str) -> str:
    """
    Fingerprint a registered source row or a local file/JSON Pointer binding.

    Args:
        root (Path): Resolved archive owner.
        reference (str): Source ID or relative path with optional RFC 6901 JSON Pointer.

    Returns:
        str: SHA-256 of retained bytes, or canonical selected JSON content.

    Raises:
        QuestionError: A reference escapes ownership, is circular, missing or has an invalid selector.
    """
    if re.fullmatch(r"S\d+", reference):
        rows = (root / "sources/README.md").read_text().splitlines()
        row = next((line for line in rows if line.startswith(f"| {reference} |")), None)
        if row is None:
            raise QuestionError(f"Unknown registered source: {reference}")
        return hashlib.sha256(row.encode()).hexdigest()

    filename, separator, pointer = reference.partition("#")
    relative = PurePosixPath(filename)
    if (
        not filename
        or relative.is_absolute()
        or ".." in relative.parts
        or ":" in filename
        or "\\" in filename
        or relative.parts[:2] == ("research", "questions")
        or any(part.startswith(".") for part in relative.parts)
    ):
        raise QuestionError("Evidence must name archive-owned records outside questionnaire state")
    path = (root / filename).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise QuestionError("Evidence file is absent or escapes its archive")
    payload = path.read_bytes()
    if not separator:
        return hashlib.sha256(payload).hexdigest()
    if pointer and not pointer.startswith("/"):
        raise QuestionError("Evidence selectors must be JSON Pointers beginning with /")
    try:
        selected: object = json.loads(payload)
        for raw in pointer.split("/")[1:]:
            if re.search(r"~(?![01])", raw):
                raise QuestionError("Invalid JSON Pointer escape")
            token = raw.replace("~1", "/").replace("~0", "~")
            if isinstance(selected, list) and re.fullmatch(r"0|[1-9][0-9]*", token):
                selected = selected[int(token)]
            elif isinstance(selected, dict):
                selected = selected[token]
            else:
                raise QuestionError("Invalid selector")
        return digest(selected)
    except (KeyError, IndexError, ValueError, UnicodeDecodeError) as error:
        raise QuestionError("Evidence JSON Pointer does not resolve") from error
