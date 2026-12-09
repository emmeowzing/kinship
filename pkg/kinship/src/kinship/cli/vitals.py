"""Report vital-record access and stage eligible public historical index lookups."""

import argparse
import json
import sqlite3
from pathlib import Path

from cattrs import unstructure

from kinship.research.vitals.catalog import STATES, catalog
from kinship.research.vitals.ny_death import Query
from kinship.research.vitals.staging import collect


def main() -> int:
    """Run the standalone public vital-record research command."""
    parser = argparse.ArgumentParser(prog="python -m kinship.cli.vitals", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inventory = commands.add_parser("catalog", help="List confirmed sources and explicit unknown coverage.")
    inventory.add_argument("--state", choices=STATES, type=str.upper)
    acquire = commands.add_parser("ny-death", help="Stage a scoped official NY death-index lookup (outside NYC).")
    acquire.add_argument("--surname", required=True)
    acquire.add_argument("--year", required=True, type=int)
    acquire.add_argument("--database", required=True, type=Path)
    acquire.add_argument("--pages", type=int, help="Optional number of pages, for a bounded resumable run.")
    args = parser.parse_args()
    if args.command == "catalog":
        print(json.dumps(unstructure(catalog(args.state)), indent=2, ensure_ascii=False))
        return 0
    try:
        print(json.dumps(unstructure(collect(args.database, Query(args.surname, args.year), args.pages))))
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"Vital index lookup stopped: {exc}\nCompleted pages can be resumed with the same arguments.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
