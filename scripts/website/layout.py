"""
Keep household members adjacent and their navigation connectors between them.
"""

from __future__ import annotations

from attrs import evolve
from kinship.graph.partnerships import partner_blocks
from kinship.graph.topology import Topology

from scripts.website.models import Point


def align_households(topology: Topology, positions: dict[str, Point]) -> dict[str, Point]:
    """
    Pack household chains as contiguous units while retaining generation rows.

    Args:
        topology (Topology): Source topology, unchanged by the display projection.
        positions (dict[str, Point]): Graphviz's initial ordering and generation coordinates.

    Returns:
        dict[str, Point]: Fresh positions with each couple's connector at its midpoint.

    Raises:
        ValueError: A household chain spans rows or cannot be arranged without duplicating identities.
    """
    # Only existing household nodes participate; this projection adds no marriage claims.
    blocks = partner_blocks(evolve(topology, relationships=()), frozenset(positions))
    owners = {node: block.sequence for block in blocks for node in block.sequence}
    households = {group.id for group in topology.households}
    rows: dict[float, set[tuple[str, ...]]] = {}
    for node, point in positions.items():
        unit = owners.get(node, (node,))
        if any(positions[member].y != point.y for member in unit):
            raise ValueError("Household partners must share a generation row")
        rows.setdefault(point.y, set()).add(unit)

    aligned: dict[str, Point] = {}
    for y, units in rows.items():
        ordered = sorted(units, key=lambda unit: (sum(positions[node].x for node in unit) / len(unit), unit))
        cursor = 0.0
        row: dict[str, float] = {}
        for unit in ordered:
            for node in unit:
                width = 24.0 if node in households else 220.0
                row[node] = cursor + width / 2
                cursor += width + 36.0
            cursor += 44.0
        center = (min(row.values()) + max(row.values())) / 2
        aligned.update({node: Point(x - center, y) for node, x in row.items()})
    return aligned
