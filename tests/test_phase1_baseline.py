"""Phase 1 tests: verify baseline audit, source registry, and semantic categories."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_baseline_inventory_exists_and_is_valid():
    path = ROOT / "data" / "metadata" / "baseline_inventory.json"
    assert path.exists()
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["language"]["iso_639_3"] == "pgg"
    assert data["repository_state_at_audit"] == "empty_new_repository"
    assert all(v == 0 for v in data["preexisting_counts"].values())
    assert len(data["known_source_gaps"]) >= 1


def test_sources_registry_valid():
    path = ROOT / "data" / "metadata" / "sources.json"
    assert path.exists()
    data = json.loads(path.read_text(encoding="utf-8"))
    source_ids = [s["id"] for s in data["sources"]]
    assert len(source_ids) == len(set(source_ids))
    assert "SRC-LSI-1916" in source_ids
    assert "SRC-WIKT-SWADESH" in source_ids


def test_categories_cover_30_baseline_domains():
    path = ROOT / "data" / "metadata" / "categories.json"
    assert path.exists()
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["extensible"] is True
    assert len(data["categories"]) == 30
    ids = [c["id"] for c in data["categories"]]
    assert len(ids) == len(set(ids))
