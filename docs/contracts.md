# Person and relationship contracts

The attrs declarations are the source of truth for person identities, research
profiles, life records and relationships. cattrs converts JSON into those records.
Generated JSON Schema checks structure before conversion; semantic validation then
checks identity coverage, references, sources and the relevant graph invariants.

From the repository root with the locked Python 3.13 environment installed:

```sh
poetry run kinship --root . contracts check
poetry run kinship --root . contracts schema --name person-record
poetry run kinship --root . contracts schema --name relationship
poetry run kinship --root . contracts export > .cache/kinship-contract.json
```

These commands read local records only. They require no credentials or network
access. JSON goes to stdout; INFO audit logs go to stderr. The root `--debug`
option enables diagnostic logs. `contracts check` also requires the shipped schema
files to match their current model definitions.

## Model ownership

| Model | Responsibility |
| --- | --- |
| `Person` | Stable ID, display name, branch, optional profile folder and identity evidence status. |
| `Profile` | Aliases, historical search locations, search permission, summary, citations, obituary assessments and next records. |
| `LifeEvent` / `Lifespan` | Original event wording, date precision, supporting sources, related people and bounded lifespan observations. |
| `PersonRecord` | One person's identity, research profile, ordered events and existing lifespan summary. |
| `Relationship` | Two person IDs, controlled relationship kind, evidence status, citations, original wording, qualification and optional date expression. |
| `Household` | A layout connector and its independently identified members. It is never a person. |
| `LineageLink` | An existing ancestry-layout edge from a person or household to one identified child. |
| `RelationshipClaim` | A relationship and the exact archive input selector from which it was loaded. |
| `ArchiveContract` | Complete normalized export with one record per identity, all households, lineage links and relationship claims. |

The domain records are grouped into [people and profiles](../pkg/kinship/src/kinship/domain/people.py),
[relationships](../pkg/kinship/src/kinship/domain/relationships.py) and
[life events](../pkg/kinship/src/kinship/domain/events.py).
[layout.py](../pkg/kinship/src/kinship/domain/layout.py) describes the existing directory,
household and candidate-cluster input formats.
[topology.py](../pkg/kinship/src/kinship/graph/topology.py) compiles those sources without
turning folder ownership into genealogy.

People retain independent IDs even when they share a profile directory. A
possible-same-person claim does not merge either identity. Names may repeat;
IDs may not. A branch label is an organizational choice, not evidence of descent.

## Relationship meaning and direction

`a` is the subject and `b` is the object. Asymmetric names put their first role
on `a`: `parent-child` points from parent to child, `guardian-ward` from guardian
to ward, and `grandparent-grandchild` from grandparent to grandchild. The inverse
`niece-nephew-aunt-uncle` kind preserves a source stated in that direction.
For symmetric kinds such as sibling or spouse, the original endpoint order is
still retained. A navigation view may be undirected without changing the claim.

| Category | Supported kinds |
| --- | --- |
| Parentage and care | `parent-child`, `biological-parent-child`, `adoptive-parent-child`, `foster-parent-child`, `step-parent-stepchild`, `guardian-ward` |
| Generations | `grandparent-grandchild`, `great-grandparent-great-grandchild`, `listed-grandchild` |
| Collateral family | `sibling`, `half-sibling`, `step-sibling`, `sibling-in-law`, `cousin`, `aunt-uncle-niece-nephew`, `niece-nephew-aunt-uncle` |
| Partnerships | `spouse`, `former-spouse`, `partner`, `former-partner`, `listed-companion` |
| Other recorded associations | `co-resident`, `household-association`, `business-associate`, `possible-same-person` |

`parent-child` deliberately leaves the nature of parentage unspecified. The model
does not impose gender roles, monogamy or a maximum of two parents. Use the more
specific kinds only when the evidence states them. A listed grandchild from a
combined biological/stepfamily list remains `listed-grandchild` until the source
supports a more specific relationship. A companion named in parentheses is not
automatically a spouse.

Each claim independently carries `documented`, `transcription-supported`,
`family-reported` or `unresolved` evidence status. `label` preserves wording such
as "reported father" while `kind` carries the machine-readable meaning. `basis`
can explain uncertainty or competing evidence. `date` preserves a source date
expression; it does not establish an unstated beginning or end of a relationship.

Several claims may connect the same people. A former spouse can also be a business
associate; different sources can disagree. Their claims remain separate in the
contract export. The full network GraphML supports parallel edges; ancestral
drawings remain deliberately narrower views. Historical relationships are never
deleted merely because a later relationship is recorded.

