# County land-record research

This is a geographic and source inventory. It is not a database of relatives’
properties. No family names, residential addresses, deeds or private results
should be committed from a pilot or routine collection run.

<!-- toc:start -->
- [Coverage and reproduction](#coverage-and-reproduction)
- [Intake](#intake)
- [Suffolk and Chelsea](#suffolk-and-chelsea)
<!-- toc:end -->

## Coverage and reproduction

The pinned [2026 Census County Gazetteer](https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.2026.html)
contains 3,143 counties and equivalents across all 50 states, plus D.C. and 78
Puerto Rico equivalents. Independent cities, Louisiana parishes, Alaska boroughs
and census areas, and Connecticut planning regions are geography, not necessarily
the office that records deeds. The SQLite schema links source jurisdictions to
their actual coverage without assuming that each county has its own recorder.

```sh
curl --fail --location --output counties.zip \
  https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2026_Gazetteer/2026_Gaz_counties_national.zip
python studies/land-records/build_inventory.py counties.zip counties.sqlite3
```

Query `county_coverage` for published assessment and recording routes. Zero is
not a claim that a jurisdiction lacks records; it means no source is recorded
for that record type yet. The initial inventory verifies Suffolk’s deed index,
Chelsea’s assessor API and MassGIS’ statewide assessment downloads. It does not
claim that other deed portals have been reviewed.

## Intake

- Verify the publisher and access class first. Record the office, geographic
  coverage, oldest/most recent confirmed records, supported formats, reuse
  limits, stable source links, and last verified date.
- One Python adapter per distinct data interface, with explicit source
  configuration per jurisdiction. For a public interactive index without a
  supported programmatic route, leave it manual. Do not automate paid, signed-in,
  blocked or CAPTCHA-protected endpoints, or label an untested route available.
- Match historical relatives against aliases, dates and documented places or
  associates. A name-only hit remains a lead. A tax parcel is an assessor’s
  observation, a mortgage is not a conveyance, and a deed’s named grantors or
  grantees must be confirmed before making an ownership claim. Keep evidence
  book/page or instrument ID, document type, date, role, coverage and match
  rationale. Record competing candidates and avoid equating no hit with no land.
- Keep living-person property and ambiguous matches out of public outputs.
  Results for the user’s own property stay private. If a source does not support
  historical records, record the gap explicitly.
- Run bounded county groups in parallel only across independent publishers.
  Checkpoint by source and vintage; do not retry a hold by switching identities
  or endpoints. Track verified, manual, unavailable and incomplete states separately.

## Suffolk and Chelsea

The [Suffolk Registry’s public index](https://massrods.com/suffolk/services/document-search2/)
covers both Recorded and Registered Land, with incomplete older online coverage.
The [Chelsea assessor API](https://services.arcgis.com/4fG3YBzBoefRGq66/ArcGIS/rest/services/Chelsea_MA_Tax_Parcels/FeatureServer/0)
can return parcel and last-sale deed references by address. Use explicit unit
selection for condos when available:

```sh
python studies/land-records/adapters/chelsea.py 'HOUSE-NUMBER STREET' --unit UNIT
```

The script returns assessor candidates, not ownership. It does not fetch owner
names, mailing addresses, parcel geometry or the deed images. Verify the matching
book/page in the recorder’s official index.

The next Massachusetts coverage wave can use the [official MassGIS district layer](https://www.mass.gov/info-details/massgis-data-registries-of-deeds-districts) to distinguish recording districts from county borders. An office appearing in the directory does not mark its portal as tested. See the [recorder-source checks](recorder-source-checks.md) for routing evidence and the Orleans County, New York portal leads.

`match.py` can triage local structured lists of names and source observations;
it prints only identifiers and classifications. An exact alias alone does not
identify a person. Even a corroborated recorded instrument is marked for review
rather than converted automatically to an ownership fact. These input lists are
private and are not part of the inventory.

The included `county-inventory.sqlite3.gz` is the initial generated database.
It contains only public geography and agency metadata. Decompress a copy with
`gzip -dc county-inventory.sqlite3.gz > county-inventory.sqlite3` before querying.

The registry uses an interactive JavaScript form. A plain HTTP 200 can be a bootstrap page, not a result. For a focused public book/page lookup, enable the optional Poetry group with `poetry install --with land-records`, install the local Chromium runtime with `poetry run playwright install chromium`, then run `poetry run python studies/land-records/adapters/suffolk.py BOOK PAGE`. The adapter uses the ordinary visible registry form, stops at access errors, and prints selected index metadata without parties or address fields.

See the [source adapter contract](adapter-contracts.md) before adding another registrar.
