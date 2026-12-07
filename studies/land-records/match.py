"""Classify private land-record leads without confusing an index hit with ownership."""

import argparse
import json
import re
import unicodedata
from pathlib import Path


def normalized(value):
    value = str(value or "").casefold()
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", value)))


def classify(person, record):
    aliases = {normalized(x) for x in person.get("aliases", []) if normalized(x)}
    if not aliases or normalized(record.get("party_name")) not in aliases:
        return "no_alias_match"
    if person.get("scope") not in {"deceased", "requester", "consenting_living"}:
        return "out_of_scope"
    year = record.get("year")
    if year and (
        year < (person.get("birth_year") or 0)
        or year > (person.get("death_year") or 9999)
    ):
        return "date_conflict"
    counties = set(person.get("county_geoids", []))
    locators = set(person.get("documented_property_locators", []))
    if (
        record.get("county_geoid") in counties
        and record.get("property_locator") in locators
    ):
        if record.get("source_kind") == "recorded_instrument" and record.get("locator"):
            return "corroborated_instrument_for_review"
        return "corroborated_assessor_lead"
    if record.get("county_geoid") in counties:
        return "name_and_county_lead"
    return "name_only_lead"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_people", type=Path)
    parser.add_argument("private_records", type=Path)
    args = parser.parse_args()
    people = json.loads(args.private_people.read_text())
    records = json.loads(args.private_records.read_text())
    for p in people:
        for r in records:
            confidence = classify(p, r)
            if confidence not in {"no_alias_match", "out_of_scope"}:
                print(
                    json.dumps(
                        {
                            "person_id": p["id"],
                            "record_id": r["id"],
                            "classification": confidence,
                        }
                    )
                )
