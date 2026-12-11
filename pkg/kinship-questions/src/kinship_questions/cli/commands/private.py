"""Plan explicitly allowed adult research without changing tracked files."""

from __future__ import annotations

from datetime import date

from kinship_questions.cli.options import Options, emit, root_for


def private_plan_command(options: Options) -> int:
    """Show eligible question IDs only, with no queries, personal facts or writes."""
    from kinship_questions.workflow.context import load_context
    from kinship_questions.workflow.privacy import adult_review, possibly_underage, private_questions, years_before

    if options.root is None:
        raise ValueError("Private planning requires an explicit --root")
    if (options.event_from or options.event_through) and not options.question:
        raise ValueError("Event bounds require the specific --question they bound")
    if options.related_adult_review and not options.related_person:
        raise ValueError("A related adult review requires --related-person")
    today = date.today()
    context = load_context(root_for(options))
    person = context.people.get(options.person) if options.person else None
    allowed: frozenset[str] = frozenset()
    if person is not None:
        related = context.people.get(options.related_person) if options.related_person else None
        related_ok = not options.related_person or (
            related is not None
            and options.related_adult_review is not None
            and not possibly_underage(related, today)
            and adult_review(options.related_adult_review, options.root, related.person.id, today)
        )
        event_from = date.fromisoformat(options.event_from) if options.event_from else None
        event_through = date.fromisoformat(options.event_through) if options.event_through else None
        allowed = private_questions(
            person,
            today,
            reviewed_adult=adult_review(options.adult_review, options.root, person.person.id, today),
            event_from=event_from,
            event_through=event_through,
            related_adults_confirmed=related_ok,
        )
    selected = sorted(question for question in allowed if options.question is None or options.question == question)
    emit(
        {
            "questions": selected,
            "historical_events_before": years_before(today, 10).isoformat(),
            "policy": "Private planning only. Use openly accessible sources; do not collect any minor's details or current activities, "
            "addresses or contacts. Verify adult eligibility for every living participant. "
            "A marriage record supports an event, not current marital status. "
            "For other historical questions the entire event interval must be before the cutoff; exclude unknown dates and sensitive subjects. "
            "Do not enter any results in the tracked journal or the public explorer.",
        }
    )
    return 0
