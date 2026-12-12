"""Exercise the shared worldwide hierarchy, date-aware alias resolver and adapter bindings."""

from pathlib import Path

import pytest
from attrs import evolve
from kinship.storage.schema import Codec, schema_for
from kinship.storage.serialization import CONVERTER
from kinship_questions.domain.jurisdictions import RECORD_TYPES, JurisdictionRegistry, compile_registry, load_registry


def test_registry_compiles_every_record_type_at_every_reviewed_level() -> None:
    """Plan actual government tiers without matching same-name nodes or assuming coverage."""
    registry = load_registry(Path(__file__).resolve().parents[1])
    index = compile_registry(registry)
    assert Codec(JurisdictionRegistry).decode(CONVERTER.unstructure(registry)) == registry
    assert schema_for(JurisdictionRegistry)["$ref"] == "#/$defs/JurisdictionRegistry"
    assert index.candidates("Albion") == ("us-ny-orleans-albion-town", "us-ny-orleans-albion-village")
    assert index.candidates("  BAVARIA ") == ("de-bayern",)
    assert index.candidates("Pescara", 1900) == ()
    assert index.candidates("Pescara", 2000) == ("it-pescara",)
    checks = index.plan("us-ny-orleans-albion-town", 1900)
    assert len(checks) == len(RECORD_TYPES) * 4
    assert {row.record for row in checks if row.place == "us-ny-orleans"} == set(RECORD_TYPES)
    death = next(row for row in checks if row.place == "us-ny" and row.record == "civil-death")
    assert death.adapters == ("ny-death-soda",)
    assert not next(row for row in checks if row.place == "us-ny-orleans" and row.record == "civil-death").adapters
    repo = Path(__file__).resolve().parents[1]
    assert all((repo / adapter.path).is_file() for adapter in registry.adapters)


def test_invalid_jurisdiction_script_bindings_fail_closed() -> None:
    """Unknown adapters, duplicate jurisdictions and escaping paths cannot become runnable targets."""
    registry = load_registry(Path(__file__).resolve().parents[1])
    with pytest.raises(ValueError, match="unknown adapter"):
        compile_registry(evolve(registry, adapters=()))
    with pytest.raises(ValueError, match="Invalid jurisdiction"):
        compile_registry(evolve(registry, roots=(*registry.roots, registry.roots[0])))
    with pytest.raises(ValueError, match="script metadata"):
        compile_registry(evolve(registry, adapters=(evolve(registry.adapters[0], path="../outside.py"), *registry.adapters[1:])))
