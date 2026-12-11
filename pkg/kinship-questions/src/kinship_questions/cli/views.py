"""
Present a question with retained context and a fingerprinted response template.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from kinship_questions.domain.models import Progress
    from kinship_questions.workflow.state import Key, State

__all__ = ["question_view"]


def question_view(state: State, key: Key, *, progress: Progress | None = None) -> dict[str, object]:
    """
    Present one obligation, its retained context and a fingerprinted response template.

    Args:
        state (State): Complete current state.
        key (Key): Existing person and question pair.
        progress (Progress | None): Previously computed full progress for the same state, or None to compute it.

    Returns:
        dict[str, object]: Question packet including full-graph progress and previous result.
    """
    from kinship.storage.serialization import CONVERTER

    from kinship_questions.domain.models import Response
    from kinship_questions.workflow.birth import BIRTH_COVERAGE_TEMPLATE, BIRTH_QUESTION
    from kinship_questions.workflow.context import digest
    from kinship_questions.workflow.pdfs import PDF_COVERAGE_TEMPLATE, PDF_QUESTION

    person_id, question_id = key
    person = state.context.people[person_id]
    question = next(question for question in state.questions if question.id == question_id)
    coverage_templates = {BIRTH_QUESTION: BIRTH_COVERAGE_TEMPLATE, PDF_QUESTION: PDF_COVERAGE_TEMPLATE}
    template = Response(
        person_id,
        question_id,
        person.digest,
        digest(CONVERTER.unstructure(question)),
        "partial",
        "",
        coverage=coverage_templates.get(question_id, "") if person.profile.search_allowed else "",
        next_step="",
        expected_revision=state.latest[key].sequence if key in state.latest else 0,
    )
    return {
        "type": "question",
        "question": CONVERTER.unstructure(question),
        "context": person.payload,
        "previous": CONVERTER.unstructure(state.latest[key]) if key in state.latest else None,
        "stale": key in state.latest and key not in state.current,
        "response_template": CONVERTER.unstructure(template),
        "progress": CONVERTER.unstructure(state.progress() if progress is None else progress),
    }
