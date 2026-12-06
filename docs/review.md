# Repository review

Observed December 5-6, 2026. This records the checks actually performed and remaining
work. It does not certify complete research, full standards compliance or a verified release.

## Verified locally

- The active research inventory contains 283 independent identities. The five
  excluded later-remarriage-only stepfamily records remain in repository history;
  the spouse and unallocated grandchildren retain their stated scope.
- Twenty subjects have matched personal obituary/death-notice citations.
  Candidate locators, absent matches and unsearched scopes remain distinct.
- Two hundred twenty-three tests pass, covering existing research boundaries plus generation
  constraints, preserved parent ownership, disconnected identities, geographic
  evidence roles, restricted subjects, duplicate births and archive containers.
  New checks cover conflicting lifetime ranges, reviewed concurrent updates and
  the questionnaire's evidence, history, scope and completion contracts.
- Fifteen generated JSON schemas validate 283 identities, 263 relationship
  claims, 23 household connectors and 69 lineage links. Five legacy claims lack
  citation IDs; this remains explicit. The complete directed GraphML retains
  all 378 source edges, including repeated claims and memberships.
- The ancestry plot retains 57 identities with name-only current anchors. The
  complete plot retains all 283 active identities. Both run top-down and use the
  original Matplotlib evidence palette and person cards. SVG retains the complete
  geometry; PNG resolution adapts to the existing 70-million-pixel memory budget.
- Partner junctions now sit between adjacent spouse cards; the full and ancestral
  views pass adjacency, node overlap and chronological-order checks.
- Row lenience is configurable from zero through four. The current chronology
  retains 25-year bands and explicit undated placement; each coverage receipt
  records the current display-row counts. The layout preserves all people, claims
  and 14-point card labels. Current bounds are retained in each coverage receipt;
  they do not establish optimal crossings.
  Property tests check row bounds, ordering, input preservation and deterministic
  allocation; partner chains remain indivisible. Household and travel card space
  is measured before routing, and the final text-fit checks pass.
- Pair captions occur once per junction; current counts are retained in the
  coverage receipts. Shared stems preserve lower connections. Ann Hile's and Walter Lewis's branches use one stem while
  retaining their distinct parent households. Regressions preserve branch ownership,
  source keys, household-only evidence and ambiguous multiple-partner assignments.
- The root and study READMEs lead with family findings and figures, with source
  footnotes and maintenance details below. Every footnote has exactly one
  definition and all local citation targets pass link validation. The Fackler
  overview now reflects the retained transcription-supported parental bridge.
- The complete Mermaid page retains all 283 people and all 378 source edges.
  Its linked register covers every person; the recursive directory covers all
  56 recorded ancestor identities. The pinned local Mermaid render passes.
- Python modules are grouped recursively by domain, storage, graph, research,
  analysis, presentation, validation and CLI responsibility. Questionnaire
  models, persistence, workflow and command composition have separate owners.
- Households, relationships and lifetimes each render on one complete plot.
  The coverage receipts retain the current panel, continuation and relationship
  counts. Repeated cards explicitly refer to the same independent person.
- The lifetime view includes the new candidates and their qualified dates. It
  retains every identity, including incomplete and undated lifespans, with 130
  within the approved name-only scope. Conflicting years remain ranges.
- The earlier 54-ancestor cohort has military-review dispositions. New provisional
  ancestors retain pending military questions. Fifty named
  historical identities received bounded searches; official Barry and Lewis
  service records, Earl's burial listing and Roger's obituary remain distinct
  evidence classes. Earl's unit and POW-duty recollection remain unresolved.
- The questionnaire retains 84 common questions plus 22 person-specific questions and
  append-only progress. Integrity validation passes; the separate full research
  completion gate remains incomplete, including responses reopened by changed
  person-context fingerprints. No historical answer is inferred from that gate.
- The initial political pass recorded both questions for its 269-person cohort.
  Its 144 bounded search/inspection receipts covered 132 historical identities.
  The [political and organization review](../pkg/kinship-data/src/kinship_data/research/political-and-organization-review.md)
  retains those findings and the later scope corrections. New candidates have
  pending political questions; no current whole-family completion is claimed.
