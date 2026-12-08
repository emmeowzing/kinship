# One family history

One tall timeline merges every person's recorded events, lifespan observations and travel evidence. Time runs backward from the newest record at the top to the earliest at the bottom.

<!-- toc:start -->
- [Contents](#contents)
- [Read the timeline](#read-the-timeline)
- [Evidence and dates](#evidence-and-dates)
- [Reproduce](#reproduce)
<!-- toc:end -->

## Contents

- [Read the timeline](#read-the-timeline)
- [Evidence and dates](#evidence-and-dates)
- [Reproduce](#reproduce)

## Read the timeline

[Open the full zoomable timeline](family-event-history.svg)

Open the SVG and zoom to follow one life or compare several. Each annotation names its person, original date expression, event, source IDs and qualifications. Names with existing profiles link to them.[^evidence]

The shared calendar scale is linear. Annotations move vertically to avoid collisions, with leader lines connecting them to their calendar positions. Maternal records are green, paternal blue, the subject purple and separate Fackler leads ochre. Names and written evidence status remain visible independently of color.

## Evidence and dates

The chart covers every independently registered person, including unresolved identities and approved name-only profiles. The earliest dated claim is Elijah Allis's compiled birth date, **December 5, 1773**, explicitly retained as provisional. The latest record is in **2026**. The receipt gives the generated person and observation counts.

Every entry from `timelines.json`, every recorded lifespan endpoint and observation year, and every travel observation is retained. A lifespan summary can describe the same occurrence as a detailed timeline entry; these remain separately labelled source observations, not a unique-event count. The full inventory supplies undated profiles for people otherwise missing from those sources.

- Solid dots mark records classified as recorded; hollow dots retain qualified evidence and register summaries.
- Vertical strokes show date precision windows or reported ranges. Approximate dates keep their original `c.` label, without invented error margins.
- `Before` and `By` observations use hollow downward triangles at their latest limits. They do not establish the actual event date.
- A year or month is positioned within its precision window. The original label remains authoritative; the position does not invent a birthday.
- Undated statements and summaries with no single usable date appear in a separate section below the calendar. Their placement makes no chronological claim.

The figure summarizes existing evidence, including conflicting claims and research leads. It does not establish an otherwise unproved family connection or fill gaps in surviving records. No current living-person dates were added.

## Reproduce

From the repository root, using the locked Poetry environment:

```sh
poetry run kinship-study history
poetry run kinship-study history --check
poetry run pytest tests/test_history.py
```

Rendering logs starts and outcomes to stderr. Add `--debug` for diagnostic logging. The renderer validates person coverage and measures annotation collisions and figure bounds before exporting. `--check` verifies input and artifact hashes without rendering.

[^evidence]: [All observations](events.json), [coverage and input hashes](receipt.json) and the [source register](../../pkg/kinship-data/src/kinship_data/sources/README.md).
