# Historical vital-record coverage and collection

```sh
poetry run python -m kinship.cli.vitals catalog
poetry run python -m kinship.cli.vitals catalog --state NY
poetry run python -m kinship.cli.vitals ny-death --surname EXAMPLE --year 1963 --database /path/outside/repo/vitals.sqlite --pages 1
```

The catalog lists birth, marriage, and death for each of the 50 states.
An unknown entry is a research gap, not evidence of no records or access.
The [CDC jurisdiction directory](https://www.cdc.gov/nchs/w2w/index.htm) points to record custodians;
it is not a public download API. Verified New York routes distinguish statewide and city
custodians, index access and certificate requests. The catalog also identifies documented
search or request routes for Massachusetts, Missouri, and Ohio. New York City birth, marriage,
and death datasets have official download routes but no automated ingest in this release.

The first adapter uses the [New York State Department of Health death index](https://health.data.ny.gov/Health/Genealogical-Research-Death-Index-Beginning-1957/vafa-pf2s).
It covers the publisher's released data starting in 1957, outside New York City. It permits
one explicitly requested exact surname and a whole eligible historical year at a time.
The publisher limits the index to decedents at least 50 years ago; the CLI restricts to whole
eligible years and does not assume every eligible year has been published. Check a no-match
against alternate name spellings, geographic scope and available years; it is not evidence
that someone did not die there. New York statewide birth and marriage holdings do not have
an equivalent verified bulk endpoint. Follow the [State Archives guide](https://www.archives.nysed.gov/research/birth-marriage-death-records)
for offline indexes, eligibility and certificate requests. No request or fee is submitted by this CLI.

Each successful page and its checkpoint are one SQLite transaction. Re-run the same command
after an interruption to continue; remove the optional `--pages` budget to finish the query.
Retain the staging database outside the repository; it is not published by the site.
Candidate rows retain the publisher row key, retrieval URL and UTC observation time, but
omit certificate numbers, addresses, and other fields not needed for the lookup.
The public index is not an immutable snapshot: offsets use deterministic publisher row order
but source edits during a multi-page run can shift results. An overlapping row stops that
page without advancing the cursor; start a new staging database to recheck a changed source.
Rows are just candidate records and do not establish a family match or create a genealogy node.
