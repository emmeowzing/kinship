"""Checkpoint a public index lookup only after committing its candidate rows."""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from attrs import frozen

from .catalog import NY_DEATH
from .ny_death import PAGE_SIZE, IndexEntry, Query, fetch_page, request_url

_SCHEMA = """
CREATE TABLE IF NOT EXISTS vital_queries (
    source TEXT NOT NULL, surname TEXT NOT NULL, year INTEGER NOT NULL,
    next_offset INTEGER NOT NULL DEFAULT 0 CHECK(next_offset >= 0),
    complete INTEGER NOT NULL DEFAULT 0 CHECK(complete IN (0,1)),
    PRIMARY KEY(source, surname, year)
);
CREATE TABLE IF NOT EXISTS vital_candidates (
    source TEXT NOT NULL, query_surname TEXT NOT NULL, query_year INTEGER NOT NULL,
    upstream_row TEXT NOT NULL, given TEXT NOT NULL, middle TEXT NOT NULL,
    surname TEXT NOT NULL, death_date TEXT NOT NULL, retrieved_at TEXT NOT NULL,
    retrieval_url TEXT NOT NULL,
    PRIMARY KEY(source, query_surname, query_year, upstream_row)
);
"""


@frozen
class Progress:
    """Persisted state of the scoped lookup, never a coverage claim."""

    next_offset: int
    complete: bool


def collect(
    database: Path,
    query: Query,
    pages: int | None = None,
    loader: Callable[[Query, int], list[IndexEntry]] = fetch_page,
) -> Progress:
    """Collect scoped results, resuming from a checkpoint after any failure."""
    if pages is not None and pages < 1:
        raise ValueError("The page budget must be positive.")
    key = (NY_DEATH, query.surname.upper(), query.year)
    with closing(sqlite3.connect(database, autocommit=True)) as connection:
        connection.executescript(_SCHEMA)
        connection.execute("INSERT OR IGNORE INTO vital_queries (source, surname, year) VALUES (?,?,?)", key)
        scanned = 0
        while True:
            row = connection.execute(
                "SELECT next_offset, complete FROM vital_queries WHERE source=? AND surname=? AND year=?",
                key,
            ).fetchone()
            if row is None:
                raise RuntimeError("Missing vital index checkpoint.")
            offset, complete = int(row[0]), bool(row[1])
            if complete or (pages is not None and scanned >= pages):
                return Progress(offset, complete)
            entries = loader(query, offset)
            fetched = datetime.now(UTC).isoformat()
            page_url = request_url(query, offset)
            # Compare and advance inside the same transaction as the page insert.
            connection.execute("BEGIN IMMEDIATE")
            try:
                changed = connection.execute(
                    """UPDATE vital_queries SET next_offset=?, complete=?
                       WHERE source=? AND surname=? AND year=? AND next_offset=? AND complete=0""",
                    (offset + len(entries), len(entries) < PAGE_SIZE, *key, offset),
                )
                if changed.rowcount == 1:
                    connection.executemany(
                        "INSERT INTO vital_candidates VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (
                            (*key, entry.upstream_row, entry.given, entry.middle, entry.surname, entry.death_date, fetched, page_url)
                            for entry in entries
                        ),
                    )
                connection.execute("COMMIT")
            except BaseException:
                connection.execute("ROLLBACK")
                raise
            scanned += 1