- The [provisional-branch review](../pkg/kinship-data/src/kinship_data/research/provisional-branches.md)
  registers 14 independent candidates, 22 qualified relationships, four sources,
  five bounded source-review receipts and 13 timeline observations. The shared
  questionnaire now explicitly follows uncertain branches; it keeps candidate
  facts separate from the earlier proposed connection. Frances's unnamed historical
  father is open for research, while actual living-person restrictions remain.
- Administrative revisit proposals preserve only unchanged restrictions or
  untouched pending rows. Tests reject changed questions, evidence and removed
  restrictions, preserve manual findings and require a separate explicit write.
  Twenty-five additional question-specific findings retain the new military,
  Canadian candidate and Blissett/Collier research; unresolved findings stay partial.
- Receipt batches now validate every row before appending the first. A regression
  confirms that a later invalid subject leaves the existing journal unchanged and
  that corrected retries do not duplicate receipts. This does not promise an
  all-or-nothing transaction for storage failures during the subsequent appends.
- The question package exclusively owns the active catalog. The data package
  retains response history and immutable earlier question definitions.
- The repository catalog covers all 50 U.S. states, Canadian federal and all 13
  subdivision registries, and referenced European countries. Its 104 sources and
  47 locality routes distinguish discovery from actual person-level searches.
- The work register retains 62 observations, with supported civilian work for
  30 people and affirmative military-service evidence for eleven. Candidate identities
  and general unit itineraries are not promoted into personal work or postings.
- Archive acquisition and scanning accept files through 5 GiB with bounded reads;
  search JSON retains its smaller limit. Sparse-file and interrupted-write tests
  exercise size enforcement without downloading a multi-gigabyte archive.
- The world map covers 40 places, 247 observations and 15 explicit movements for
  95 historical identities. Coverage receipts classify every active person.
  Physical presence, property, document origin and candidate identity remain
  distinct. The press/property figure contains 23 retained dated records.
- The merged event history retains 792 observations: 558 dated and 234 unplaced.
  These are source observations, not unique life events. Affected studies were regenerated.
- Node bounds, top-down generation order, text fit, plot-specific label collision,
  source checksums, local links and complete inventory checks passed. No new
  visual inspection is claimed. Hosted results below apply only to their named revisions.
