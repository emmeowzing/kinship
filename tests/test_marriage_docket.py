"""
Exercise the couple docket against retained canonical evidence.
"""

import json
from pathlib import Path
from typing import cast

import pytest
from kinship.storage.paths import data_root
from kinship_questions.workflow.marriage import LEDGER, Search, _compile, marriage_docket

ROOT = Path(__file__).resolve().parents[1]
PAIR = ("mary-ann-beach", "oliver-graves-allis")


def test_marriage_docket_has_unique_pairs_and_keeps_secondary_evidence_open() -> None:
    """
    Deduplicate spouses and distinguish a cited genealogy from the original.

    Returns:
        None: Complete after checking the canonical docket.
    """
    docket = marriage_docket(ROOT)
    couples = cast("list[dict[str, object]]", docket["couples"])
    ids = [cast("tuple[str, str]", row["people"]) for row in couples]
    assert len(ids) == len(set(ids))
    assert PAIR in ids
    row = couples[ids.index(PAIR)]
    assert row["status"] == "needs-public-search"
    assert row["original_verified"] is False
    searches = cast("list[dict[str, object]]", row["searches"])
    assert searches[0]["disposition"] == "other-evidence"
    assert PAIR not in cast("list[tuple[str, str]]", docket["household_leads"])
    indexed = next(item for item in couples if item["people"] == ("frances-e-doyle", "john-m-doyle"))
    assert indexed["status"] == "index-match"
    assert indexed["original_verified"] is False
    indexed_searches = cast("list[dict[str, object]]", indexed["searches"])
    assert sum(search["disposition"] == "index-match" for search in indexed_searches) == 2
    assert docket["complete"] is False
    assert isinstance(json.loads((data_root(ROOT) / LEDGER).read_text()), list)


@pytest.mark.parametrize(
    ("disposition", "original"),
    [("index-match", False), ("searched-no-match", False), ("coverage-or-access-gap", False), ("original-inspected", True)],
)
def test_public_review_status_is_not_a_certificate(
    disposition: str,
    original: bool,
) -> None:
    """
    Separate public-search coverage from an independently inspected original.

    Args:
        disposition (str): Synthetic reviewed outcome.
        original (bool): Whether the outcome qualifies as original evidence.

    Returns:
        None: Complete after checking the exact pair's disposition.
    """
    from kinship_questions.workflow.marriage import Disposition

    search = Search(
        PAIR,
        "2026-12-07",
        cast("Disposition", disposition),
        "https://archive.example/catalog",
        "register, page 1",
        "Complete example register, 1820–1824; both name spellings searched.",
        "Synthetic inspection.",
    )
    docket = _compile(ROOT, [search])
    rows = cast("list[dict[str, object]]", docket["couples"])
    evidence = next(row for row in rows if row["people"] == PAIR)
    assert evidence["status"] == disposition
    assert evidence["original_verified"] is original
    with pytest.raises(ValueError, match="duplicate"):
        _compile(ROOT, [search, search])
