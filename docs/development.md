# Development and repository operations

The [React and Plotly website](website.md) uses the same archive and CI gate.
Install its locked tools with `npm ci --prefix web --ignore-scripts` before running
the repository hooks. `poetry run python -m scripts.website --check` exports the
reviewed data and runs frontend contract, type, lint and navigation checks.

Use the Python patch and Poetry version in [the automation manifest](../.config/automation.json)
and the Node version in [.tool-versions](../.tool-versions). The supported Python
minor remains 3.13. On macOS, `brew bundle` installs native prerequisites.
Linux contributors need Graphviz, Git, GnuPG, GitHub CLI, and Cosign in addition
to those language runtimes. Install Chrome or allow the pinned Mermaid package
to download its own Chromium.

## First local check

Run from the repository root:

```sh
poetry sync
npm ci --prefix .config/diagrams
poetry run pre-commit install
poetry run pre-commit run --all-files
```

The hooks run lint, formatting, strict typing, docstring contracts, parallel
tests, source schemas, citations, image checksums, generated document freshness,
Mermaid rendering, Markdown math, README navigation, workflow syntax, and synthetic
GitHub event coverage. The research completion gate is deliberately separate:
unfinished historical questions do not mean the software or archive is invalid.

`poetry run kinship-study contents` regenerates root and nested README navigation.
The check mode reports drift without writing. Its Markdown parser ignores fenced
examples, keeps introductions before the contents, and includes headings through
level three. Generated README owners call the same formatter, so regeneration
does not erase navigation.

## Python package layout

The root Poetry project is a workspace, not a fourth distribution. Run
`poetry sync` from the root to install the three locked local packages:

- `pkg/kinship/src/kinship` owns typed domain records, archive validation,
  research, analysis, compiler passes and presentation. It installs the
  `kinship` and `kinship-study` commands.
- `pkg/kinship-data/src/kinship_data` is the versioned archive. Use
  `importlib.resources` to read installed records. It does not depend on the
  application or the research CLI.
- `pkg/kinship-questions/src/kinship_questions` layers the evidence-review
  workflow and its CLI on top of the core.

Build a single wheel and source archive with
`poetry run python -m build --no-isolation pkg/kinship` (or pass one of the other
package roots). CI builds all three from an exact source
snapshot, validates their distribution metadata with strict Twine checks and
smoke-tests the installed entry points outside the checkout.

## Focused commands

```sh
poetry run python -m scripts.ci events
poetry run python -m scripts.ci test --workers 2
poetry run actionlint
poetry run pip-audit --local --skip-editable
poetry run python -m scripts.ci build --repo emmeowzing/kinship --output .cache/packages-review
poetry run python -m scripts.ci smoke --directory .cache/packages-review
```

Build destinations must be empty. Use a fresh directory for a later review.
The isolated installation downloads the exact pinned runtime dependencies and
checks the installed archive and questionnaire outside the source checkout.
Coverage data, JSON and XML reports are retained under `.cache/coverage/`.
The test runner supplies the same synthetic pull-request event locally and in CI,
with credentials excluded from its child-process environment. Separate event
replay covers branch pushes, version tags and manual checks without publication.
Coverage measures exercised lines and branches; it does not certify complete
genealogical research or the absence of defects.

Every automation command logs starts, material actions and outcomes to stderr.
Add `--debug` before its subcommand for bounded diagnostics. Credentials,
environment values and secret input are never logged, including at debug level.

## GitHub checks

The [CI entry workflow](../.github/workflows/ci.yml) runs on branch pushes, version
tags, supported pull-request activities and manual source checks. Quality,
tests, package builds and dependency security start independently. `CI gate`
requires every result; skipped, failed and cancelled producers cannot satisfy it.
The quality stage omits only the duplicate test hook because the independent
test stage runs the complete suite with four workers and combines raw coverage.

The workflow uses full-commit action pins and Node 24 actions. Node 26 is the
project's explicit tooling runtime; installing it does not alter an action's
own runtime. Python and JavaScript packages use committed locks. Restored Python
environments are keyed by runtime, platform, manifests, lockfile and setup code;
`poetry sync` refreshes current-source metadata even on cache hits. Setup caches
are saved before later checks, with no global cache-warming barrier. Secret
material and authenticated browser profiles are excluded.

The Markdown math parser's nested KaTeX dependency is overridden to the same
current patched KaTeX used by the validator. This fixes
[GHSA-238p-pmpm-9mq7](https://github.com/advisories/GHSA-238p-pmpm-9mq7)
without disabling vulnerability checks. Parser integration tests and the complete
Mermaid check validate the locked combination.

Rendering, tests and builds use public `ubuntu-24.04` x64 runners with four CPUs
and 16 GB RAM. Chromium, Graphviz and the scientific Python stack justify the
full VM. Lightweight security, release and reporting jobs use `ubuntu-slim`,
one x64 CPU and 5 GB RAM, with explicit 15-minute limits. Native Graphviz comes
from the selected Ubuntu distribution's security-maintained packages; logs record
its installed version. Pixel-identical output across operating systems is not
promised. Source-only tests never wait for rendering or publication.

Development run artifacts expire after two days. GitHub release attachments are
the authoritative tagged outputs and remain indefinitely, including prereleases.
Transient workflow staging copies are not the authoritative release store.

## Repository settings

[settings.yml](../.github/settings.yml) uses the Repository Settings App format.
The project helper applies the same declared values through `gh` without installing
an app or requiring a permanent administrative token in CI:

```sh
poetry run python -m scripts.ci settings --repo emmeowzing/kinship
poetry run python -m scripts.ci settings --repo emmeowzing/kinship --apply
```

The first command is a read-only plan. The second requires repository administration
and applies metadata, topics, vulnerability alerts, automated security fixes, and
protection for the existing `master` branch. It requires the `CI gate`, signed
commits and resolved conversations; force pushes and branch deletion are disabled.
Zero mandatory approving reviews keeps a sole maintainer able to merge their own
reviewed PR, while CODEOWNERS still identifies the review contact. Existing merge
methods, projects and wiki settings are retained.

Immutable releases are enabled through GitHub's supported API and read back before
the command succeeds. This affects future releases; it does not retrofit prior
tags or replace existing release attachments. No repository visibility change,
registry publication or new paid service is part of setup.

## Authoritative contracts

- [Reusable workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows)
- [Runner resources](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
- [Repository Settings configuration](https://github.com/repository-settings/app/blob/master/docs/configuration.md)
- [GitHub CLI](https://cli.github.com/manual/): used for native release, secret and settings operations. Official Octokit SDKs were considered; this repository already requires `gh` and does not need an additional service client.
- [Release and key setup](releases.md)
