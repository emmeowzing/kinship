"""
Validate response evidence, research scope and current input fingerprints.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from kinship.storage.serialization import CONVERTER

from kinship_questions.domain.models import RESOLVED, Question, Response
from kinship_questions.exceptions import QuestionError
from kinship_questions.workflow.birth import BIRTH_QUESTION, validate_birth_coverage
from kinship_questions.workflow.context import Context, digest, evidence_digest
from kinship_questions.workflow.pdfs import PDF_QUESTION, validate_pdf_coverage
from kinship_questions.workflow.privacy import standard_research

if TYPE_CHECKING:
    pass

__all__ = ["validate_response"]


def validate_response(response: Response, context: Context, question: Question, *, current: bool = True) -> None:
    """
    Enforce outcome criteria and optional freshness without claiming evidence is true.

    Args:
        response (Response): Typed finding being checked.
        context (Context): Current owning graph and research scope.
        question (Question): The declared common obligation.
        current (bool): Whether to reject mismatched context, question and source digests.

    Returns:
        None: Completes only for structurally adequate evidence and scope.

    Raises:
        QuestionError: References, freshness, scope or required evidence fields are invalid.
    """
    person = context.people.get(response.person_id)
    if person is None or response.question_id != question.id:
        raise QuestionError("Response person or question is not in the active matrix")
    if not response.findings.strip():
        raise QuestionError("Every response requires question-specific findings")
    if current and (response.context_digest != person.digest or response.question_digest != digest(CONVERTER.unstructure(question))):
        raise QuestionError("Stale response: read the current question and person context again")

    # Privacy restrictions are input policy, never overridden by a completion goal.
    restricted = not person.profile.search_allowed and question.scope == "historical"
    if restricted and response.status not in {"pending", "blocked", "scope-limited"}:
        raise QuestionError("Historical research is outside this person's recorded scope")
    if current and not standard_research(person) and response.status not in {"pending", "blocked", "scope-limited"}:
        raise QuestionError("Private adult research cannot be stored in the tracked questionnaire journal")
    if response.status == "scope-limited":
        if not restricted or response.rationale != person.profile.reason:
            raise QuestionError("Scope-limited requires the exact existing restriction reason")
    if response.status in RESOLVED and (not response.evidence or not response.coverage.strip()):
        raise QuestionError("Resolved responses require reviewed evidence and actual coverage")
    if response.status in {"dead-end", "not-applicable", "scope-limited"} and not response.rationale.strip():
        raise QuestionError("This disposition requires an explicit rationale")
    if response.status in {"pending", "partial", "blocked", "dead-end"} and not response.next_step.strip():
        raise QuestionError("Unfinished work and documented dead ends require a concrete next step")
    if question.id == BIRTH_QUESTION and response.status in RESOLVED and response.status != "scope-limited":
        validate_birth_coverage(response.coverage)
    if question.id == PDF_QUESTION and response.status in RESOLVED and response.status != "scope-limited":
        validate_pdf_coverage(response.coverage, response.status)
    references = [item.reference for item in response.evidence]
    if len(references) != len(set(references)):
        raise QuestionError("Duplicate evidence references in one response")
    for evidence in response.evidence:
        if not evidence.detail.strip():
            raise QuestionError("Evidence needs specific support or an observed limitation")
        if current and evidence.sha256 != evidence_digest(context.root, evidence.reference):
            raise QuestionError("Cited evidence changed; review the current source before recording")
