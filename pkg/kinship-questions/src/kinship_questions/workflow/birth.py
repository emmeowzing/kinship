"""
Define required source-class coverage for the historical birth-record gate.
"""

from kinship_questions.exceptions import QuestionError

BIRTH_QUESTION = "vital.baptism"
BIRTH_SOURCES = (
    "State or equivalent civil",
    "County or equivalent civil",
    "Town or parish civil",
    "Religious or equivalent register",
    "Contemporary newspapers",
)
BIRTH_COVERAGE_TEMPLATE = "\n".join(f"{source}:" for source in BIRTH_SOURCES)
BIRTH_CLOSED_DISPOSITIONS = frozenset({"searched", "not created", "not applicable"})


def validate_birth_coverage(coverage: str) -> None:
    """
    Reject completion unless each class has a bounded search or supported exclusion.

    Args:
        coverage (str): Source class, disposition and specific coverage one line at a time.

    Returns:
        None: Coverage contains one completed disposition for every required source class.

    Raises:
        QuestionError: A required class is missing, duplicated or still unaddressed.
    """
    addressed: set[str] = set()
    for line in coverage.splitlines():
        source, _, result = line.partition(":")
        source = source.strip()
        if source not in BIRTH_SOURCES:
            continue
        disposition, separator, detail = result.partition(" - ")
        if source in addressed or not separator or disposition.strip() not in BIRTH_CLOSED_DISPOSITIONS or not detail.strip():
            raise QuestionError(f"Birth-record coverage for {source} must state one completed disposition and specific detail")
        addressed.add(source)
    if missing := [source for source in BIRTH_SOURCES if source not in addressed]:
        raise QuestionError(f"Birth-record coverage is missing: {', '.join(missing)}")
