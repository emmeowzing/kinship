"""
Inspect and revise common questions or export their model-derived schemas.
"""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass

from kinship_questions.cli.options import Options, emit, root_for

LOGGER = logging.getLogger("kinship_questions")

__all__ = ["catalog_command", "catalog_put_command", "catalog_history_command", "schema_command"]


def catalog_command(options: Options) -> int:
    """
    Read shared definitions or one person's additional questions.

    Args:
        options (Options): Existing archive and optional person selector.

    Returns:
        int: Zero after emitting the selected definitions without modifying sources.

    Raises:
        ValueError: The selected person is absent from the archive.
    """
    from kinship.storage.serialization import CONVERTER

    from kinship_questions.storage.catalog import read_catalog, read_personal
    from kinship_questions.workflow.context import load_context
    from kinship_questions.workflow.privacy import standard_research

    root = root_for(options)
    if options.person is None:
        questions = read_catalog(root)
    else:
        subject = load_context(root).people.get(options.person)
        if subject is None or not standard_research(subject):
            raise ValueError("Person-specific questions require an eligible independent person")
        questions = tuple(question for group in read_personal(root) if group.person_id == options.person for question in group.questions)
    emit(CONVERTER.unstructure(questions))
    return 0


def catalog_put_command(options: Options) -> int:
    """
    Add or revise shared or person-specific questions and discover their obligations.

    Args:
        options (Options): Explicit archive, JSON definitions and optional sole subject.

    Returns:
        int: Zero after persisting valid catalog changes and pending obligations.
    """
    from kinship.storage.schema import Codec

    from kinship_questions.domain.models import Question
    from kinship_questions.workflow.mutations import put_personal_questions, put_questions

    root = root_for(options, write=True)
    questions = Codec(tuple[Question, ...]).read(options.input)
    changed = put_questions(root, questions) if options.person is None else put_personal_questions(root, options.person, questions)
    emit({"changed": changed})
    return 0


def catalog_history_command(options: Options) -> int:
    """
    Show retained question definitions, including criteria superseded by revisions.

    Args:
        options (Options): Archive, optional question filter and bounded pagination.

    Returns:
        int: Zero after emitting retained definitions with their digests.

    Raises:
        ValueError: Pagination is outside the supported range.
    """
    from kinship.storage.schema import Codec
    from kinship.storage.serialization import CONVERTER

    from kinship_questions.domain.models import Question

    if not 1 <= options.limit <= 1000 or options.offset < 0:
        raise ValueError("limit must be 1-1000 and offset nonnegative")
    rows = []
    for path in sorted((root_for(options) / "research/questions/definitions").glob("*.json")):
        definition = Codec(Question).read(path)
        if options.question is None or definition.id == options.question:
            rows.append({"digest": path.stem, "question": CONVERTER.unstructure(definition)})
    emit({"matches": len(rows), "items": rows[options.offset : options.offset + options.limit]})
    return 0


def schema_command(options: Options) -> int:
    """
    Generate, save or check schemas compiled from the authoritative attrs models.

    Args:
        options (Options): Schema kind, optional file destination and check mode.

    Returns:
        int: One for stale committed schema output, otherwise zero.

    Raises:
        ValueError: Check mode is requested without an explicit file.
    """
    from kinship.storage.schema import schema_for

    from kinship_questions.domain.jurisdictions import JurisdictionRegistry
    from kinship_questions.domain.models import PersonalQuestions, Question, Record, Response
    from kinship_questions.storage.journal import atomic_write

    targets = {
        "catalog": tuple[Question, ...],
        "personal": tuple[PersonalQuestions, ...],
        "responses": tuple[Response, ...],
        "record": Record,
        "jurisdictions": JurisdictionRegistry,
    }
    schema = schema_for(targets[options.kind])
    payload = json.dumps(schema, indent=2, sort_keys=True) + "\n"
    if options.output is None:
        if options.check:
            raise ValueError("schema --check requires --output")
        emit(schema)
    elif options.check:
        return int(not options.output.exists() or options.output.read_text() != payload)
    else:
        atomic_write(options.output, payload)
        LOGGER.info("Wrote %s schema", options.kind)
    return 0

def jurisdiction_plan_command(options: Options) -> int:
    """Print the centralized checklist for an explicit place without any network activity."""
    from kinship.storage.serialization import CONVERTER

    from kinship_questions.domain.jurisdictions import compile_registry, load_registry

    index = compile_registry(load_registry(root_for(options)))
    rows = index.plan(options.reference, options.year)
    emit({
        "checks": CONVERTER.unstructure(rows),
        "scripts": {
            key: CONVERTER.unstructure(index.scripts[key])
            for key in sorted({key for row in rows for key in row.adapters})
        },
    })
    return 0
