"""
Report the durable marriage-record docket without changing research evidence.
"""

from __future__ import annotations

from kinship_questions.cli.options import Options, emit, root_for


def marriage_command(options: Options) -> int:
    """
    Report the couple-level docket and fail an explicitly requested completeness check.

    Args:
        options (Options): Archive root and completeness-check flag.

    Returns:
        int: One when a check finds unfinished research, otherwise zero.
    """
    from kinship_questions.workflow.marriage import marriage_docket

    docket = marriage_docket(root_for(options))
    emit(docket)
    return int(options.check and not docket["complete"])