## Structural and semantic checks

The generated schemas forbid unknown object keys, enforce scalar and container
types, enumerate supported evidence and relationship values, and preserve missing
optional values through declared defaults. Names and IDs cannot be empty. cattrs
does not coerce textual permissions, numeric names or booleans into integers.
The codec reports a source field path and constraint without echoing the payload.

Cross-record validation additionally requires:

- Unique person and household IDs, with no ID used for both kinds of entity.
- Known person endpoints for every relationship and two distinct people per claim.
- Exact research-profile coverage and known timeline subjects, related people and sources.
- Complete lifespan coverage when that register exists, with its existing year and endpoint checks.
- Household membership and lineage selectors that refer to their declared owners.
- Archive-relative paths that cannot traverse outside the data owner.
- Unresolved status for possible identity matches.
- No cycle in explicitly classified biological parentage whose status is not unresolved.

The whole family graph may contain cycles. Unspecified, adoptive and step
relationships are not silently treated as biological ancestry. Unresolved claims
stay visible instead of being rejected merely because they disagree with an
established ancestry path.

An input selector identifies where a claim is stored; it is not documentary proof.
The check reports existing claims with no source IDs, and does not invent
citations for them. Schema validity likewise does not establish historical truth.
Living-person search restrictions continue to be checked by the research loader.

## Python use

```python
from kinship.domain.relationships import Relationship
from kinship.storage.schema import Codec
from kinship.storage.serialization import CONVERTER

relation = Codec(Relationship).decode(
    {
        "a": "alex-example",
        "b": "bailey-example",
        "kind": "parent-child",
        "status": "unresolved",
        "sources": ["S01"],
        "label": "reported father",
        "basis": "The original record remains to be inspected.",
    }
)
payload = CONVERTER.unstructure(relation)
```

`Codec` validates an individual record's structure. Use `load_topology` or
`load_contract` for cross-record checks against the owning archive. Frozen attrs
records and tuple fields protect person/profile and relationship collections;
existing life-record lists are newly decoded rather than shared with caller JSON.
Processing does not mutate the inputs.

## Schemas and changes

The package ships thirteen generated schemas, including the
[complete archive schema](../pkg/kinship/src/kinship/validation/schemas/archive.schema.json):
person, person record, research profiles, relationship, timeline events, lifespans,
family layout, network input, research cluster, topology and complete archive.
The small generator supports the annotations used by these models and rejects
unsupported types instead of generating an unconstrained fallback.

After changing model annotations, defaults or field constraints:

```sh
poetry run kinship --root . contracts schema --write
poetry run kinship --root . contracts check
poetry run pytest tests/test_contracts.py tests/test_relationships.py
poetry run pre-commit run --all-files
```

Schema generation requires an explicit source checkout and writes only the owned
schema directory. Generated files are committed with their model changes. The
`archive-contracts` pre-commit check detects stale schemas. No hosted CI execution
is claimed by these local checks.

The reviewed migration accepts the older network labels and five-column research
cluster rows. It retains endpoint order, sources and original wording. Unknown or
ambiguous encodings fail before writes. Preview first, then explicitly apply:

```sh
poetry run kinship --root . contracts migrate
poetry run kinship --root . contracts migrate --apply
```

The operation is idempotent. It validates both proposed inputs and checks for
concurrent changes before using the archive's atomic per-file writer. It is not
a multi-file transaction; after an interrupted write, rerun the preview and apply.
The current archive already uses the normalized format.

Authoritative references: [attrs type annotations](https://www.attrs.org/en/stable/types.html),
[cattrs conversion hooks](https://catt.rs/en/stable/customizing.html), and
[jsonschema validation](https://python-jsonschema.readthedocs.io/en/stable/validate/).

Historical place and document records also use generated contracts. The locations
schema keeps presence, property and document-origin roles separate, and journeys
require explicit source-supported endpoints. See [study generation](studies.md).

### Reviewed sibling ancestry

`studies/sibling-reviews.json` records a cited, reviewer-scoped sibling claim.
Set `shared_parent` to an existing identity when only one side is supported;
omit it only for explicitly verified full siblings. A generic sibling label
or an unnamed half-sibling does not supply a parent, and step/in-law
relationships are excluded. Original parent assertions preserve their wording
and confidence. A supported path can extend across multiple siblings for the
same parent, but the generated edge remains inferred and retains its source and
review selectors. The broad Ancestors setting can follow it; Sourced and the
bloodline highlight do not. Reviews never broaden public profile eligibility.
