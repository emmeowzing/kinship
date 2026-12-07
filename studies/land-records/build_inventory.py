"""Build a county and source directory, never a public file of individual matches."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

CENSUS_URL = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2026_Gazetteer/2026_Gaz_counties_national.zip"
CENSUS_SHA256 = "6a99ca00efbc0be5112e225d4102704c51d5ce3b16e3afd6e4159460595fd12a"
GAZETTEER_MEMBER = "2026_Gaz_counties_national.txt"
ACCESS = {
    "public_api",
    "public_bulk",
    "public_interactive",
    "restricted",
    "offline_only",
}

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE county(
    geoid TEXT PRIMARY KEY, state TEXT NOT NULL, name TEXT NOT NULL,
    scope TEXT NOT NULL CHECK(scope IN ('state','district','territory'))
);
CREATE TABLE jurisdiction(
    id TEXT PRIMARY KEY, state TEXT NOT NULL, agency TEXT NOT NULL, service_area TEXT NOT NULL
);
CREATE TABLE source(
    id TEXT PRIMARY KEY, jurisdiction_id TEXT NOT NULL REFERENCES jurisdiction(id),
    record_type TEXT NOT NULL, access TEXT NOT NULL,
    official_url TEXT NOT NULL, portal_url TEXT, adapter TEXT, coverage TEXT NOT NULL,
    verified_on TEXT NOT NULL
);
CREATE TABLE county_source(
    county_geoid TEXT NOT NULL REFERENCES county(geoid),
    source_id TEXT NOT NULL REFERENCES source(id),
    PRIMARY KEY(county_geoid,source_id)
);
CREATE VIEW county_coverage AS
 SELECT c.geoid,c.state,c.name,c.scope,
        SUM(CASE WHEN s.record_type='assessment' THEN 1 ELSE 0 END) AS assessor_sources,
        SUM(CASE WHEN s.record_type='deed_index' THEN 1 ELSE 0 END) AS recording_sources
 FROM county c LEFT JOIN county_source cs ON c.geoid=cs.county_geoid
 LEFT JOIN source s ON cs.source_id=s.id GROUP BY c.geoid;
"""


def read_counties(archive: Path) -> list[tuple[str, str, str, str]]:
    if hashlib.sha256(archive.read_bytes()).hexdigest() != CENSUS_SHA256:
        raise ValueError("Not the pinned 2026 Census county archive.")
    with ZipFile(archive) as data:
        member = data.getinfo(GAZETTEER_MEMBER)
        if member.file_size > 1_000_000:
            raise ValueError("County archive member exceeds expected size.")
        data_text = io.TextIOWrapper(data.open(member), encoding="utf-8-sig")
        rows = []
        for row in csv.DictReader(data_text, delimiter="|"):
            state, geoid, name = (row[key].strip() for key in ("USPS", "GEOID", "NAME"))
            if (
                not re.fullmatch(r"[A-Z]{2}", state)
                or not re.fullmatch(r"\d{5}", geoid)
                or not name
            ):
                raise ValueError("Invalid county identity.")
            rows.append(
                (
                    geoid,
                    state,
                    name,
                    {"DC": "district", "PR": "territory"}.get(state, "state"),
                )
            )
    if (
        len({x[0] for x in rows}) != len(rows)
        or Counter(x[3] for x in rows)
        != {"state": 3143, "district": 1, "territory": 78}
        or len({x[1] for x in rows if x[3] == "state"}) != 50
    ):
        raise ValueError("Unexpected Census inventory coverage.")
    return sorted(rows)


def plan_sources(rows, source_file: Path):
    state_by_county = {geoid: state for geoid, state, _, _ in rows}
    result = []
    for s in json.loads(source_file.read_text(encoding="utf-8")):
        members = s["county_geoids"]
        if members == "statewide":
            members = [
                geoid for geoid, state in state_by_county.items() if state == s["state"]
            ]
        if (
            not members
            or len(members) != len(set(members))
            or any(state_by_county.get(geoid) != s["state"] for geoid in members)
        ):
            raise ValueError(f"Source has invalid county links: {s['id']}")
        if s["access"] not in ACCESS or (
            s["adapter"] and s["access"] not in {"public_api", "public_bulk"}
        ):
            raise ValueError(f"Invalid access declaration: {s['id']}")
        for key in ("source_url", "portal_url"):
            if s.get(key) and (
                urlsplit(s[key]).scheme != "https" or not urlsplit(s[key]).hostname
            ):
                raise ValueError(f"Expected an official HTTPS citation: {s['id']}")
        result.append((s, members))
    return result


def build(archive: Path, source_file: Path, output: Path):
    rows = read_counties(archive)
    plans = plan_sources(rows, source_file)
    # Never overwrite an existing inventory or a private research ledger.
    with output.open("xb"):
        pass
    with sqlite3.connect(output) as conn:
        conn.executescript(SCHEMA)
        conn.executemany(
            "INSERT INTO metadata VALUES(?,?)",
            [
                ("census_source", CENSUS_URL),
                ("census_sha256", CENSUS_SHA256),
                ("census_vintage", "2026"),
            ],
        )
        conn.executemany("INSERT INTO county VALUES(?,?,?,?)", rows)
        for s, members in plans:
            conn.execute(
                "INSERT INTO jurisdiction VALUES(?,?,?,?)",
                (s["id"], s["state"], s["agency"], s["jurisdiction"]),
            )
            conn.execute(
                "INSERT INTO source VALUES(?,?,?,?,?,?,?,?,?)",
                (
                    s["id"],
                    s["id"],
                    s["record_type"],
                    s["access"],
                    s["source_url"],
                    s.get("portal_url"),
                    s["adapter"],
                    s["coverage"],
                    s["verified_on"],
                ),
            )
            conn.executemany(
                "INSERT INTO county_source VALUES(?,?)", [(g, s["id"]) for g in members]
            )
        assert conn.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        assert not conn.execute("PRAGMA foreign_key_check").fetchall()
        total = conn.execute("SELECT COUNT(*) FROM county").fetchone()[0]
        recorder = conn.execute(
            "SELECT COUNT(*) FROM county_coverage WHERE recording_sources>0"
        ).fetchone()[0]
        print(
            f"Verified {total:,} county/equivalent rows; {recorder:,} county rows with a verified deed-index lead."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gazetteer_zip", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--sources", type=Path, default=Path(__file__).with_name("sources.json")
    )
    args = parser.parse_args()
    build(args.gazetteer_zip, args.sources, args.output)
