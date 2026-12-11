"""
Inspect questionnaire progress and dispatch explicit synchronization or seeding.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass

from kinship_questions.cli.options import Options, emit, root_for
from kinship_questions.cli.views import question_view

__all__ = ["sync_command", "status_command", "seed_command", "list_command", "show_command", "history_command"]


def sync_command(options: Options) -> int:
    """
    Insert all missing obligations without claiming they were researched.

    Args:
        options (Options): Explicit root selection.

    Returns:
        int: Zero after durable synchronization, independent of research completeness.
    """
    from kinship.storage.serialization import CONVERTER

    from kinship_questions.workflow.mutations import synchronize

    emit(CONVERTER.unstructure(synchronize(root_for(options, write=True))))
    return 0


def status_command(options: Options) -> int:
    """
    Report full progress, optionally refusing completion while anything remains open.

    Args:
        options (Options): Root and completion-check mode.

    Returns:
        int: One for an incomplete check, otherwise zero after valid state inspection.
    """
    from kinship.storage.serialization import CONVERTER

    from kinship_questions.workflow.marriage import marriage_docket
    from kinship_questions.workflow.state import load_state

    root = root_for(options)
    state = load_state(root)
    progress = state.progress()
    docket = marriage_docket(root)
    emit(
        {
            **CONVERTER.unstructure(progress),
            "profile_follow_ups": CONVERTER.unstructure(state.progress(follow_ups_only=True)),
            "marriage_research": {key: value for key, value in docket.items() if key not in {"couples", "household_leads"}},
            "complete": progress.complete and docket["complete"],
        }
    )
    return int(options.check and not (progress.complete and docket["complete"]))


def seed_command(options: Options) -> int:
    """
    Import supported local names, privacy scope and next steps into untouched rows.

    Args:
        options (Options): Explicit editable archive.

    Returns:
        int: Zero after reporting the number of imported findings.
    """
    from kinship_questions.workflow.seed import seed_retained

    emit({"inserted": seed_retained(root_for(options, write=True))})
    return 0


def list_command(options: Options) -> int:
    """
    Page through obligations without allowing filters to narrow the completion gate.

    Args:
        options (Options): Person, question, status, pagination and detail selection.

    Returns:
        int: Zero after emitting the selected page and full progress.

    Raises:
        ValueError: A selector is unknown or pagination is out of bounds.
    """
    from kinship.storage.serialization import CONVERTER

    from kinship_questions.workflow.followups import FOLLOWUP_PREFIX
    from kinship_questions.workflow.state import load_state

    state = load_state(root_for(options))
    if options.person is not None and options.person not in state.context.people:
        raise ValueError("Unknown person selector")
    if options.question is not None and options.question not in {question.id for question in state.questions}:
        raise ValueError("Unknown question selector")
    if not 1 <= options.limit <= 1000 or options.offset < 0:
        raise ValueError("limit must be 1-1000 and offset nonnegative")
    rows = []
    for key in state.research_pairs():
        record = state.latest.get(key)
        status = "missing" if record is None else "stale" if key not in state.current else record.response.status
        if (
            (options.person is None or key[0] == options.person)
            and (options.question is None or key[1] == options.question)
            and (options.status is None or status == options.status)
            and (not options.follow_ups or key[1].startswith(FOLLOWUP_PREFIX))
        ):
            rows.append({"person_id": key[0], "question_id": key[1], "status": status})
    # Reuse one source snapshot and full-graph count for every selected review packet.
    progress = state.progress()
    page = rows[options.offset : options.offset + options.limit]
    items: list[dict[str, object]] = (
        [question_view(state, (row["person_id"], row["question_id"]), progress=progress) for row in page]
        if options.details
        else [dict(row) for row in page]
    )
    emit({"progress": CONVERTER.unstructure(progress), "matches": len(rows), "items": items})
    return 0


def show_command(options: Options) -> int:
    """
    Show one exact obligation or the oldest unresolved pair with its local context.

    Args:
        options (Options): Optional exact pair; absent selectors request next work.

    Returns:
        int: Zero after emitting a question packet or a complete progress report.

    Raises:
        ValueError: Only one selector is supplied or the requested pair is unknown.
    """
    from kinship.storage.serialization import CONVERTER

    from kinship_questions.workflow.state import load_state

    state = load_state(root_for(options))
    if options.person is not None or options.question is not None:
        key = (options.person, options.question)
        if options.person is None or options.question is None or key not in state.research_pairs():
            raise ValueError("show requires one known --person and --question pair")
        emit(question_view(state, (options.person, options.question)))
    elif state.unresolved(research_only=True):
        emit(question_view(state, state.unresolved(research_only=True)[0]))
    else:
        emit({"type": "complete", "progress": CONVERTER.unstructure(state.progress())})
    return 0


def history_command(options: Options) -> int:
    """
    Display bounded historical revisions without changing current answers.

    Args:
        options (Options): Optional person/question filters and pagination.

    Returns:
        int: Zero after emitting the selected revisions and match count.

    Raises:
        ValueError: Pagination is out of bounds.
    """
    from kinship.storage.serialization import CONVERTER

    from kinship_questions.workflow.privacy import standard_research
    from kinship_questions.workflow.state import load_state

    if not 1 <= options.limit <= 1000 or options.offset < 0:
        raise ValueError("limit must be 1-1000 and offset nonnegative")
    state = load_state(root_for(options))
    eligible = {person_id for person_id, person in state.context.people.items() if standard_research(person)}
    rows = [
        row
        for row in reversed(state.history)
        if row.response.person_id in eligible
        and (options.person is None or row.response.person_id == options.person)
        and (options.question is None or row.response.question_id == options.question)
    ]
    emit({"matches": len(rows), "items": CONVERTER.unstructure(rows[options.offset : options.offset + options.limit])})
    return 0
