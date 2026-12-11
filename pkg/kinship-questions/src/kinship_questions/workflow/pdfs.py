"""
Require evidence-backed, bounded coverage for historical PDF research.
"""

from kinship_questions.exceptions import QuestionError

PDF_QUESTION = "research.historical-pdfs"
PDF_COVERAGE_TEMPLATE = "Catalog:\nPages:\nIdentity:"
SECTIONS = ("Catalog", "Pages", "Identity")
IDENTITY_DISPOSITIONS = {
    "answered": frozenset({"matched"}),
    "dead-end": frozenset({"no match"}),
    "not-applicable": frozenset({"not applicable"}),
}


def validate_pdf_coverage(coverage: str, status: str) -> None:
    """
    Require catalog, page and identity outcomes consistent with the disposition.

    Args:
        coverage (str): One line per required coverage section.
        status (str): A resolved historical disposition other than scope-limited.

    Returns:
        None: Coverage is complete and consistent with the disposition.

    Raises:
        QuestionError: The evidence scope is incomplete, malformed or inconsistent.
    """
    allowed = {
        "Catalog": frozenset({"searched"}),
        "Pages": frozenset({"inspected"}) if status == "answered" else frozenset({"inspected", "no eligible PDF"}),
        "Identity": IDENTITY_DISPOSITIONS.get(status, frozenset()),
    }
    seen: set[str] = set()
    for line in coverage.splitlines():
        name, _, result = line.partition(":")
        name = name.strip()
        if name not in allowed:
            continue
        disposition, separator, detail = result.partition(" - ")
        if name in seen or not separator or disposition.strip() not in allowed[name] or not detail.strip():
            raise QuestionError(f"PDF archive coverage for {name} requires a supported disposition and specific evidence")
        seen.add(name)
    if missing := [name for name in SECTIONS if name not in seen]:
        raise QuestionError(f"PDF archive coverage is missing: {', '.join(missing)}")
