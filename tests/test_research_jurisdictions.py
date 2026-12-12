"""Exercise the shared worldwide hierarchy, date-aware alias resolver and adapter bindings."""

from pathlib import Path

import pytest
from attrs import evolve
from kinship.storage.schema import Codec, schema_for
from kinship.storage.serialization import CONVERTER
from kinship_questions.domain.jurisdictions import RECORD_TYPES, JurisdictionRegistry, compile_registry, load_registry


def test_registry_compiles_every_record_type_at_every_reviewed_level() -> None:
    """Plan actual government tiers without matching same-name nodes or assuming coverage."""
    registry = load_registry()
    index = compile_registry(registry)
    assert Codec(JurisdictionRegistry).decode(CONVERTER.unstructure(registry)) == registry
    assert schema_for(JurisdictionRegistry)["$ref"] == "#/$defs/JurisdictionRegistry"
    assert index.candidates("Albion") == ("us-ny-orleans-albion-town", "us-ny-orleans-albion-village")
    assert index.candidates("  BAVARIA ") == ("de-bayern",)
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
    registry = load_registry()
    with pytest.raises(ValueError, match="unknown adapter"):
        compile_registry(evolve(registry, adapters=()))
    with pytest.raises(ValueError, match="Invalid jurisdiction"):
        compile_registry(evolve(registry, roots=(*registry.roots, registry.roots[0])))
    with pytest.raises(ValueError, match="script metadata"):
        compile_registry(evolve(registry, adapters=(evolve(registry.adapters[0], path="../outside.py"), *registry.adapters[1:])))


def test_pescara_uses_the_event_era_authority_path() -> None:
    """The province predates the operating regional government."""
    index = compile_registry(load_registry())
    assert index.candidates("Provincia di Pescara", 1926) == ()
    for year in (1927, 1950, 1969):
        assert index.candidates("Provincia di Pescara", year) == ("it-pescara-1927-1969",)
        assert {row.place for row in index.plan("it-pescara-1927-1969", year)} == {"it", "it-pescara-1927-1969"}
    for year in (1970, 2000):
        assert index.candidates("Provincia di Pescara", year) == ("it-pescara",)
        assert {row.place for row in index.plan("it-pescara", year)} == {"it", "it-abruzzo", "it-pescara"}
    assert index.candidates("Pescara") == ("it-pescara", "it-pescara-1927-1969")
