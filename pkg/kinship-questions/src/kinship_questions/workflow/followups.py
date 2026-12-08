"""Turn reviewed person-profile next steps into individual research obligations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from kinship_questions.domain.models import Question
from kinship_questions.workflow.context import digest

if TYPE_CHECKING:
    from kinship_questions.workflow.context import Context


FOLLOWUP_PREFIX = "profile-followup."
FOLLOWUP_TOPIC = "Still to discover"
FOLLOWUP_CRITERIA = (
    "Work this exact profile lead for the named person. Identify each source and its locator, compare identity evidence, "
    "record conflicts and search coverage, and give the next action if unresolved. Apply the existing privacy and "
    "completion policy; the profile instruction itself is not evidence of the event."
)


def profile_followup(person_id: str, step: str) -> Question:
    """
    Build a repeatable question ID for one person and one normalized instruction.

    Args:
        person_id (str): Owning person's independent profile ID.
        step (str): Reviewed next-step instruction copied from the profile.

    Returns:
        Question: A distinct historical obligation with a deterministic ID.
    """
    prompt = " ".join(step.split())
    return Question(FOLLOWUP_PREFIX + digest([person_id, prompt]), FOLLOWUP_TOPIC, prompt, FOLLOWUP_CRITERIA)


def profile_followups(context: Context) -> dict[str, tuple[str, Question]]:
    """
    Project one gate per distinct nonblank step in the current graph.

    Args:
        context (Context): Complete reviewed profile and graph context.

    Returns:
        dict[str, tuple[str, Question]]: Generated definitions and their sole owners.
    """
    projected: dict[str, tuple[str, Question]] = {}
    for person_id, person in context.people.items():
        for step in person.profile.next_steps:
            if step.strip():
                question = profile_followup(person_id, step)
                projected[question.id] = (person_id, question)
    return projected
