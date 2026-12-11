"""
Exercise the historical PDF coverage gate without hitting any external sources.
"""

import pytest
from kinship_questions.exceptions import QuestionError
from kinship_questions.workflow.pdfs import validate_pdf_coverage


def test_matched_pdf_requires_visual_review() -> None:
    """
    OCR alone cannot complete a positive claim.
    """
    catalog = "Catalog: searched - statewide archive, surname variants and 1911"
    identity = "Identity: matched - both names, the same date and the same certificate number"
    with pytest.raises(QuestionError, match="Pages"):
        validate_pdf_coverage(f"{catalog}\nPages: no eligible PDF - OCR only\n{identity}", "answered")
    validate_pdf_coverage(f"{catalog}\nPages: inspected - exact leaves 173 and 587\n{identity}", "answered")


def test_pdf_dead_end_requires_catalog_and_identity_outcome() -> None:
    """
    Keep a bounded negative separate from a positive claim or a partial search.
    """
    with pytest.raises(QuestionError, match="Catalog"):
        validate_pdf_coverage("Pages: inspected - leaf 23\nIdentity: no match - spouse differs", "dead-end")
    validate_pdf_coverage(
        "Catalog: searched - county marriage index, 1963 to 1964\n"
        "Pages: inspected - targeted Soundex pages for two variants\n"
        "Identity: no match - same-surname candidates had different spouses",
        "dead-end",
    )
