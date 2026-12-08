"""Render sourced and explicitly qualified life-event tables in every person README."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from kinship.presentation.documents.contents import with_contents
from kinship.storage.paths import data_root, repository_root


def main(root: Path | None = None, debug: bool = False) -> int:
    """
    Run timelines in an explicitly located source workspace.

    Args:
        root (Path | None): Workspace directory, defaulting to the current directory.
        debug (bool): Whether to emit diagnostic logs on stderr.

    Returns:
        int: Zero after writing or validating the requested archive output.
    """
    root = data_root(repository_root(root))
    data = json.loads((root / "family.json").read_text())
    events = json.loads((root / "timelines.json").read_text())
    overrides = json.loads((root / "studies/network-overrides.json").read_text())
    srcs = {s[0]: s[1] for s in re.findall(r"^\| (S\d+) \| \[[^\]]+\]\(([^)]+)\)", (root / "sources/README.md").read_text(), re.M)}
    people = {n["id"]: n for b in data["branches"] for n in b["people"]}
    person_paths = {k: Path(v["folder"]) / "README.md" for k, v in people.items()}
    labels = {k: v["label"] for k, v in people.items()}
    for k, values in overrides["couples"].items():
        for id, label in values:
            person_paths[id] = person_paths[k]
            labels[id] = label

    def build(relpath, ids):
        src = root / relpath
        txt = src.read_text()
        start = "\n<!-- LIFE_TIMELINES_START -->"
        end = "<!-- LIFE_TIMELINES_END -->\n"
        if start in txt:
            ix = txt.index(start)
            txt = txt[:ix] + "\n" + txt[txt.index(end, ix) + len(end) :]
        mark = "\n<!-- Generated navigation follows -->"
        main, sep, nav = txt.partition(mark)
        lines = [
            "## Life timeline",
            "",
            r"\* = approximate, family-reported, disputed or inferred. The evidence column explains the reason. An empty period does not imply nothing happened.",
            "",
        ]
        for id in ids:
            series = events.get(id)
            assert series, (id, "missing timeline")
            lines += [f"### {labels[id]}", "", "| Date | Event | Evidence and related lives |", "| --- | --- | --- |"]
            for a in series:
                if a.get("context_for"):
                    continue
                date = a["date"]
                if a["status"] != "recorded":
                    date += r" \*"
                sources = ", ".join(f"[{s}]({srcs[s]})" for s in a.get("sources", []))
                related = []
                for target in a.get("related", []):
                    if target in person_paths and person_paths[target] != relpath:
                        where = os.path.relpath(root / person_paths[target], src.parent)
                        related.append(f"[{labels[target]}]({where})")
                note = "; ".join(v for v in [sources, a.get("basis"), ", ".join(related)] if v)
                lines.append(f"| {date} | {a['event']} | {note} |")
            lines.append("")
        src.write_text(with_contents(main.rstrip() + "\n" + start + "\n" + "\n".join(lines) + end + (sep + nav if sep else "")))

    for k, path in {k: person_paths[k] for k in people}.items():
        build(path, [i for i, _ in overrides["couples"][k]] if k in overrides["couples"] else [k])
    print(f"{len(events)} individual timelines rendered in {len(people)} folders")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
