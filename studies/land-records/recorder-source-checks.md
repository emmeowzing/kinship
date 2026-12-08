# Recorder discovery: Massachusetts and Orleans County, New York

Checked December 8, 2026. This is publisher and route metadata, not a count of searched records or property holdings.

## Massachusetts

The [Secretary of the Commonwealth's town locator](https://www.sec.state.ma.us/divisions/registry-of-deeds/locate-by-town.htm) assigns municipalities to offices. The [office directory](https://www.sec.state.ma.us/divisions/registry-of-deeds/district-offices.htm) supplies office links. Use the [MassGIS registry district edition](https://www.mass.gov/info-details/massgis-data-registries-of-deeds-districts) for geometry and stable district codes: MassGIS builds these districts from municipal boundaries using `REGDIST`. There are 21 recorder districts; that is not a count of tested deed portals.

| Municipality | Recorder office in state locator | Why check by municipality |
| --- | --- | --- |
| Orange | Franklin | The state layer explicitly records the January 2019 transfer from the Worcester district. Do not extrapolate current routing to the location of older books. |
| Worcester | Worcester | A county name alone does not select the recorder district. |
| Fitchburg | Worcester North | The two Worcester offices are separate search targets. |
| Cambridge | Middlesex South | Middlesex has separate recorder offices. |
| Chelmsford | Middlesex North | Same county label does not imply the same index. |
| Raynham | Bristol North | Bristol has separate recorder offices. |
| Fall River | Bristol Fall River | The office is not interchangeable with Bristol North or South. |
| New Bedford | Bristol South | Query separately from the other Bristol offices. |

Statewide guidance describes [online Recorded and Registered Land searches](https://www.mass.gov/news/finding-your-property-records). This pass verified the state directory and structural routing only, not each office's search, oldest documents, paid copy rules, or supported bulk access. Retain per-office date coverage and access evidence before promoting any route to an adapter. Do not merge assessment geometry into deed coverage.

## Orleans County, New York (FIPS 36073)

The [county clerk](https://www.orleanscountyny.gov/government/county_clerk/index.php) identifies itself as the recording office for the entire county, including deeds, mortgages, and maps. Its navigation lists both [Online Land Records](https://www.nylandrecords.com/nylr/NylrApp/index.jsp) and a separate [Online Records](https://orleanscountyny-web.tylerhost.net/web/) portal.

- New York Land Records: public landing page and county chooser observed. A rendered Orleans result, indexed date span, document availability, fees and reuse terms were not verified.
- Tyler: county-listed route, not confirmed through this check. Do not infer it is a drop-in replacement or copy date coverage from the other portal.
- Both are manual discovery routes for now. No supported programmatic contract or anonymous bulk download was established. No family-name queries, copy requests or payments were made.

Keep source jurisdiction, county geography, index availability and accessible images as separate fields. The county-wide role is confirmed; online document coverage is not.

### Historical archives (separate from current portals)

The [New York State Archives real-property guide](https://www.archives.nysed.gov/research/res_tools_real_property_pathfinder) identifies county clerks as deed custodians and describes digitized older county deeds and mortgages. [FamilySearch’s statewide land-record collection](https://www.familysearch.org/en/search/collection/2078654) and its [Orleans County browse waypoint](https://www.familysearch.org/en/search/image/index?cc=2078654&owc=M7HG-R6J%3A358135301%3Fcc%3D2078654) provide a historical discovery route separate from the county’s current portals. The [Orleans deed catalog locator](https://www.familysearch.org/search/catalog/235186) is a lead; individual volume holdings, access and returned images were not verified. Record verified index and corresponding deed identifiers together before marking a volume usable.

The Library of Congress [1859 map of Niagara and Orleans counties](https://www.loc.gov/item/2013593264/) can help locate historical places. A map label is not proof of a transfer or of current title.
