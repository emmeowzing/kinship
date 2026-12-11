"""Exercise private adult planning and ordinary queue filters using synthetic subjects."""

from __future__ import annotations

import json
from datetime import date
from typing import TYPE_CHECKING

import pytest
from kinship.storage.json import write_json
from kinship_questions.cli.main import main
from kinship_questions.workflow.context import load_context
from kinship_questions.workflow.privacy import OLDER_QUESTIONS, VITAL_QUESTIONS, private_questions, verified_adult

if TYPE_CHECKING:
    from pathlib import Path


def test_adult_plan_cutoff_and_minor(archive: Path) -> None:
    """Known minors and unverified ages cannot acquire search questions."""
    write_json(
        archive / "research/people.json",
        [{"person_id": key, "search_allowed": False, "reason": "Name only"} for key in ("parent-a", "parent-b", "child")],
    )
    write_json(
        archive / "studies/lifetimes/lifespans.json",
        {
            "parent-a": {"sources": ["S01"], "birth_year": 1980},
            "child": {"sources": ["S01"], "birth_year": 2008},
        },
    )
    people = load_context(archive).people
    today = date(2026, 12, 11)
    assert not verified_adult(people["parent-b"], archive, today)
    assert not verified_adult(people["child"], archive, date(2026, 12, 30))
    assert verified_adult(people["child"], archive, date(2026, 12, 31))
    assert private_questions(people["child"], today, archive) == frozenset()
    assert (
        private_questions(people["parent-a"], today, archive, event_from=date(2016, 1, 1), event_through=date(2016, 12, 11))
        == VITAL_QUESTIONS
    )
    assert private_questions(people["parent-a"], today, archive, event_from=date(2016, 1, 1), event_through=date(2016, 12, 10)) == (
        VITAL_QUESTIONS | OLDER_QUESTIONS
    )


def test_sources_and_approximate_age_do_not_grant_eligibility(archive: Path) -> None:
    """A missing source, estimated age or age interval crossing the cutoff fails closed."""
    write_json(
        archive / "studies/lifetimes/lifespans.json",
        {
            "parent-a": {"sources": ["S999"], "birth_year": 1980},
            "parent-b": {"sources": ["S01"], "birth_year": 1980, "estimated_birth": True},
            "child": {"sources": ["S01"], "birth_year_range": [2006, 2012], "note": "Example conflicting birth years"},
        },
    )
    people = load_context(archive).people
    assert not any(verified_adult(person, archive, date(2026, 12, 11)) for person in people.values())


def test_private_plan_cli_is_automatic_separate_and_read_only(archive: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Packets, history and marriage lists cannot expose protected subjects."""
    write_json(
        archive / "research/people.json",
        [
            {"person_id": "parent-a", "search_allowed": False, "reason": "Name only"},
            {"person_id": "parent-b"},
            {"person_id": "child", "search_allowed": False, "reason": "Name only"},
        ],
    )
    write_json(
        archive / "studies/lifetimes/lifespans.json",
        {
            "parent-a": {"sources": ["S01"], "birth_year": 1980},
            "child": {"sources": ["S01"], "birth_year": date.today().year - 9},
        },
    )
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
    private = [*args, "private-plan", "--person", "parent-a"]
    assert main(private) == 0
    result = json.loads(capsys.readouterr().out)
    assert set(result["questions"]) == VITAL_QUESTIONS
    assert "parent-a" not in json.dumps(result)
    assert main([*private, "--question", "family.marriages", "--related-person", "child"]) == 0
    assert json.loads(capsys.readouterr().out)["questions"] == []
    assert main([*args, "private-plan", "--person", "child"]) == 0
    assert json.loads(capsys.readouterr().out)["questions"] == []
    with pytest.raises(SystemExit) as rejected:
        main([*args, "private-plan", "--person", "child", "--adult-review", "override.json"])
    assert rejected.value.code == 2
    assert main([*private, "--question", "work.occupations", "--event-through", "2010-12-31"]) == 0
    assert json.loads(capsys.readouterr().out)["questions"] == []
    assert main([*private, "--question", "work.occupations", "--event-from", "2000-01-01", "--event-through", "2010-12-31"]) == 0
    assert json.loads(capsys.readouterr().out)["questions"] == ["work.occupations"]
    assert journal.read_bytes() == original
