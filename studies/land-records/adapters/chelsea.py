"""Return a narrow Chelsea assessor lookup and candidate Suffolk deed references."""

import argparse
import json
import re
from urllib.parse import urlencode
from urllib.request import urlopen

ENDPOINT = (
    "https://services.arcgis.com/4fG3YBzBoefRGq66/ArcGIS/rest/services/"
    "Chelsea_MA_Tax_Parcels/FeatureServer/0/query"
)
DEEDS = "https://www.masslandrecords.com/Suffolk/D/Default.aspx"
FIELDS = (
    "LOC_ID",
    "MAP_PAR_ID",
    "SITE_ADDR",
    "REM_PRCL_LOCN_APT",
    "LS_BOOK",
    "LS_PAGE",
    "LS_DATE",
)


def lookup(address_prefix: str, unit: str | None = None):
    address = " ".join(address_prefix.upper().split())
    if not re.fullmatch(r"[0-9]{1,6}[A-Z]? [A-Z0-9][A-Z0-9 .'-]{1,72}", address):
        raise ValueError(
            "Enter a house number and street, without an apartment suffix."
        )
    literal = address.replace("'", "''")
    where = f"UPPER(SITE_ADDR) LIKE '{literal}%'"
    if unit is not None:
        name = unit.strip().upper()
        if not re.fullmatch(r"[A-Z0-9-]{1,12}", name):
            raise ValueError("Invalid unit selector.")
        where += f" AND UPPER(REM_PRCL_LOCN_APT) = '{name}'"
    params = {
        "f": "json",
        "where": where,
        "outFields": ",".join(FIELDS),
        "returnGeometry": "false",
        "resultRecordCount": 75,
    }
    with urlopen(ENDPOINT + "?" + urlencode(params), timeout=15) as response:
        data = json.loads(response.read(1_000_000))
    if "error" in data or "features" not in data or data.get("exceededTransferLimit"):
        raise RuntimeError(
            "The assessor response failed or was incomplete; no conclusion can be drawn."
        )
    results = []
    for feature in data["features"]:
        values = {field: feature["attributes"].get(field) for field in FIELDS}
        book, page = str(values["LS_BOOK"] or ""), str(values["LS_PAGE"] or "")
        if book.isdecimal() and page.isdecimal():
            values["candidate_deed_url"] = (
                DEEDS + "?" + urlencode({"Book": int(book), "Page": int(page)})
            )
        results.append(values)
    return {
        "source": ENDPOINT,
        "county_geoid": "25025",
        "record_type": "assessor_parcel_candidate",
        "ownership_verified": False,
        "unit_disambiguation_needed": unit is None and len(results) > 1,
        "candidates": results,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("address_prefix")
    parser.add_argument("--unit")
    args = parser.parse_args()
    print(json.dumps(lookup(args.address_prefix, args.unit), indent=2))
