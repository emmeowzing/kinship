"""
Lay out complete and ancestral family views with adjacent partner connectors.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import signal
import textwrap
from itertools import combinations
from pathlib import Path

import graphviz
import networkx as nx
from attrs import asdict
from graphviz.backend import CalledProcessError

from kinship.analysis.evidence import ResearchEvidence, research_evidence
from kinship.domain.events import Lifespan
from kinship.graph.chronology import DEFAULT_TIME_BAND_YEARS, chronological_rows
from kinship.graph.hierarchy import ancestor_ids, hierarchy_levels
from kinship.graph.layers import DEFAULT_GENERATION_LENIENCE, layout_layers
from kinship.graph.partnerships import aligned_partner_positions, partner_blocks
from kinship.graph.topology import Topology
from kinship.presentation.labels import NODE_FONT_SIZE, label_dimensions
from kinship.presentation.network.chronological import chronological_projection
from kinship.presentation.network.drawing import _export_original_style
from kinship.presentation.network.geometry import enclosing_bounds
from kinship.presentation.network.partners import connect_partners
from kinship.presentation.network.projection import evidence_graph, presentation_graph
from kinship.presentation.network.research import mark_research_lines, research_graph, research_register
from kinship.presentation.network.routing import couple_stems
from kinship.research.inventory import profiles
from kinship.storage.schema import Codec

__all__ = ["_render_view", "render_complete_kinship", "PALETTE"]


def _layout_json(graph: graphviz.Digraph, *, neato_no_op: int | None = None) -> dict:
    """Retry a native orthogonal router crash without moving pinned positions."""
    try:
        return json.loads(graph.pipe(format="json", neato_no_op=neato_no_op))
    except CalledProcessError as error:
        if error.returncode not in {-signal.SIGABRT, -signal.SIGSEGV}:
            raise
        logging.warning("Orthogonal Graphviz router crashed (%s); retrying with polyline routing", error.returncode)
        graph.attr(splines="polyline")
        return json.loads(graph.pipe(format="json", neato_no_op=neato_no_op))


def _render_view(
    topology: Topology,
    graph: nx.MultiDiGraph,
    destination: Path,
    archive: Path,
    stem: str,
    title: str,
    generation_lenience: int = DEFAULT_GENERATION_LENIENCE,
    layout_mode: str = "chronological",
    time_band_years: int = DEFAULT_TIME_BAND_YEARS,
    lifespans: dict[str, Lifespan] | None = None,
    research: ResearchEvidence | None = None,
) -> dict:
    """Write a source-accounted household chronology or the retained generation view."""
    if layout_mode not in {"chronological", "generations"}:
        raise ValueError("Layout must be chronological or generations")
    chronological = layout_mode == "chronological"
    hierarchy = hierarchy_levels(topology, "tree-proband")
    chronology = None
    projection = None
    if chronological:
        spans = lifespans if lifespans is not None else Codec(dict[str, Lifespan]).read(archive / "studies/lifetimes/lifespans.json")
        projection = chronological_projection(topology, graph, spans)
        display, accounting, blocks = projection.display, projection.accounting, projection.partners
    else:
        display, accounting = presentation_graph(graph)
        blocks = partner_blocks(topology, frozenset(graph))
        connect_partners(display, accounting, blocks)
    if research is not None:
        mark_research_lines(display, research, {key: tuple(row.get("source_path", ())) for key, row in accounting.items()})
    weights = {
        node: 1.0
        if record["node_type"] in {"household", "partnership"}
        else float(4 + max(map(len, textwrap.wrap(record["label"], 25, break_long_words=False, break_on_hyphens=False))))
        for node, record in display.nodes(data=True)
    }
    if projection is not None:
        chronology = chronological_rows(
            {node: anchor.year for node, anchor in projection.anchors.items()},
            projection.dependencies,
            blocks,
            weights,
            generation_lenience,
            time_band_years,
        )
        levels, rows = chronology.levels, chronology.rows
    else:
        levels = {node: hierarchy.levels[node] for node in graph}
        for block in blocks:
            for pair in block.pairs:
                assert levels[pair.left] == levels[pair.right], "Partners must share a display generation"
                levels[pair.connector] = levels[pair.left]
        for node, record in display.nodes(data=True):
            if record["node_type"] == "generation-group":
                levels[node] = levels[record["ancestor"]] + record["delta"]
        rows = layout_layers(levels, blocks, weights, generation_lenience)
    dot = graphviz.Digraph(stem, engine="dot", strict=False)
    dot.attr(
        bgcolor="#F7F9FC",
        rankdir="TB" if chronological else "BT",
        nodesep="0.28",
        ranksep="1.05",
        splines="ortho",
        outputorder="edgesfirst",
        fontname="DejaVu Sans",
        fontsize="22",
        fontcolor="#183049",
        labelloc="t",
        pad="0.45",
        newrank="true",
        dpi="240",
    )
    dot.attr(
        "node",
        shape="box",
        style="rounded,filled",
        fillcolor="white",
        fontname="DejaVu Sans",
        fontsize=str(NODE_FONT_SIZE),
        margin="0.18,0.16",
        penwidth="1.4",
    )
    dot.attr("edge", fontname="DejaVu Sans", fontsize="10", color="#227D6A", fontcolor="#41546A", arrowsize="0.55", penwidth="1.4")
    for node, record in display.nodes(data=True):
        if record["node_type"] in {"household", "partnership"}:
            caption = record.get("relationship_label", "")
            if caption:
                text_width, text_height = label_dimensions(caption)
                dot.node(
                    node,
                    label="",
                    shape="box",
                    style="invis",
                    width=str((text_width + 16) / 72),
                    height=str(2 * (text_height + 12) / 72),
                    tooltip=f"Pair caption: {caption}",
                )
            else:
                dot.node(node, label="", shape="point", width="0.10", color="#778697", tooltip=f"Household layout: {node}")
            continue
        label = "\n".join(
            line
            for paragraph in record["label"].splitlines()
            for line in textwrap.wrap(paragraph, 25, break_long_words=False, break_on_hyphens=False)
        )
        if record["node_type"] == "generation-group":
            label = record["label"]
        if not chronological and node in hierarchy.unplaced:
            label += "\nGeneration unplaced"
        attrs = {
            "label": graphviz.escape(label),
            "color": PALETTE.get(record["branch"], "#986623"),
            "tooltip": f"{node}: {record['status']}",
        }
        if record["status"] in {"unresolved", "family-reported"} or record.get("research_flag"):
            attrs["style"] = "rounded,filled,dashed"
        if record["node_type"] == "generation-group":
            attrs.update(shape="box", style="rounded,dashed")
        if record["folder"]:
            attrs["URL"] = os.path.relpath(archive / record["folder"] / "README.md", destination)
        dot.node(node, **attrs)
    for index, block in enumerate(blocks):
        with dot.subgraph(name=f"cluster_partners_{index}") as cluster:
            cluster.attr(style="invis", margin="0", rank="same")
            for node in block.sequence:
                cluster.node(node)
    for level in sorted(set(rows.values())):
        with dot.subgraph(name=f"display_row_{level}") as rank:
            rank.attr(rank="same")
            for node in sorted(display):
                if rows[node] == level:
                    rank.node(node)
    compact = {
        "grandparent-grandchild": "G",
        "listed-grandchild": "listed G",
        "great-grandparent-great-grandchild": "GG",
        "step-parent-stepchild": "step",
        "spouse": "spouse",
        "former-spouse": "former spouse",
        "partner": "partner",
        "former-partner": "former partner",
        "listed-companion": "named",
        "possible-same-person": "identity?",
        "household-association": "household",
        "niece-nephew-aunt-uncle": "niece-aunt",
        "co-resident": "co-resident",
    }
    edge_styles = {}
    for left, right, key, edge in display.edges(keys=True, data=True):
        kind = edge["kind"]
        uncertain = edge["status"] in {"unresolved", "family-reported"} or edge.get("research_flag")
        color = "#227D6A"
        if kind in {"spouse", "former-spouse", "partner", "former-partner", "listed-companion"}:
            color = "#665987"
        elif kind in {"sibling", "sibling-in-law", "half-sibling", "step-sibling", "cousin"}:
            color = "#4668A2"
        elif edge["layer"] == "membership":
            color = "#778697"
        if uncertain:
            color = "#A87634"
        forward = levels[right] > levels[left]
        ports = {}
        for block in blocks:
            for pair in block.pairs:
                if right == pair.connector and left in {pair.left, pair.right}:
                    ports = {"weight": "1000"}
        attributes = dict(
            id=key,
            xlabel=compact.get(kind, "")
            if not edge.get("pair_arm") and "generation-group" not in {display.nodes[left]["node_type"], display.nodes[right]["node_type"]}
            else "",
            tooltip=edge["details"],
            style="dotted" if kind == "same-person" else "dashed" if uncertain else "solid",
            color=color,
            constraint="true" if forward and not chronological else "false",
            minlen=str(max(1, rows[right] - rows[left])) if forward and not chronological else "0",
            dir="none",
            **ports,
        )
        edge_styles[key] = attributes
        dot.edge(left, right, **attributes)

    # Invisible ordering edges constrain layout only. They are not relationship
    # claims and are excluded from source-edge accounting and the drawn export.
    ordering_edges = []
    representatives = [min(node for node in rows if rows[node] == row) for row in sorted(set(rows.values()))]
    for index, (left, right) in enumerate(zip(representatives, representatives[1:])):
        identity = f"display-row-order-{index}"
        ordering_edges.append(identity)
        dot.edge(left, right, id=identity, style="invis", minlen="1", weight="100", constraint="true")
    for index, block in enumerate(blocks):
        for offset, (left, right) in enumerate(zip(block.sequence, block.sequence[1:])):
            identity = f"partner-order-{index}-{offset}"
            ordering_edges.append(identity)
            dot.edge(left, right, id=identity, style="invis", weight="10000", constraint="true")

    logging.info(
        "Computing %s: %d people, %d source edges, %d drawn lines",
        stem,
        sum(record["node_type"] == "person" for _, record in graph.nodes(data=True)),
        graph.number_of_edges(),
        display.number_of_edges(),
    )
    initial = _layout_json(dot)
    initial_nodes = {item["name"]: item for item in initial["objects"] if "pos" in item}
    positions = {name: (*map(float, item["pos"].split(",")), float(item["width"]) * 72) for name, item in initial_nodes.items()}
    aligned = aligned_partner_positions(positions, blocks)
    # Dot reserves disjoint partner clusters but may put their junction on an
    # outside edge. Arrange each reserved span explicitly, then recompute all
    # connector routes against those final coordinates without moving any row.
    heights = {name: float(item["height"]) * 72 for name, item in initial_nodes.items()}
    routed = couple_stems(display, aligned, heights, blocks)
    routing = graphviz.Digraph(stem, engine="neato", strict=False)
    routing.attr(splines="ortho", outputorder="edgesfirst", notranslate="true")
    routing.attr("edge", fontname="DejaVu Sans", fontsize="10", arrowsize="0.55")
    for name, (x, y, width_pt) in routed.items():
        record = display.nodes[name]
        if record["node_type"] == "drawing-stem":
            owner = record["owner"]
            levels[name], rows[name] = levels[owner], rows[owner]
            routing.node(name, label="", shape="point", width="0.0277778", height="0.0277778", pos=f"{x},{y}!", fixedsize="true")
            continue
        node = initial_nodes[name]
        routing.node(
            name,
            label=node["label"],
            shape=node.get("shape", "box"),
            style=node.get("style", ""),
            pos=f"{x},{y}!",
            width=str(width_pt / 72),
            height=node["height"],
            fixedsize="true",
            fontname="DejaVu Sans",
            fontsize=str(NODE_FONT_SIZE),
            URL=node.get("URL", ""),
        )
    for left, right, key, edge in display.edges(keys=True, data=True):
        attributes = dict(edge_styles.get(key, {"id": key, "xlabel": "", "dir": "none"}))
        if edge.get("owner_caption"):
            prefix = attributes.get("xlabel", "")
            attributes["xlabel"] = f"{prefix}: {edge['owner_caption']}" if prefix else edge["owner_caption"]
        # Reserved caption boxes must not leave gaps between the visible point
        # and its lines. Clipping stays enabled at actual person cards.
        for endpoint, option in ((left, "tailclip"), (right, "headclip")):
            if display.nodes[endpoint]["node_type"] in {"household", "partnership", "drawing-stem"}:
                attributes[option] = "false"
        routing.edge(left, right, **attributes)
    layout = _layout_json(routing, neato_no_op=2)
    nodes = {item["name"]: item for item in layout["objects"] if "pos" in item}
    assert set(nodes) == set(display), "Graphviz omitted a displayed node"
    layout["edges"] = [edge for edge in layout["edges"] if edge.get("id") not in ordering_edges]
    assert len(layout["edges"]) == display.number_of_edges(), "Graphviz dropped a drawn bundle"
    reported_bounds = tuple(map(float, layout["bb"].split(",")))
    bounds = {}
    for name, record in nodes.items():
        x, y = map(float, record["pos"].split(","))
        w, h = float(record["width"]) * 36, float(record["height"]) * 36
        bounds[name] = (x - w, y - h, x + w, y + h)

    # Matplotlib draws the reconstructed cards, which may extend past Graphviz's
    # separately serialized bounding box. Use their union for export and receipts.
    x0, y0, x1, y1 = enclosing_bounds(reported_bounds, bounds.values())
    layout["bb"] = f"{x0},{y0},{x1},{y1}"
    for name, (left, bottom, right, top) in bounds.items():
        assert x0 <= left <= right <= x1 and y0 <= bottom <= top <= y1, (name, bounds[name], (x0, y0, x1, y1))
    for (left, a), (right, b) in combinations(bounds.items(), 2):
        assert not (a[0] < b[2] - 0.1 and b[0] < a[2] - 0.1 and a[1] < b[3] - 0.1 and b[1] < a[3] - 0.1), (left, right)
    for left, right in display.edges():
        if levels[left] < levels[right]:
            if chronological:
                assert bounds[left][1] > bounds[right][3], (left, right, "chronological row order")
            else:
                assert bounds[left][3] < bounds[right][1], (left, right, "generation order")
    for block in blocks:
        row = [tuple(map(float, nodes[node]["pos"].split(","))) for node in block.sequence]
        assert max(y for _, y in row) - min(y for _, y in row) < 0.1, (block.sequence, "partner row")
        assert all(left[0] < right[0] for left, right in zip(row, row[1:])) or all(
            left[0] > right[0] for left, right in zip(row, row[1:])
        ), (block.sequence, row, "partner order")
        for pair in block.pairs:
            left_x, right_x = sorted(float(nodes[person]["pos"].split(",")[0]) for person in (pair.left, pair.right))
            y = float(nodes[pair.left]["pos"].split(",")[1])
            assert not any(
                record["node_type"] == "person"
                and name not in {pair.left, pair.right}
                and left_x < float(nodes[name]["pos"].split(",")[0]) < right_x
                and abs(float(nodes[name]["pos"].split(",")[1]) - y) < 0.1
                for name, record in display.nodes(data=True)
            ), (pair.left, pair.right, "intervening person")

    (destination / f"{stem}.dot").write_text(routing.source)
    raster_dpi = _export_original_style(
        layout,
        display,
        destination,
        stem,
        title,
        chronological=chronological,
        time_band_years=time_band_years,
        research=research is not None,
    )
    nx.write_graphml(graph, destination / f"{stem}.graphml")
    receipt = {
        "people": [node for node, record in graph.nodes(data=True) if record["node_type"] == "person"],
        "households": [node for node, record in graph.nodes(data=True) if record["node_type"] == "household"],
        "claims": [key for _, _, key, edge in graph.edges(keys=True, data=True) if edge["layer"] == "claim"],
        "lineage": [key for _, _, key, edge in graph.edges(keys=True, data=True) if edge["layer"] == "lineage"],
        "memberships": sum(edge["layer"] == "membership" for *_, edge in graph.edges(data=True)),
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "display_nodes": display.number_of_nodes(),
        "display_edges": display.number_of_edges(),
        "statement_accounting": accounting,
        "dot_sha256": hashlib.sha256((destination / f"{stem}.dot").read_bytes()).hexdigest(),
        "layout_bounds_points": [x0, y0, x1, y1],
        "graphviz_bounds_points": list(reported_bounds),
        "node_bounds_points": bounds,
        "png_dpi": raster_dpi,
        "presentation": "original Matplotlib evidence palette and rounded cards; Graphviz geometry only",
        "layout_mode": layout_mode,
        "rank_direction": "earliest-to-latest-top-down" if chronological else "current-to-earliest-top-down",
        "layout_levels": levels,
        "layout_rows": rows,
        "generation_lenience": generation_lenience,
        "generation_count": len({hierarchy.levels[node] for node in graph}),
        "display_row_count": len(set(rows.values())),
        "node_font_size": NODE_FONT_SIZE,
        "unplaced": list(chronology.undated) if chronology is not None else sorted(set(hierarchy.unplaced) & set(graph)),
        "layout_conflicts": [asdict(item) for item in chronology.conflicts] if chronology is not None else list(hierarchy.conflicts),
        "partner_blocks": [list(block.sequence) for block in blocks],
        "partner_adjacency_checked": True,
        "couple_labels": {
            node: record["relationship_label"] for node, record in display.nodes(data=True) if record.get("relationship_label")
        },
        "couple_label_clearance_checked": True,
        "shared_stems": {node: record["owner"] for node, record in display.nodes(data=True) if record["node_type"] == "drawing-stem"},
        "branch_endpoints": {
            key: {
                "original_endpoints": edge["original_endpoints"],
                "stem": edge["couple_stem"],
                "owner_caption": edge.get("owner_caption", ""),
            }
            for _, _, key, edge in display.edges(keys=True, data=True)
            if edge.get("couple_stem")
        },
    }
    if projection is not None and chronology is not None:
        receipt.update(
            time_band_years=time_band_years,
            calendar_bands=chronology.bands,
            calendar_anchors={node: asdict(anchor) for node, anchor in projection.anchors.items()},
            person_occurrences=projection.occurrences,
            repeated_cards=sum(len(items) - 1 for items in projection.occurrences.values()),
            chronology_note="Calendar bands order reviewed observations. Undated placement follows relationships and does not establish a date.",
        )
    if research is not None:
        receipt["evidence_review"] = asdict(research)
        receipt["review_policy"] = (
            "All registered identities and source edges are retained. Highlights identify explicit uncertainty or fewer than two distinct citations. "
            "Person counts use profile citations. Multiple citations do not establish independent corroboration; unmarked records are context."
        )
        receipt["input_sha256"] = {
            path: hashlib.sha256((archive / path).read_bytes()).hexdigest()
            for path in (
                "family.json",
                "studies/network-overrides.json",
                "studies/fackler-leads/relationships.json",
                "research/people.json",
                "studies/lifetimes/lifespans.json",
            )
        }
    receipt_name = "coverage.json" if stem in {"kinship-network", "households"} else f"{stem}-coverage.json"
    (destination / receipt_name).write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


def render_complete_kinship(
    topology: Topology,
    destination: Path,
    archive: Path,
    generation_lenience: int = DEFAULT_GENERATION_LENIENCE,
    layout_mode: str = "chronological",
    time_band_years: int = DEFAULT_TIME_BAND_YEARS,
) -> None:
    """
    Write historical ancestry and complete current-family views of the evidence.

    Args:
        topology (Topology): All registered identities and source-bound claims.
        destination (Path): Owned generated study directory.
        archive (Path): Data owner used for links to individual profiles.
        generation_lenience (int): Extra display rows allowed within each nominal generation, from zero through four.
        layout_mode (str): Household chronology by default, or the retained generations view.
        time_band_years (int): Calendar band size for the chronological view.

    Returns:
        None: Writes three DOT/SVG/PNG/GraphML views, coverage and evidence registers.

    Raises:
        AssertionError: Coverage, node bounds or top-down generation checks fail.
        graphviz.ExecutableNotFound: The declared native Graphviz dependency is unavailable.
    """
    destination.mkdir(parents=True, exist_ok=True)
    graph = evidence_graph(topology)
    lifespans = Codec(dict[str, Lifespan]).read(archive / "studies/lifetimes/lifespans.json") if layout_mode == "chronological" else None
    ancestors = ancestor_ids(topology, "tree-proband") | {"tree-proband"}
    groups = {group.id for group in topology.households if set(group.members) <= ancestors}
    # A subgraph view may iterate its membership set in hash order. Build the
    # ancestral projection explicitly so identical inputs keep one layout order.
    included = ancestors | groups
    historical = nx.MultiDiGraph()
    historical.add_nodes_from((node, dict(graph.nodes[node])) for node in sorted(included))
    historical.add_edges_from(
        (left, right, key, dict(edge))
        for left, right, key, edge in graph.edges(keys=True, data=True)
        if left in included and right in included
    )
    _render_view(
        topology,
        historical,
        destination,
        archive,
        "kinship-ancestors",
        "Historical ancestry with name-only current anchors",
        generation_lenience,
        layout_mode,
        time_band_years,
        lifespans,
    )
    research = research_evidence(topology, profiles(archive))
    _render_view(
        topology,
        research_graph(graph, research),
        destination,
        archive,
        "kinship-unconfirmed",
        "Expanded research tree: unconfirmed leads included",
        generation_lenience,
        layout_mode,
        time_band_years,
        lifespans,
        research,
    )
    (destination / "unconfirmed.md").write_text(research_register(graph, research))
    _render_view(
        topology,
        graph,
        destination,
        archive,
        "kinship-network",
        "Complete family network, including current relatives",
        generation_lenience,
        layout_mode,
        time_band_years,
        lifespans,
    )
    lines = [
        "# Relationship statement register",
        "",
        "Every source edge remains in the complete GraphML. Coverage receipts map each statement to a drawn bundle or a retained ancestry path.",
        "",
        "| From | To | Relationship | Status | Sources | Source selector |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for left, right, key, edge in graph.edges(keys=True, data=True):
        lines.append(
            f"| {graph.nodes[left]['label']} | {graph.nodes[right]['label']} | {edge['label'] or edge['kind']} | {edge['status']} | {edge['sources']} | {key} |"
        )
    (destination / "statements.md").write_text("\n".join(lines) + "\n")
    for extension in ("svg", "png"):
        (destination / f"kinship-complete.{extension}").unlink(missing_ok=True)
    logging.info("Rendered three family views with complete source-edge accounting and explicit research qualifications")


PALETTE = {
    "maternal-misso-paolini": "#227D6A",
    "paternal-doyle": "#4668A2",
    "both": "#665987",
    "fackler-leads": "#986623",
}
