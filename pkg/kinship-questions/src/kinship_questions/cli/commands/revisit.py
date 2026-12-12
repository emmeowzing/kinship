"""
Report stale-response causes and export reviewed administrative proposals explicitly.
"""

from __future__ import annotations

from kinship_questions.cli.options import Options, emit, root_for

__all__ = ["revisit_command"]


def revisit_command(options: Options) -> int:
    """
    Preview stale work and optionally create a new response batch without recording it.

    Args:
        options (Options): Root, selectors, pagination and optional new output file.

    Returns:
        int: Zero after inspection or explicit export; the archive journal is unchanged.

    Raises:
        ValueError: Pagination is invalid or export lacks an explicit root.

    Output creation errors propagate without replacing an existing file.
    """
    import json
    import logging

    from kinship.storage.serialization import CONVERTER

    from kinship_questions.workflow.revisit import plan_revisit

    if not 1 <= options.limit <= 1000 or options.offset < 0:
        raise ValueError("limit must be 1-1000 and offset nonnegative")
    plan = plan_revisit(root_for(options, write=options.output is not None), options.person, options.question, research_only=True)
    if options.output is not None:
        # Never let a proposal export replace maintained source or an earlier review.
        with options.output.open("x", encoding="utf-8") as stream:
            json.dump(CONVERTER.unstructure(plan.responses), stream, indent=2)
            stream.write("\n")
        logging.getLogger(__name__).info("Exported %d administrative proposals; no responses recorded", len(plan.responses))
    emit(
        {
            "stale": len(plan.items),
            "eligible": len(plan.responses),
            "by_reason": plan.by_reason,
            "by_previous_status": plan.by_previous_status,
            "items": CONVERTER.unstructure(plan.items[options.offset : options.offset + options.limit]),
            "output": str(options.output) if options.output is not None else None,
        }
    )
    return 0
