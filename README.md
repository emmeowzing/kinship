# Kinship

My family tree.

[Open the interactive family explorer](https://tree.aperiodicity.com/) to search people, pan and zoom through the tree, and follow timelines, documents and source evidence. [Website development and deployment](docs/website.md).

<!-- toc:start -->
- [Family tree](#family-tree)
- [Life and work](#life-and-work)
  - [Military service](#military-service)
- [Places and journeys](#places-and-journeys)
- [Current relatives](#current-relatives)
- [Research in progress](#research-in-progress)
- [Contribute](#contribute)
- [Sources and methods](#sources-and-methods)
<!-- toc:end -->

## Family tree

[![Historical ancestry](https://raw.githubusercontent.com/emmeowzing/kinship/master/studies/kinship-network/kinship-ancestors.png)](studies/kinship-network/kinship-ancestors.svg)

The archive follows **283 people**. This ancestry view shows 57 people, including name-only current anchors. The family views retain each household and its children, with matching references for people who appear in later partnerships. Dashed links preserve uncertainty.[^tree]

[Explore everyone](studies/family-tree/README.md) | [Browse the ancestor directory](studies/family-tree/directory.md) | [Open the complete network](studies/kinship-network/kinship-network.svg) | [Full tree with unconfirmed leads highlighted](studies/kinship-network/kinship-unconfirmed.svg)

The [merged life history](studies/event-history/README.md) brings together **792 source observations**. A separate [lifetime chart](studies/lifetimes/README.md) keeps people with missing or conflicting dates visible.[^history]

## Life and work

[![Recorded occupations](https://raw.githubusercontent.com/emmeowzing/kinship/master/studies/work-and-service/occupations.png)](studies/work-and-service/README.md)

Retained records describe civilian work for **30 people** and affirmative military service for **11 people**. The chart allows several careers in one life, counting each person once per category.[^work]

| Relative | Work and contributions |
| --- | --- |
| Roger L. Misso | Kodak employee, parish usher and former Knights of Columbus Grand Knight.[^roger] |
| Janet Doyle Wooldridge and Bonnie Fackler Stremich | Janet was a nurse's aide at Orleans County Nursing Home; Bonnie worked as a certified nursing assistant for 46 years.[^care] |
| James L. Fackler | Orleans County dispatcher and farmer.[^dispatch] |
| John Philip Fackler Sr., John Philip Fackler Jr. and Leonard Fackler | Cigar-making and agricultural work. The J. & L. Fackler listing remains an ownership question.[^fackler] |
| Clark Allis and Thomas Wells Allis | Clark's fruit-growing and association work; Thomas's farming memoir and reported service as a justice of the peace.[^allis] |
| John Francis Panek | Thirty years at Kodak and development of Panek Farms.[^panek] |
| Abijah Lewis, Arthur and Ivan Barry, John M. Doyle and David G. Pratt | Carpentry in census and obituary evidence.[^work] |

### Military service

| Relative | What the records establish |
| --- | --- |
| Roger L. Misso | Marine Corps, 1959-1963.[^roger] |
| George N., Daniel Ganson and Wesley Alpheus Aber | Civil War service in official publications. Their proposed connection to Jeanette Aber remains unproved.[^aber] |
| Wesley Fillmore Barry | Company A, 8th New York Artillery, then Company K, 10th Infantry. The final register places his June 30, 1865 muster-out at Munson's Hill, Virginia; the separate July 3 discharge report remains unresolved.[^barry] |
| Walter M. Lewis | Private, 1st New York Artillery, Battery K then H, September 1864 to May 1865.[^lewis] |
| Earl James Doyle | Army PFC in World War II. Guarding German POWs near New York City remains family-reported.[^doyle] |
| John Francis Panek | Two years in the Army, according to his obituary.[^panek] |
| Otto Misso and Joseph Piazza Sr. | Otto's obituary reports World War II service; Joseph's spouse's obituary identifies him as a veteran. Their units remain unknown.[^other-service] |

The [service study](studies/work-and-service/README.md) retains every military observation, including unconfirmed candidates. The assignment review distinguishes an individual's documented presence from the movements of a whole unit.[^assignments]

## Places and journeys

[![Historical places and movements](https://raw.githubusercontent.com/emmeowzing/kinship/master/studies/world-map/world-map.png)](studies/world-map/README.md)

The world map brings together **40 reviewed places**. Birthplaces, residences, property and document origins remain distinct. A line represents a sourced movement, not a journey inferred between two dates.[^places]

[Travel and migration](studies/travel/README.md) preserves passenger candidates and census-reported arrival years. The arrival search covers U.S. and Canadian ports, land borders and possible returns, with its actual search limits recorded.[^travel]

[![Travel and migration evidence](https://raw.githubusercontent.com/emmeowzing/kinship/master/studies/travel/travel.png)](studies/travel/README.md)

## Current relatives

The descendant register includes Emma's sisters Lindsey, Serena and Jillian Doyle, confirmed cousins, both parents' named siblings, and wider families identified in the cited notices. Some first-name-only relatives remain unresolved identities.[^relatives]

[The complete relationship chart](studies/current-relatives/README.md) keeps 326 relationship or unlinked-person rows. [The household hierarchy](studies/households/README.md) follows children into their later households while preserving each parent's stated role. Later spouses remain in the archive; their separate families need an independent blood connection before expansion.[^scope]

## Research in progress

| Branch or record | Next evidence needed |
| --- | --- |
| Italian origins | Original records connecting John Misso and Antina Paolini to their towns and parents. Passenger and civil-record namesakes remain separate. |
| German and Canadian links | A locality and family bridge for the Fackler and Dayworker candidates. |
| English ancestry | Parish and civil records for the Blissett, Collier and Talbot leads, including the Wroughton coverage gap. |
| Business, land and service | Historical ownership filings, deed images and individual service files behind the retained indexes and summaries. |

The country-by-country review and question journal retain those gaps. Official record routes include all 50 U.S. state business registries, Canada and the referenced European countries; a cataloged repository is still a route to research, not a completed search.[^open]

[Every person's research status](pkg/kinship-data/src/kinship_data/research/README.md) | [All studies](studies/README.md) | [County land-record inventory](studies/land-records/README.md) | [Source register](pkg/kinship-data/src/kinship_data/sources/README.md)

## Contribute

Use Python 3.13 and Poetry. On macOS, `brew bundle` supplies native prerequisites. From this checkout:

```sh
poetry sync
npm ci --prefix .config/diagrams
npm ci --prefix web --ignore-scripts
poetry run pre-commit install
poetry run kinship --root . inventory
poetry run kinship-study all
poetry run pytest
```

The [research guide](docs/research.md) covers reviewed data changes; [study settings](docs/studies.md) explain generation lenience. The [development guide](docs/development.md) covers the shared local/CI checks; [release setup](docs/releases.md) explains signed tags, artifact verification and repository-scoped keys. Python architecture, schema contracts and validation evidence live in the documentation.[^methods]

## Sources and methods

Source notes below link the retained evidence and its limitations. An occupation does not establish ownership, a draft card does not establish service, and mention in a relative's obituary is not a person's own obituary. Current contact details and sensitive living-person history remain outside this archive.

[^tree]: [Relationship statements](studies/kinship-network/statements.md), [coverage](studies/kinship-network/coverage.json) and [layout method](docs/studies.md#family-views).
[^history]: [Event-history provenance](studies/event-history/receipt.json) and [lifetime coverage](studies/lifetimes/coverage.json).
[^work]: [Every work and service observation](studies/work-and-service/README.md), [source register](pkg/kinship-data/src/kinship_data/research/work.json) and [research review](pkg/kinship-data/src/kinship_data/research/work-and-service.md).
[^roger]: Roger's obituary, [S03](https://www.mitchellfamilyfuneralhomes.com/obituaries/roger-misso).
[^care]: Janet's and Bonnie's obituaries, [S38](https://www.mitchellfamilyfuneralhomes.com/obituaries/janet-wooldridge), [S09](https://www.newcomerrochester.com/obituaries/bonnie-stremich).
[^dispatch]: James's obituary, [S10](https://www.mitchellfamilyfuneralhomes.com/obituaries/james-fackler).
[^fackler]: Census and business evidence, [S47](https://orleans.nygenweb.net/census/al1892f.htm), [S49](https://orleans.nygenweb.net/census/al1900f.htm), [S34](https://upload.wikimedia.org/wikipedia/commons/3/3f/United_States_directory_of_cigar_manufacturers%2C_leaf_tobacco_importers%2C_packers_and_dealers_%28IA_unitedstatesdire00krou%29.pdf#page=83), [S54](https://www.libraryweb.org/businessdir/images/1875/1875_Rochester_city_and_Monroe_County_business_directory.pdf#page=76); [identity and ownership assessment](pkg/kinship-data/src/kinship_data/research/fackler-evidence.md).
[^allis]: Thomas's memoir and Clark's reported work, [S27](https://archive.org/details/pioneerhistory00thom/page/n165/mode/1up), [S43](https://genoahistorical.org/wp-content/uploads/2022/12/Genoa-NY-Tribune-March-8-1912.pdf#page=5), [S44](https://orleanshub.com/in-1912-albion-hosted-state-wide-fruit-growers-convention-attended-by-1000-plus/).
[^panek]: John's obituary, [S88](https://www.mitchellfamilyfuneralhomes.com/obituaries/john-panek).
[^aber]: Official military publications, [S80](https://museum.dmna.ny.gov/application/files/1815/5492/2674/4th_Annual_Report_BMS_1867_p360_684.pdf#page=127), [S81](https://museum.dmna.ny.gov/application/files/1916/1711/4346/1stArtCW_Roster.pdf#page=3).
[^barry]: Official service entries, [S89](https://museum.dmna.ny.gov/application/files/1815/5492/2674/4th_Annual_Report_BMS_1867_p360_684.pdf#page=128), [S91](https://dmna.ny.gov/historic/reghist/civil/rosters/Artillery/8thArtCW_Roster.pdf#page=21), [S115](https://museum.dmna.ny.gov/application/files/5515/5059/0950/10th_Infantry_CW_Roster.pdf#page=11); [retained roster page](pkg/kinship-data/src/kinship_data/sources/ny-tenth-infantry-barry.png).
[^lewis]: Individual service evidence, [S90](https://museum.dmna.ny.gov/application/files/1815/5492/2674/4th_Annual_Report_BMS_1867_p360_684.pdf#page=137), [S92](https://museum.dmna.ny.gov/application/files/1916/1711/4346/1stArtCW_Roster.pdf#page=249).
[^doyle]: VA-derived burial listing and separately recorded family recollection, [S07](https://interment.net/data/us/ny/orleans/mount-albion/index.htm), [S93](https://github.com/emmeowzing/kinship/blob/research/kinship-records-and-readability/pkg/kinship-data/src/kinship_data/research/work-and-service.md#earl-doyles-record-and-family-recollection).
[^other-service]: Otto's obituary and Anna Piazza's obituary, [S45](https://www.nyshistoricnewspapers.org/?a=d&d=jnr19740829-01.1.3), [S04](https://www.dignitymemorial.com/obituaries/manahawkin-nj/anna-piazza-9893419).
[^assignments]: [Individual assignments and unit context](pkg/kinship-data/src/kinship_data/research/service-assignments.md), with unresolved dates and postings.
[^places]: [Geographic observations](pkg/kinship-data/src/kinship_data/research/geography/locations.json) and [coordinate provenance](pkg/kinship-data/src/kinship_data/research/geography/coordinate-rows.json).
[^travel]: [Crossing evidence](pkg/kinship-data/src/kinship_data/research/travel.json) and [port coverage](pkg/kinship-data/src/kinship_data/research/immigration.md).
[^relatives]: [Descendant register and supporting notices](pkg/kinship-data/src/kinship_data/research/current-relatives.md).
[^scope]: [Scope decisions](pkg/kinship-data/src/kinship_data/research/scope.md).
[^open]: [International findings](pkg/kinship-data/src/kinship_data/research/international-records.md), [official repository catalog](pkg/kinship-data/src/kinship_data/research/repositories.md) and [questionnaire](docs/questions.md).
[^methods]: [Architecture](docs/architecture.md), [data contracts](docs/contracts.md), [reviewed checks](docs/review.md) and [agent entrypoint](SKILL.md).
