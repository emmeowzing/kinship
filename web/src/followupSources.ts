type FollowupSource = {
  label: string;
  href: `https://${string}`;
};

const lookups: Readonly<Record<string, Readonly<Record<string, readonly FollowupSource[]>>>> = {
  'oliver-graves-allis': {
    "Inspect partition file 147 and the Oliver Allis/Mary Ann Beach Bible transcriptions at DAR GRC NY:S2:V115 p.46, NY:S2:V108 p.58 and OK:S2:V104 p.50. Follow children's records, Kendall minutes, land and probate.": [
      { label: 'Ontario County partition index · p. 18', href: 'https://www.ontariocountyny.gov/DocumentCenter/View/26943/INDEX_Partitions_CommonPleas#page=18' },
      { label: 'DAR Bible index', href: 'https://www.dar.org/grs/bibleindex' },
      { label: 'Kendall clerk listing', href: 'https://cms9files.revize.com/orleanscountynynew/2025%20Orleans%20County%20Roster.pdf#page=22' },
      { label: 'Orleans County land records', href: 'https://www.orleanscountyny.gov/government/county_clerk/index.php' },
      { label: 'New York probate catalog', href: 'https://www.familysearch.org/en/search/collection/1920234' },
      { label: 'DAR library access guide', href: 'https://www.dar.org/library/collections/dar-digital-resources-genealogical-research' },
    ],
  },
  'lynde-ellis-1815': {
    'Inspect the original petition and signatures to check the indexed name, legal capacity and relationship to the other parties. Search the spelling as printed and record tested variants separately.': [
      { label: 'Ontario County partition index · p. 18', href: 'https://www.ontariocountyny.gov/DocumentCenter/View/26943/INDEX_Partitions_CommonPleas#page=18' },
      { label: 'Original-record access', href: 'https://www.ontariocountyny.gov/370/Record-Indexes' },
    ],
  },
  'abijah-lewis': {
    'Read the fuller December 4, 1947 Lyndonville Enterprise notice promised by the November 27 announcement, then inspect the Indiana birth.': [
      { label: 'Lyndonville Enterprise microfilm holdings', href: 'https://nysl.nysed.gov/nysnp/all/437' },
    ],
  },
  'helen-m-fackler': {
    'Check the 1934 obituary and original census entries.': [
      { label: '1930 census reel · Shelby ED 37-29', href: 'https://archive.org/details/newyorkcensus00reel1635' },
    ],
  },
  'seth-allis': {
    'Read Brockport Republic October 21, 1886, p. 2 col. 4 and Clarendon directory 1903, printed p. 138.': [
      { label: 'Clarendon directory · printed p. 138', href: 'https://www.libraryweb.org/~digitized/miscdir/Directory_of_Orleans_County_1903.pdf#page=136' },
      { label: 'Brockport Republic microfilm holdings', href: 'https://nysl.nysed.gov/nysnp/all/428' },
    ],
  },
  'hettie-coy': {
    'Read Brockport Republic, May 1, 1924, p. 5 col. 3.': [
      { label: 'Brockport Republic microfilm holdings', href: 'https://nysl.nysed.gov/nysnp/all/428' },
    ],
  },
  'james-allis': {
    'Read Brockport Republic, May 3, 1888, p. 2 col. 3 and p. 3 col. 5; reconcile May 1 versus May 2 death dates.': [
      { label: 'Brockport Republic microfilm holdings', href: 'https://nysl.nysed.gov/nysnp/all/428' },
    ],
  },
};

/** Attach reviewed lookup links without changing the questionnaire's exact prompt text. */
export function followupSources(personId: string, prompt: string): readonly FollowupSource[] {
  return lookups[personId]?.[prompt] ?? [];
}
