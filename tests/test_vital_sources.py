"""Exercise historical source inventory, validation and transaction-safe collection."""

import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from kinship.research.vitals.catalog import KINDS, STATES, catalog
from kinship.research.vitals.ny_death import PAGE_SIZE, IndexEntry, Query, parse_page, request_url
from kinship.research.vitals.staging import Progress, collect


def test_catalog_covers_each_state_kind_without_claiming_unknown_access() -> None:
    """Require fifty distinct states and an explicit entry per record type."""
    assert len(set(STATES)) == 50
    assert {(row.state, row.kind) for row in catalog()} == {(state, kind) for state in STATES for kind in KINDS}
    assert [row.access for row in catalog("PA")] == ["unknown"] * 3
    assert [row.id for row in catalog("NY") if row.adapter] == ["ny-death-history"]


def test_public_query_is_exact_and_never_requests_certificate_numbers() -> None:
    """Exercise SoQL quoting, source location and age gating."""
    assert not any("stfileno" in value for value in parse_qs(urlsplit(request_url(Query("O'Connell", 1963), 100)).query)["$select"])
    assert parse_qs(urlsplit(request_url(Query("O'Connell", 1963), 100)).query)["$where"] == [
        "data_year='1963' AND upper(decedent_ln)='O''CONNELL'",
    ]
    for name, year in [("%", 1963), ("Example; OR", 1963), ("Example", 2020), ("Example", 1900)]:
        with pytest.raises(ValueError):
            Query(name, year)


def test_parse_page_validates_source_and_filters_unneeded_fields() -> None:
    """Treat off-query rows and suspiciously repeated index keys as upstream errors."""
    row = {"source_id": "stable-key", "decedent_ln": "EXAMPLE", "dateof_death": "1963-01-01T00:00:00.000", "stfileno": "1"}
    assert parse_page(json.dumps([row]).encode(), Query("Example", 1963)) == [
        IndexEntry("stable-key", "", "", "EXAMPLE", "1963-01-01"),
    ]
    for rows in ([row, row], [{"decedent_ln": "OTHER", "dateof_death": "1963-01-01"}], [{"source_id": "2", "dateof_death": "2026-01-01"}]):
        with pytest.raises(ValueError):
            parse_page(json.dumps(rows).encode(), Query("Example", 1963))


def test_capture_resumes_failed_page_without_advancing(tmp_path: Path) -> None:
    """Resume the exact failed offset and do not fetch a finished query again."""
    database = tmp_path / "stage.sqlite"
    query = Query("Example", 1963)
    calls: list[int] = []

    def first(_: Query, offset: int) -> list[IndexEntry]:
        calls.append(offset)
        if offset:
            raise OSError("publisher unavailable")
        return [IndexEntry(str(i), "", "", "EXAMPLE", "1963-01-01") for i in range(PAGE_SIZE)]

    with pytest.raises(OSError, match="publisher unavailable"):
        collect(database, query, loader=first)
    assert calls == [0, PAGE_SIZE]
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT next_offset, complete FROM vital_queries").fetchone() == (PAGE_SIZE, 0)

    def resumed(_: Query, offset: int) -> list[IndexEntry]:
        calls.append(offset)
        return [IndexEntry("different", "", "", "EXAMPLE", "1963-02-02")]

    assert collect(database, query, loader=resumed) == Progress(PAGE_SIZE + 1, True)
    assert collect(database, query, loader=resumed) == Progress(PAGE_SIZE + 1, True)
    assert calls == [0, PAGE_SIZE, PAGE_SIZE]
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM vital_candidates").fetchone() == (PAGE_SIZE + 1,)
        assert "$offset=100" in connection.execute(
            "SELECT retrieval_url FROM vital_candidates WHERE upstream_row='different'",
        ).fetchone()[0].replace("%24offset", "$offset")


def test_cli_lists_public_and_unreviewed_sources() -> None:
    """Test the same module entrypoint documented for users."""
    done = subprocess.run(
        [sys.executable, "-m", "kinship.cli.vitals", "catalog", "--state", "ny"], capture_output=True, text=True, check=True
    )
    data = json.loads(done.stdout)
    assert all(row["state"] == "NY" for row in data)
    assert {row["access"] for row in data} == {"downloadable", "searchable", "contact-or-fee"}
