"""
Inspect, validate, export and maintain the archive's generated record contracts.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Literal

from attrs import frozen

from kinship.analysis.geography import Geography, HistoricalRecord, load_geography
from kinship.analysis.work import WorkRecord
from kinship.domain.events import LifeEvent, Lifespan
from kinship.domain.layout import Family, NetworkOverrides, ResearchCluster
from kinship.domain.people import Person, Profile
from kinship.domain.relationships import Relationship
from kinship.exceptions import ContractError
from kinship.graph.topology import Household, LineageLink, RelationshipClaim, Topology, load_topology
from kinship.research.repositories import RepositoryCatalog
from kinship.storage.paths import CODE_DIRECTORY, data_root, repository_root
from kinship.storage.schema import Codec, schema_for
from kinship.storage.serialization import CONVERTER

__all__ = ["ArchiveContract", "PersonRecord", "SCHEMA_TYPES", "load_contract", "register_parser", "schema_documents"]

LOGGER = logging.getLogger("kinship.validation.contracts")


@frozen
class PersonRecord:
    """
    Join one independent identity to its existing research contract.

    Attributes:
        person (Person): Stable identity and organizational metadata.
        research (Profile): Aliases, approved scope, citations, obituary and research status.
        events (tuple[LifeEvent, ...]): Original ordered life-event claims, without inferred dates.
        lifespan (Lifespan | None): Existing lifespan summary, or None when no register was supplied.
    """

    person: Person
    research: Profile
    events: tuple[LifeEvent, ...] = ()
    lifespan: Lifespan | None = None


@frozen
class ArchiveContract:
    """
    Export complete person and relationship coverage without flattening claims.

    Attributes:
        people (tuple[PersonRecord, ...]): One composite record per independent identity.
        households (tuple[Household, ...]): Layout memberships, kept separate from person relations.
        lineage (tuple[LineageLink, ...]): Explicit ancestry-layout source statements.
        relationships (tuple[RelationshipClaim, ...]): Directional person claims with source bindings.
        schema_version (Literal[1]): Version of this normalized export format.
    """

    people: tuple[PersonRecord, ...]
    households: tuple[Household, ...]
    lineage: tuple[LineageLink, ...]
    relationships: tuple[RelationshipClaim, ...]
    schema_version: Literal[1] = 1


SCHEMA_TYPES: dict[str, object] = {
    "person": Person,
    "person-record": PersonRecord,
    "research-profiles": tuple[Profile, ...],
    "relationship": Relationship,
    "timeline-events": dict[str, tuple[LifeEvent, ...]],
    "lifespans": dict[str, Lifespan],
    "family": Family,
    "network-overrides": NetworkOverrides,
    "research-cluster": ResearchCluster,
    "topology": Topology,
    "archive": ArchiveContract,
    "locations": Geography,
    "historical-records": tuple[HistoricalRecord, ...],
    "repositories": RepositoryCatalog,
    "work-records": tuple[WorkRecord, ...],
}


def schema_documents() -> dict[str, str]:
    """
    Generate deterministic schema files from the current attrs declarations.

    Returns:
        dict[str, str]: Filenames and complete UTF-8 JSON text, sorted by schema name.
    """
    return {
        f"{name}.schema.json": json.dumps(schema_for(target), indent=2, sort_keys=True) + "\n"
        for name, target in sorted(SCHEMA_TYPES.items())
    }


def load_contract(root: Path) -> ArchiveContract:
    """
    Load every identity and research profile with complete cross-record coverage.

    Source and contract diagnostics propagate unchanged from their owning loaders.

    Args:
        root (Path): Existing repository or flat archive directory.

    Returns:
        ArchiveContract: Newly owned, validated normalized export.

    Raises:
        ContractError: Event or lifespan subjects, citations or evidence status are inconsistent.

    """
    from kinship.research.inventory import profiles, source_urls

    archive = data_root(root)
    topology = load_topology(root)
    research = profiles(root)
    known = {person.id for person in topology.people}
    citations = set(source_urls(root))
    events = Codec(dict[str, tuple[LifeEvent, ...]]).read(archive / "timelines.json")
    lifespan_path = archive / "studies/lifetimes/lifespans.json"
    lifespans = Codec(dict[str, Lifespan]).read(lifespan_path) if lifespan_path.exists() else {}
    if not events.keys() <= known or (lifespan_path.exists() and set(lifespans) != known):
        raise ContractError("Event subjects must be known and an existing lifespan register must cover every person")
    for series in events.values():
        for event in series:
            if event.context_for and sum(not other.context_for and other.date == event.context_for for other in series) != 1:
                raise ContractError("A source-only note must name one unique life-event date on the same person")
            if not set(event.related) <= known or not set(event.sources) <= citations:
                raise ContractError("Unknown related person or source in a timeline event")
            if event.status not in {"recorded", "approximate", "inferred", "family-reported", "disputed"}:
                raise ContractError("Unsupported source timeline evidence status")
    for lifespan in lifespans.values():
        lifespan.bounds(citations)
    result = ArchiveContract(
        tuple(PersonRecord(person, research[person.id], events.get(person.id, ()), lifespans.get(person.id)) for person in topology.people),
        topology.households,
        topology.lineage,
        topology.relationships,
    )
    return Codec(ArchiveContract).decode(CONVERTER.unstructure(result))


def command_check(args: argparse.Namespace) -> int:
    """
    Validate the complete archive and shipped schema freshness without writes.

    Args:
        args (argparse.Namespace): Root inherited from the research entrypoint.

    Returns:
        int: Zero after all source, cross-reference and schema checks pass.

    Raises:
        ContractError: A committed schema is missing or stale.
    """
    result = load_contract(args.root)
    archive = data_root(args.root)
    if (archive / "research/geography/locations.json").exists():
        load_geography(args.root)
    records_path = archive / "research/historical-records.json"
    if records_path.exists():
        from kinship.research.inventory import source_urls

        records = Codec(tuple[HistoricalRecord, ...]).read(records_path)
        known_people = {record.person.id for record in result.people}
        source_ids = set(source_urls(args.root))
        if len({record.id for record in records}) != len(records):
            raise ContractError("Duplicate historical-record identifier")
        for record in records:
            if not set(record.people) <= known_people or not record.sources or not set(record.sources) <= source_ids:
                raise ContractError("Historical records require known subjects and registered citations")
    if (archive / "research/repositories.json").exists():
        from kinship.research.repositories import load_catalog

        load_catalog(archive)
    if (archive / "research/work.json").exists():
        from kinship.analysis.work import load_work

        load_work(archive)
    directory = Path(__file__).with_name("schemas")
    expected = schema_documents()
    if {path.name for path in directory.glob("*.schema.json")} != set(expected):
        raise ContractError("Generated schema inventory is stale; run contracts schema --write from the checkout")
    for name, contents in expected.items():
        if (directory / name).read_text() != contents:
            raise ContractError(f"Generated schema is stale: {name}")
    receipt = {
        "schema_version": result.schema_version,
        "people": len(result.people),
        "households": len(result.households),
        "lineage_links": len(result.lineage),
        "relationship_claims": len(result.relationships),
        "claims_without_source_ids": sum(not claim.relationship.sources for claim in result.relationships),
        "schemas": len(expected),
    }
    print(json.dumps(receipt, indent=2, sort_keys=True))
    LOGGER.info("Validated %d people, %d relationship claims and %d schemas", len(result.people), len(result.relationships), len(expected))
    return 0


def command_schema(args: argparse.Namespace) -> int:
    """
    Print one schema or explicitly regenerate the checkout's complete schema set.

    Invalid workspace selections propagate ValueError from repository_root.

    Args:
        args (argparse.Namespace): Schema selection, write flag and explicit workspace root.

    Returns:
        int: Zero after printing or writing the generated schema output.

    """
    if args.write:
        root = repository_root(args.cache_root)
        destination = root / CODE_DIRECTORY / "validation/schemas"
        destination.mkdir(parents=True, exist_ok=True)
        for name, contents in schema_documents().items():
            (destination / name).write_text(contents, encoding="utf-8")
        LOGGER.info("Wrote %d schemas from attrs declarations", len(SCHEMA_TYPES))
    else:
        print(json.dumps(schema_for(SCHEMA_TYPES[args.name]), indent=2, sort_keys=True))
    return 0


def command_export(args: argparse.Namespace) -> int:
    """
    Export the complete validated archive without changing its owning sources.

    Args:
        args (argparse.Namespace): Root inherited from the research entrypoint.

    Returns:
        int: Zero after emitting JSON to stdout and an audit outcome to stderr.
    """
    result = load_contract(args.root)
    print(json.dumps(CONVERTER.unstructure(result), indent=2, sort_keys=True))
    LOGGER.info("Exported %d independent people and %d claims", len(result.people), len(result.relationships))
    return 0


def command_migrate(args: argparse.Namespace) -> int:
    """
    Preview or apply the reviewed relationship-format migration with validation first.

    Args:
        args (argparse.Namespace): Existing editable archive and explicit apply flag.

    Returns:
        int: Zero after a valid preview or an idempotent source update.

    Raises:
        ContractError: A source changed concurrently after candidate validation.
    """
    from kinship.graph.topology import build_topology
    from kinship.storage.json import object_map, write_json
    from kinship.storage.schema import Codec
    from kinship.validation.migration import migrate_relationships

    root = data_root(args.root)
    network = root / "studies/network-overrides.json"
    cluster = root / "studies/fackler-leads/relationships.json"
    before = {path: path.read_bytes() for path in (network, cluster)}
    proposed = {
        network: migrate_relationships(object_map(json.loads(before[network])), "extra_edges"),
        cluster: migrate_relationships(object_map(json.loads(before[cluster])), "edges"),
    }
    build_topology(
        Codec(Family).read(root / "family.json"),
        Codec(NetworkOverrides).decode(proposed[network]),
        Codec(ResearchCluster).decode(proposed[cluster]),
    )
    changed = [path for path in proposed if json.loads(before[path]) != proposed[path]]
    if args.apply:
        if any(path.read_bytes() != original for path, original in before.items()):
            raise ContractError("Relationship sources changed concurrently; review and retry")
        for path in changed:
            write_json(path, proposed[path])
        LOGGER.info("Migrated %d relationship input files", len(changed))
    else:
        LOGGER.info("Validated migration preview for %d changed inputs", len(changed))
    print(json.dumps({"apply": args.apply, "changed": [path.relative_to(root).as_posix() for path in changed]}, indent=2))
    return 0


def register_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """
    Mount the contract command group beneath the existing research entrypoint.

    Args:
        commands (argparse._SubParsersAction[argparse.ArgumentParser]): Parent command registry.

    Returns:
        None: Registers required child commands with explicit handlers and local options.
    """
    parser = commands.add_parser("contracts", help="Validate and export typed people and relationship contracts")
    children = parser.add_subparsers(dest="contract_command", required=True)
    check = children.add_parser("check", help="Check all records, references and generated schemas")
    check.set_defaults(handler=command_check)
    export = children.add_parser("export", help="Print the complete validated person/relationship JSON contract")
    export.set_defaults(handler=command_export)
    schema = children.add_parser("schema", help="Print one schema or regenerate the source-owned schema set")
    schema.add_argument("--name", choices=sorted(SCHEMA_TYPES), default="archive")
    schema.add_argument("--write", action="store_true", help="Write all schemas in the explicitly selected checkout")
    schema.set_defaults(handler=command_schema)
    migrate = children.add_parser("migrate", help="Preview the reviewed relationship format migration")
    migrate.add_argument("--apply", action="store_true", help="Update the selected archive after all candidates validate")
    migrate.set_defaults(handler=command_migrate)
