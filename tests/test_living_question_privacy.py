"""Exercise private adult planning and ordinary queue filters using synthetic subjects."""

from __future__ import annotations

import json
from datetime import date
from typing import TYPE_CHECKING

from kinship.storage.json import write_json
from kinship_questions.cli.main import main
from kinship_questions.workflow.context import load_context
from kinship_questions.workflow.privacy import OLDER_QUESTIONS, VITAL_QUESTIONS, adult_review, possibly_underage, private_questions

if TYPE_CHECKING:
    from pathlib import Path

    import pytest


def test_adult_plan_cutoff_and_minor(archive: Path) -> None:
    """Known minors and unreviewed ages never acquire search questions."""
    write_json(
        archive / "research/people.json",
        [
            {"person_id": "parent-a", "search_allowed": False, "reason": "Name only"},
            {"person_id": "parent-b"},
            {"person_id": "child", "search_allowed": False, "reason": "Name only"},
        ],
    )
    write_json(archive / "studies/lifetimes/lifespans.json", {"child": {"sources": ["S01"], "birth_year": 2008}})
    people = load_context(archive).people
    today = date(2026, 12, 11)
    assert private_questions(people["parent-a"], today, reviewed_adult=False) == frozenset()
    assert possibly_underage(people["child"], today)  # Only a year, so the birthday may be later in December.
    assert private_questions(people["child"], today, reviewed_adult=True) == frozenset()
    assert (
        private_questions(people["parent-a"], today, reviewed_adult=True, event_from=date(2016, 1, 1), event_through=date(2016, 12, 11))
        == VITAL_QUESTIONS
    )
    assert private_questions(
        people["parent-a"], today, reviewed_adult=True, event_from=date(2016, 1, 1), event_through=date(2016, 12, 10)
    ) == (VITAL_QUESTIONS | OLDER_QUESTIONS)


def test_private_plan_cli_is_separate_and_read_only(
    archive: Path, tmp_path_factory: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]
) -> None:
    """Packets, history and marriage lists cannot expose protected subjects."""
    write_json(
        archive / "research/people.json",
        [
            {"person_id": "parent-a", "search_allowed": False, "reason": "Name only"},
            {"person_id": "parent-b"},
            {"person_id": "child"},
        ],
    )
    write_json(archive / "studies/lifetimes/lifespans.json", {"child": {"sources": ["S01"], "birth_year": date.today().year - 9}})
    args = ["--root", str(archive)]
    assert main([*args, "sync"]) == 0
    capsys.readouterr()
    journal = archive / "research/questions/progress.jsonl"
    original = journal.read_bytes()
    assert main([*args, "list", "--person", "child", "--details"]) == 0
    assert json.loads(capsys.readouterr().out)["items"] == []
    assert main([*args, "show", "--person", "parent-a", "--question", "identity.names"]) == 2
    assert capsys.readouterr().out == ""
    assert main([*args, "history", "--person", "parent-a"]) == 0
    assert json.loads(capsys.readouterr().out)["items"] == []
    assert main([*args, "marriages"]) == 0
    assert json.loads(capsys.readouterr().out)["couples"] == []
    review = tmp_path_factory.mktemp("owner-only") / "adult.json"
    write_json(review, {"person_id": "parent-a", "confirmed_adult_on": "2000-01-01"})
    private = [*args, "private-plan", "--person", "parent-a", "--adult-review", str(review)]
    review.chmod(0o644)
    assert main(private) == 2
    review.chmod(0o600)
    assert main(private) == 0
    result = json.loads(capsys.readouterr().out)
    assert set(result["questions"]) == VITAL_QUESTIONS
    assert "parent-a" not in json.dumps(result)
    assert main([*private, "--question", "family.marriages", "--related-person", "child"]) == 0
    assert json.loads(capsys.readouterr().out)["questions"] == []
    assert main([*private, "--question", "work.occupations", "--event-through", "2010-12-31"]) == 0
    assert json.loads(capsys.readouterr().out)["questions"] == []
    assert main([*private, "--question", "work.occupations", "--event-from", "2000-01-01", "--event-through", "2010-12-31"]) == 0
    assert json.loads(capsys.readouterr().out)["questions"] == ["work.occupations"]
    write_json(review, {"person_id": "parent-a", "confirmed_adult_on": "2026-12-11"})
    review.chmod(0o600)
    assert adult_review(review, archive, "parent-a", date(2026, 12, 11))
    assert not adult_review(review, archive, "parent-a", date(2026, 12, 10))
    assert journal.read_bytes() == original
