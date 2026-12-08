"""
Render every person's recorded history along one linear calendar spine.

The SVG is the full-resolution reading copy. The JSON export preserves
input locations, precision and the coverage receipt.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import os

import matplotlib.pyplot as plt
from attrs import define
from cattrs import unstructure

from kinship.analysis.history import HistoryEvent, load_history, pack_labels
from kinship.presentation.labels import check_labels, save_figure
from kinship.research.inventory import inventory
from kinship.storage.paths import data_root, repository_root

LOGGER = logging.getLogger("kinship.analysis.history")
BACKGROUND = "#F7F9FC"
INK = "#183049"
MUTED = "#41546A"
COLORS = {"maternal-misso-paolini": "#227D6A", "paternal-doyle": "#4668A2", "both": "#665987", "fackler-leads": "#986623"}
ARTIFACTS = ("family-event-history.svg", "events.json")
INPUTS = (
    "pkg/kinship/src/kinship/storage/paths.py",
    "pkg/kinship/src/kinship/domain/types.py",
    "pkg/kinship/src/kinship/domain/people.py",
    "pkg/kinship/src/kinship/domain/relationships.py",
    "pkg/kinship/src/kinship/domain/events.py",
    "pkg/kinship/src/kinship/domain/layout.py",
    "pkg/kinship/src/kinship/graph/topology.py",
    "pkg/kinship/src/kinship/storage/schema.py",
    "pkg/kinship/src/kinship/storage/serialization.py",
    "pkg/kinship/src/kinship/exceptions.py",
    "pkg/kinship-data/src/kinship_data/family.json",
    "pkg/kinship-data/src/kinship_data/timelines.json",
    "pkg/kinship-data/src/kinship_data/research/people.json",
    "pkg/kinship-data/src/kinship_data/research/travel.json",
    "pkg/kinship-data/src/kinship_data/studies/lifetimes/lifespans.json",
    "pkg/kinship-data/src/kinship_data/studies/network-overrides.json",
    "pkg/kinship-data/src/kinship_data/studies/fackler-leads/relationships.json",
    "pkg/kinship-data/src/kinship_data/sources/README.md",
    "pkg/kinship/src/kinship/analysis/history.py",
    "pkg/kinship/src/kinship/research/models.py",
    "pkg/kinship/src/kinship/storage/json.py",
    "pkg/kinship/src/kinship/research/inventory.py",
    "pkg/kinship/src/kinship/research/journal.py",
    "pkg/kinship/src/kinship/research/search.py",
    "pkg/kinship/src/kinship/research/report.py",
    "pkg/kinship/src/kinship/cli/commands/inventory.py",
    "pkg/kinship/src/kinship/cli/commands/search.py",
    "pkg/kinship/src/kinship/cli/commands/documents.py",
    "pkg/kinship/src/kinship/cli/commands/events.py",
    "pkg/kinship/src/kinship/cli/research.py",
    "pkg/kinship/src/kinship/analysis/travel.py",
    "pkg/kinship/src/kinship/presentation/plots/history.py",
    "pkg/kinship/src/kinship/presentation/labels.py",
)


@define(frozen=True)
class Annotation:
    """
    Store wrapped text and physical space required by one history record.

    Attributes:
        event (HistoryEvent): Source-bound observation.
        heading (str): Original date and full person name.
        body (str): Description, evidence, related people and qualifications.
        height (float): Reserved height in inches, including clearance.
    """

    event: HistoryEvent
    heading: str
    body: str
    height: float


def annotation(event: HistoryEvent, names: dict[str, str]) -> Annotation:
    """
    Wrap every claim without truncating names, evidence or uncertainty.

    Args:
        event (HistoryEvent): One source observation.
        names (dict[str, str]): All known person IDs and display names.

    Returns:
        Annotation: Wrapped text with a conservative physical height.
    """
    record = event.record
    heading = "\n".join(textwrap.wrap(f"{record.date} | {event.person.name}", 70))
    status = record.status + (f"; person/link: {event.person.status}" if event.person.status in {"unresolved", "provisional"} else "")
    paragraphs = [record.event, f"[{status}] Sources: {', '.join(record.sources) or 'approved name/relationship only'}."]
    if record.basis:
        paragraphs.append(record.basis)
    if record.related:
        paragraphs.append("Related: " + "; ".join(names[identifier] for identifier in record.related))
    if event.window.kind in {"before", "by"}:
        paragraphs.append("Open date bound: marker locates the latest limit, not the event date.")
    if event.window.kind == "undated":
        paragraphs.append("Not positioned on the calendar: no single usable event date.")
    body = "\n".join(line for paragraph in paragraphs for line in textwrap.wrap(paragraph, 88))
    height = len(heading.splitlines()) * 0.23 + len(body.splitlines()) * 0.19 + 0.28
    return Annotation(event, heading, body, height)


def render(root: Path) -> dict[str, object]:
    """
    Write a tall SVG, PNG and complete source-bound event export.

    Args:
        root (Path): Existing archive root, used for input and study output.

    Returns:
        dict[str, object]: Coverage and artifact receipt written beside the chart.

    Raises:
        ValueError: Source validation, label bounds or person coverage fails.
    """
    events = load_history(root)
    names = {person.id: person.name for person in inventory(root)}
    if {event.person.id for event in events} != set(names):
        raise ValueError("History omitted an inventory person")
    dated = [annotation(event, names) for event in events if event.window.anchor is not None]
    undated = [annotation(event, names) for event in events if event.window.anchor is None]
    values = [value for event in events for value in (event.window.start, event.window.end) if value is not None]
    first = math.floor(min(values)) if values else 0
    last = math.ceil(max(values)) if values else 1
    if first == last:
        last += 1
    columns = [dated[::2], dated[1::2]]
    history_height = max(12.0, max(sum(item.height for item in column) for column in columns) * 1.12)
    tail_height = max((sum(item.height for item in undated[side::2]) for side in range(2)), default=0)
    top = 2.6
    tail_start = top + history_height + 1.2
    total_height = tail_start + tail_height + 1.2
    destination = root / "studies/event-history"
    destination.mkdir(parents=True, exist_ok=True)
    LOGGER.info("Rendering %d observations for %d people; %d dated, %d unplaced", len(events), len(names), len(dated), len(undated))
    matplotlib.rcParams.update({"svg.hashsalt": "kinship-event-history", "svg.fonttype": "none", "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(17, total_height), dpi=72)
    fig.patch.set_facecolor(BACKGROUND)
    ax.set_facecolor(BACKGROUND)
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    ax.set(xlim=(0, 17), ylim=(total_height, 0))
    ax.axis("off")
    ax.text(0.5, 0.5, "One family history", fontsize=25, weight="bold", color=INK, va="top")
    ax.text(
        0.5,
        0.98,
        "What happened across all recorded lives, tracing time back to the earliest evidence?",
        fontsize=12,
        color=MUTED,
        va="top",
    )
    ax.text(
        0.5,
        1.38,
        f"{len(names)} people | {len(events)} source observations | {first}-{last - 1} | Newest at top, earliest at bottom",
        fontsize=11,
        color=MUTED,
        va="top",
    )
    legend = (
        "Green: maternal | Blue: paternal | Purple: subject | Ochre: unlinked Fackler leads. Names identify every annotation.\n"
        "The central calendar scale is linear. Labels move for reading space; leader lines retain their dated anchors.\n"
        "Hollow markers: qualified evidence. Vertical strokes: date windows. Open bounds retain Before/By wording.\n"
        "Repeated register and timeline entries are retained observations, not a count of unique life events."
    )
    ax.text(0.5, 1.73, legend, fontsize=10, linespacing=1.4, color=MUTED, va="top")

    def ordinate(year: float) -> float:
        return top + (last - year) / (last - first) * history_height

    ax.plot([8.5, 8.5], [top, top + history_height], color=INK, linewidth=1.5)
    for year in range(math.ceil(first / 10) * 10, last + 1, 10):
        y = ordinate(float(year))
        ax.plot([8.3, 8.7], [y, y], color=MUTED, linewidth=0.7)
        ax.text(8.15, y, str(year), fontsize=10, ha="right", va="center", color=MUTED)
    positions: dict[str, dict[str, float | int | None]] = {}

    def draw(item: Annotation, side: int, center: float, anchor: float | None) -> None:
        record = item.event
        color = COLORS.get(record.person.branch, "#986623")
        x = 0.5 if side == 0 else 9.25
        y = center - item.height / 2 + 0.1
        title = ax.text(x, y, item.heading, fontsize=11, weight="bold", color=color, va="top")
        title.set_gid(record.id)
        if record.person.folder:
            title.set_url(os.path.relpath(data_root(root) / record.person.folder / "README.md", destination))
        ax.text(x, y + len(item.heading.splitlines()) * 0.23 + 0.03, item.body, fontsize=10, linespacing=1.25, color=INK, va="top")
        edge = 7.65 if side == 0 else 9.1
        ax.plot([x, x + 7.1], [center + item.height / 2 - 0.05] * 2, color="#DCE5EF", linewidth=0.5)
        if anchor is not None:
            ax.plot([8.5, 8.8 if side else 8.2, edge], [anchor, anchor, center], color=color, alpha=0.55, linewidth=0.6)
            window = record.window
            if window.start is not None and window.end is not None and window.start != window.end:
                ax.plot([8.5, 8.5], [ordinate(window.start), ordinate(window.end)], color=color, linewidth=2.2)
            marker = "v" if window.kind in {"before", "by"} else "o"
            filled = record.record.status == "recorded" and window.kind not in {"before", "by", "approximate"}
            ax.plot(8.5, anchor, marker=marker, markersize=4.0, markerfacecolor=color if filled else BACKGROUND, markeredgecolor=color)
        positions[record.id] = {"column": side, "label_y_inches": center, "anchor_y_inches": anchor}

    for side, column in enumerate(columns):
        anchors = [ordinate(item.event.window.anchor) - top for item in column if item.event.window.anchor is not None]
        centers = pack_labels(anchors, [item.height for item in column], history_height)
        for item, center, anchor in zip(column, centers, anchors, strict=True):
            draw(item, side, top + center, top + anchor)
    ax.text(0.5, tail_start - 0.75, "Undated events and people", fontsize=20, weight="bold", color=INK, va="top")
    ax.text(
        0.5,
        tail_start - 0.35,
        "Kept outside the dated axis. Their order here makes no claim about when they lived or when events occurred.",
        fontsize=11,
        color=MUTED,
        va="top",
    )
    for side in range(2):
        y = tail_start
        for item in undated[side::2]:
            draw(item, side, y + item.height / 2, None)
            y += item.height
    ax.text(
        0.5,
        total_height - 0.5,
        "Evidence: sources/README.md | Input locations, complete wording and date bounds: events.json | No undocumented dates inferred.",
        fontsize=10,
        color=MUTED,
    )
    check_labels(fig)
    save_figure(fig, destination / ARTIFACTS[0], dpi=80)
    plt.close(fig)
    (destination / "events.json").write_text(json.dumps(unstructure(events), ensure_ascii=False, indent=2) + "\n")
    receipt: dict[str, object] = {
        "people": len(names),
        "observations": len(events),
        "dated": len(dated),
        "undated": len(undated),
        "first_year": first,
        "last_year": last - 1,
        "direction": "newest-to-oldest",
        "calendar_scale": "linear; labels displaced with leaders",
        "size_inches": [17, total_height],
        "inputs": {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in INPUTS},
        "artifacts": {
            name: hashlib.sha256((destination / name).read_bytes()).hexdigest()
            for name in ARTIFACTS
        },
        "people_ids": sorted(names),
        "layout": positions,
    }
    (destination / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    LOGGER.info("Wrote SVG, events and receipt; label collision and boundary checks passed")
    return receipt


def main(root: Path | None = None, debug: bool = False, check: bool = False) -> int:
    """
    Render the merged chronology or verify its saved input and output hashes.

    Args:
        root (Path | None): Workspace directory, defaulting to the current directory.
        debug (bool): Whether to emit diagnostic logs on stderr.
        check (bool): Verify existing artifacts without rendering when true.

    Returns:
        int: Zero after rendering or successful freshness verification.
    """
    logging.basicConfig(level=logging.DEBUG if debug else logging.INFO, format="%(levelname)s %(message)s")
    root = repository_root(root)
    if check:
        destination = root / "studies/event-history"
        receipt = json.loads((destination / "receipt.json").read_text())
        if set(receipt["inputs"]) != set(INPUTS):
            raise ValueError("History input coverage changed; regenerate the plot")
        for name, digest in receipt["inputs"].items():
            if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
                raise ValueError(f"History source changed: {name}; regenerate the plot")
        if set(receipt["artifacts"]) != set(ARTIFACTS):
            raise ValueError("History artifact coverage changed; regenerate the plot")
        for name, digest in receipt["artifacts"].items():
            if hashlib.sha256((destination / name).read_bytes()).hexdigest() != digest:
                raise ValueError(f"History artifact changed: {name}; regenerate the plot")
        LOGGER.info("Merged history inputs and artifacts are current")
    else:
        render(root)
    return 0


if __name__ == "__main__":
    main()
