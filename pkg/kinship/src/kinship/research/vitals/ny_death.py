"""Read a narrowly scoped historical death-index query using NY's public SODA API."""

import json
import re
from datetime import date, datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from attrs import frozen

from .catalog import NY_DEATH

ENDPOINT = "https://health.data.ny.gov/resource/vafa-pf2s.json"
PAGE_SIZE = 100


@frozen
class Query:
    """A single historical surname/year rather than a population sweep."""

    surname: str
    year: int

    def __attrs_post_init__(self) -> None:
        """Reject unsafe names and years not entirely within the release threshold."""
        if not 1957 <= self.year <= date.today().year - 51:
            raise ValueError("Year must be at least 1957 and wholly more than 50 years old.")
        if not re.fullmatch(r"[^\W\d_][^\W\d_]*(?:[ .’'-][^\W\d_]+)*", self.surname) or len(self.surname) > 80:
            raise ValueError("Use a single exact surname, with only letters and ordinary name separators.")


@frozen
class IndexEntry:
    """An index candidate; does not establish a person's identity or kinship."""

    upstream_row: str
    given: str
    middle: str
    surname: str
    death_date: str


def request_url(query: Query, offset: int) -> str:
    """Construct a publisher-documented bounded page request."""
    surname = query.surname.upper().replace("'", "''")
    parameters = {
        "$select": ":id as source_id,decedent_fn,decedent_mn,decedent_ln,dateof_death",
        "$where": f"data_year='{query.year}' AND upper(decedent_ln)='{surname}'",
        "$order": ":id ASC",
        "$limit": str(PAGE_SIZE),
        "$offset": str(offset),
    }
    return f"{ENDPOINT}?{urlencode(parameters)}"


def fetch_page(query: Query, offset: int) -> list[IndexEntry]:
    """Read one page, rejecting non-index responses without advancing its cursor."""
    request = Request(request_url(query, offset), headers={"Accept": "application/json", "User-Agent": "Kinship historic-vitals/1.0"})
    with urlopen(request, timeout=30) as response:
        if response.url.split("?", 1)[0] != ENDPOINT or response.headers.get_content_type() != "application/json":
            raise ValueError(f"Unexpected response from the publisher. See {NY_DEATH}.")
        raw = response.read(256_001)
    if len(raw) > 256_000:
        raise ValueError("Unexpectedly large index response.")
    return parse_page(raw, query)


def parse_page(raw: bytes, query: Query) -> list[IndexEntry]:
    """Validate publisher rows and retain only necessary fields plus record provenance."""
    rows = json.loads(raw)
    if not isinstance(rows, list) or len(rows) > PAGE_SIZE:
        raise ValueError("Expected a bounded JSON list of index rows.")
    entries = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Expected a JSON object for each index row.")
        source_id = str(row.get("source_id", ""))
        death_date = datetime.fromisoformat(str(row.get("dateof_death", ""))).date()
        surname = str(row.get("decedent_ln", ""))
        if not source_id or source_id in seen or death_date.year != query.year or surname.upper() != query.surname.upper():
            raise ValueError("Index row did not match the requested surname/year or lacked unique provenance.")
        seen.add(source_id)
        entries.append(
            IndexEntry(source_id, str(row.get("decedent_fn", "")), str(row.get("decedent_mn", "")), surname, death_date.isoformat())
        )
    return entries