- A reconstructed card extended 0.3356 points beyond the layout engine's reported
  drawing box. The export now encloses both reported geometry and actual card
  rectangles, with stroke clearance, while retaining overlap and ordering checks.
  Eight focused regressions cover that counterexample, input preservation,
  translation and malformed geometry. The receipt retains both bounds. Graphviz
  defines [drawing bounds in points](https://graphviz.org/docs/attrs/bb/) and
  [node widths in inches](https://graphviz.org/docs/attrs/width/).
- Core modules pass strict mypy and documentation checks. All Python files pass
  the configured Ruff lint and format checks. The twenty-two repository hooks are
  run against the final candidate before publication.
- All three local distributions build as wheels and source archives. New schemas and
  pinned geographic assets are included; tests and caches are excluded.
- The parallel test command retains raw coverage and machine-readable reports.
  Measured line-and-branch coverage remains in the retained report; no unsupported
  coverage threshold or hosted badge is claimed.
- A common Markdown parser maintains shallow contents in all 112 READMEs and
  is shared by their generators. Markdown math and JavaScript checks pass.
- Local event replay covers declared branch, tag, pull-request and manual routes.
  Release tests reject incomplete or altered payloads, mismatched identities,
  untrusted keys, mutable releases and interrupted signing setup without recovery.
  Substituted signature tests do not establish real cryptographic verification.
- Repository metadata and approved protection settings were read back from GitHub:
  required CI, signed commits, resolved conversations, no force pushes or branch
  deletion, automated security fixes, and immutable future releases.

## Observed hosted checks

The approved monitoring completed successfully for both the
[tooling run at `550b6ed`](https://github.com/emmeowzing/kinship/actions/runs/47663261075)
and the [research run at `8a074fa`](https://github.com/emmeowzing/kinship/actions/runs/47669970586).
These successful source pipelines do not establish a signed artifact release or
validate later unpushed changes.

## Remaining work

| Priority | Gap | Next action |
| --- | --- | --- |
| High | Most subjects still lack a verified personal obituary. | Continue the archive title/date searches and inspect original pages; use the retained receipts to avoid repeating completed scopes. |
| High | General web results and OCR do not establish identities. | Match names, dates, relatives and localities before adding accepted events or relationships. |
| Medium | Complete source-intent graph custody and the full standards review remain unfinished. | Establish the approved project graph client, retain inspected source bindings, and finish the outstanding review coverage. |
| Medium | Strict typing and complete function contracts cover new research modules, not every legacy renderer. | Extend checks as each legacy module is maintained, preserving rendering behavior. |
| Medium | Signed release automation and repository signing secrets are configured, but the artifact release is unverified. | Exercise the next authorized release and verify the published attachment set; the existing tag remains unchanged. |
| Low | Existing visualization dependencies have pending upgrade proposals. | Review compatible upstream versions and regenerate figures with the pinned updated environment. |

All three local distributions were rebuilt as wheels and source archives. The installed
wheels validate all 283 identities, 263 relationship claims and fifteen archive schemas
outside the checkout. The shared builder stages each package and uses its native
build backend; contents checks exclude tests and caches. Tagged builds additionally
require immutable clean source and a trusted signed tag. Registry publishing is not
configured; GitHub release automation is implemented but has not been exercised.
The archive uses public citations and short paraphrases. Selected original page images are retained with citations and checksums;
working downloads remain outside the repository. Living-person profiles retain
the existing name/relationship limits. The Italian birth-image download remains
blocked by its archive; its original viewer and partial translation are linked.

## Interactive website validation

The React and Plotly exporter retains all 283 independent people, 378 source
statements and the maintained documents. It strips restricted life details at the
browser-data boundary and keeps original sources linked to the exported revision.
The production build, generated TypeScript contract, lint and seven navigation and
label-layout checks pass. Four real Chrome checks exercise desktop and mobile
search, independent namesakes, citations, library navigation, zoom controls and
desktop wheel zoom. Both viewport screenshots were inspected; map labels retain
margin space, and the mobile controls and document access remain available.

The archive link checker now inventories maintained Git files, including untracked
source documents, instead of traversing ignored browser exports and dependencies.
Its regression preserves source-file coverage before and after staging. The full
Python suite contains 237 tests. The existing CommonMark parser now checks links
without misreading angle-bracket URLs, parentheses or code examples. Pages
deployment is restricted to a successful
primary-branch CI run and its tested artifact; local checks alone do not establish
that the custom domain is serving the new build.

The reviewed [deployment work graph](work-graph.md) is generated from
`.config/work-graph.json` with the public typed work-graph exporter. Its current
input and Markdown were checked together. This repository does not yet install
that exporter in CI; automatic work-graph freshness remains a tooling adoption
gap. The separate source-intent graph client also remains unavailable.

## Burial research and navigation follow-up

The December 6 burial pass records 75 cemetery locations or qualified leads,
including 46 printed plot references. Another 78 eligible identities remain
unresolved, and 130 retain the approved name-and-relationship restriction.
Transcriptions, reported interments, four planned burials and one candidate
location retain their distinct evidence status. No exact grave coordinates are
claimed. All current identities received a current burial-question disposition;
the broader research completion gate remains incomplete.

The merged event history now contains 867 observations: 559 dated and 308
unplaced. Archive contracts, generated history, navigation and research output
freshness checks pass after regeneration. All 23 repository hooks pass, including
the full Python suite and synthetic GitHub event replay. The production website
build and 12 real Chrome tests pass across desktop and mobile. These exercise
shareable detail tabs, tree controls, exact timeline observations, browser
history, reloads and scrolling. Household midpoint and adjacency regressions
preserve source identities and relationships. No new plot inspection is claimed.

Release-signing setup completed on December 6 after explicit authorization. The
helper generated and verified the repository's dedicated encrypted key pair,
projected both signing secrets through standard input, and configured the public
key fingerprint. The two secret names and trust fingerprint were read back from
GitHub. The first artifact release remains unverified until the tag pipeline
builds, signs and checks its published outputs.
