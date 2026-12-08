"""Track confirmed access separately from unreviewed state and event combinations."""

from typing import Literal

from attrs import frozen

type Kind = Literal["birth", "marriage", "death"]
type Access = Literal["downloadable", "searchable", "contact-or-fee", "unknown"]

KINDS: tuple[Kind, ...] = ("birth", "marriage", "death")
STATES = tuple(
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
)
CDC = "https://www.cdc.gov/nchs/w2w/index.htm"
NY_ARCHIVES = "https://www.archives.nysed.gov/research/birth-marriage-death-records"
NY_DEATH = "https://health.data.ny.gov/Health/Genealogical-Research-Death-Index-Beginning-1957/vafa-pf2s"
MA_SEARCH = "https://www.sec.state.ma.us/VitalRecordsSearch/VitalRecordsSearch.aspx"
MO_PRE1910 = "https://s1.sos.mo.gov/Records/Archives/ArchivesMvc/BirthDeath"
NYC_ARCHIVES = "https://www.nyc.gov/site/records/historical-records/genealogy.page"


@frozen
class Source:
    """An independently reviewed service or explicit coverage gap."""

    id: str
    state: str
    jurisdiction: str
    kind: Kind
    access: Access
    url: str
    limits: str
    adapter: bool = False


VERIFIED = (
    Source(
        "ny-birth",
        "NY",
        "NY State (outside NYC)",
        "birth",
        "contact-or-fee",
        NY_ARCHIVES,
        "Microfiche indexes and certificate application; eligibility and local reporting vary.",
    ),
    Source(
        "ny-marriage",
        "NY",
        "NY State (outside NYC)",
        "marriage",
        "contact-or-fee",
        NY_ARCHIVES,
        "Microfiche indexes and certificate application; eligibility and local reporting vary.",
    ),
    Source(
        "ny-death-history",
        "NY",
        "NY State (outside NYC)",
        "death",
        "downloadable",
        NY_DEATH,
        "1957 onward as published; death at least 50 years ago; index, not certificate; restricted to completed eligible years.",
        True,
    ),
    Source(
        "nyc-birth",
        "NY",
        "New York City",
        "birth",
        "downloadable",
        "https://data.cityofnewyork.us/d/5gq7-rgmv",
        "NYC Municipal Archives digitized index only; consult the official listing for borough dates and missing records.",
    ),
    Source(
        "nyc-marriage",
        "NY",
        "New York City",
        "marriage",
        "downloadable",
        "https://data.cityofnewyork.us/d/j62e-7maa",
        "Digitized marriage certificates only. Separate marriage license index: https://data.cityofnewyork.us/d/d8dr-nyhw",
    ),
    Source(
        "nyc-death",
        "NY",
        "New York City",
        "death",
        "downloadable",
        "https://data.cityofnewyork.us/d/797j-9xvg",
        "1862–1948, digitized certificates in all five boroughs; not complete vital registration.",
    ),
    *(
        Source(
            f"nyc-search-{kind}",
            "NY",
            "New York City",
            kind,
            "searchable",
            NYC_ARCHIVES,
            "Official search/browse interface for digitized historic records; no search-form automation in this adapter.",
        )
        for kind in KINDS
    ),
    *(
        Source(
            f"ma-search-{kind}",
            "MA",
            "Massachusetts Archives",
            kind,
            "searchable",
            MA_SEARCH,
            "1841–1910 searchable volume and page citations; coverage outside these dates is not assumed.",
        )
        for kind in KINDS
    ),
    Source(
        "mo-birth-pre1910",
        "MO",
        "Missouri State Archives",
        "birth",
        "searchable",
        MO_PRE1910,
        "Pre-1910 database is incomplete; survival and indexing vary by county.",
    ),
    Source(
        "mo-death-pre1910",
        "MO",
        "Missouri State Archives",
        "death",
        "searchable",
        MO_PRE1910,
        "Pre-1910 database is incomplete; survival and indexing vary by county.",
    ),
    Source(
        "mo-death-1910",
        "MO",
        "Missouri State Archives",
        "death",
        "searchable",
        "https://s1.sos.mo.gov/records/Archives/ArchivesMvc/DeathCertificates",
        "Separate 1910–1975 death-certificate database.",
    ),
    Source(
        "mo-marriage-county",
        "MO",
        "County Recorder of Deeds",
        "marriage",
        "contact-or-fee",
        "https://www.sos.mo.gov/archives/resources/county/croll2.asp",
        "This archival guide points to the county recorder for the official marriage record; local access differs.",
    ),
    Source(
        "oh-death-index",
        "OH",
        "Ohio History Connection",
        "death",
        "searchable",
        "https://resources.ohiohistory.org/death/",
        "Searchable archival index; some certificates may be omitted; ordering a copy is separate.",
    ),
)


def catalog(state: str | None = None) -> tuple[Source, ...]:
    """List confirmed routes and separately mark missing verifications."""
    covered = {(source.state, source.kind) for source in VERIFIED}
    missing = (
        Source(
            f"{code.lower()}-{kind}-unreviewed",
            code,
            "State coverage not verified",
            kind,
            "unknown",
            CDC,
            "CDC jurisdiction directory is a discovery lead, not evidence of an open index or a fee.",
        )
        for code in STATES
        for kind in KINDS
        if (code, kind) not in covered
    )
    return tuple(row for row in (*VERIFIED, *missing) if state is None or state == row.state)
