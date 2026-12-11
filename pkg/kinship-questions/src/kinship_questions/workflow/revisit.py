"""
Classify stale responses and prepare narrowly justified administrative revisions.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from attrs import evolve, frozen
from kinship.domain.people import Profile
from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER

from kinship_questions.domain.models import Response
from kinship_questions.exceptions import QuestionError
from kinship_questions.workflow.context import digest, evidence_digest
from kinship_questions.workflow.state import load_state
from kinship_questions.workflow.validation import validate_response

__all__ = ["RevisitItem", "RevisitPlan", "plan_revisit"]


@frozen
class RevisitItem:
    """
    Explain why one stale response can be rebound or still needs research review.

    Attributes:
        person_id (str): Independent current identity.
        question_id (str): Current shared obligation.
        previous_status (str): Preserved disposition before freshness classification.
        reason (str): Specific eligibility or review reason.
        eligible (bool): Whether an unchanged restriction or untouched pending row can be rebound.
    """

    person_id: str
    question_id: str
    previous_status: str
    reason: str
    eligible: bool


@frozen
class RevisitPlan:
    """
    Retain a read-only assessment and explicit proposals for the ordinary writer.

    Attributes:
        items (tuple[RevisitItem, ...]): Every selected stale pair, including unrefreshable responses.
        responses (tuple[Response, ...]): Proposed revisions with unchanged findings and dispositions.
        by_reason (dict[str, int]): Full selected counts, independent of display pagination.
        by_previous_status (dict[str, int]): Original states hidden by the stale classification.
    """

    items: tuple[RevisitItem, ...]
    responses: tuple[Response, ...]
    by_reason: dict[str, int]
    by_previous_status: dict[str, int]


def plan_revisit(root: Path, person: str | None = None, question: str | None = None, *, research_only: bool = False) -> RevisitPlan:
    """
    Recheck input bindings without promoting unknown history or mutating the journal.

    Args:
        root (Path): Existing archive or repository.
        person (str | None): Optional exact identity selector.
        question (str | None): Optional exact obligation selector.
        research_only (bool): Omit restricted subjects from the ordinary CLI review.

    Returns:
        RevisitPlan: Stable proposals limited to untouched pending rows and unchanged research restrictions.

    Raises:
        QuestionError: A selector is unknown or current source contracts are invalid.
    """
    state = load_state(root)
    definitions = {item.id: item for item in state.questions}
    if person is not None and person not in state.context.people:
        raise QuestionError("Unknown person selector")
    if question is not None and question not in definitions:
        raise QuestionError("Unknown question selector")
    profiles = Codec(tuple[Profile, ...]).read(state.context.root / "research/people.json")
    profile_references = {profile.person_id: f"research/people.json#/{index}" for index, profile in enumerate(profiles)}
    evidence_cache: dict[str, str | None] = {}
    items: list[RevisitItem] = []
    responses: list[Response] = []

    # Rebinding a context does not review new historical evidence. Only explicit
    # input policy and never-reviewed initialization rows have narrow safe cases.
    pairs = state.research_pairs() if research_only else state.pairs()
    for key in pairs:
        if (
            key in state.current
            or key not in state.latest
            or (person is not None and key[0] != person)
            or (question is not None and key[1] != question)
        ):
            continue
        previous = state.latest[key]
        response = previous.response
        definition = definitions[key[1]]
        subject = state.context.people[key[0]]
        reason = "historical-or-identity-review"
        eligible = False

        # Question changes or missing/changed evidence always require a new review.
        for evidence in response.evidence:
            if evidence.reference not in evidence_cache:
                try:
                    evidence_cache[evidence.reference] = evidence_digest(state.context.root, evidence.reference)
                except (OSError, QuestionError):
                    evidence_cache[evidence.reference] = None
        if response.question_digest != digest(CONVERTER.unstructure(definition)):
            reason = "question-changed"
        elif any(evidence_cache[evidence.reference] != evidence.sha256 for evidence in response.evidence):
            reason = "evidence-changed-or-unavailable"
        elif (
            response.status == "pending"
            and previous.actor == "kinship-questions:sync"
            and not response.evidence
            and response.findings == "No question-specific review has been recorded. Retained local context is available with show."
            and response.next_step == definition.criteria
        ):
            reason = "untouched-pending"
            eligible = True
        elif response.status == "scope-limited":
            reason = "restriction-review"
            if (
                definition.scope == "historical"
                and not subject.profile.search_allowed
                and response.rationale == subject.profile.reason
                and any(evidence.reference == profile_references[key[0]] for evidence in response.evidence)
            ):
                reason = "unchanged-restriction"
                eligible = True

        if eligible:
            proposed = evolve(response, context_digest=subject.digest, expected_revision=previous.sequence)
            validate_response(proposed, state.context, definition)
            responses.append(proposed)
        items.append(RevisitItem(key[0], key[1], response.status, reason, eligible))
    return RevisitPlan(
        tuple(items),
        tuple(responses),
        dict(sorted(Counter(item.reason for item in items).items())),
        dict(sorted(Counter(item.previous_status for item in items).items())),
    )
