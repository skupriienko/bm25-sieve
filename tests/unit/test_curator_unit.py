"""Unit tests for bm25-sieve."""

from __future__ import annotations

from pathlib import Path

from bm25_sieve import (
    audit_curator_bundle,
    filter_stream_by_exemplars,
    resurface_doppelganger,
    scan_markdown_vault,
    search_prometheus_vault,
    verify_license_token,
)


def test_filter_stream_by_exemplars_rejects_noise() -> None:
    exemplars = ["Pure Safe Rust zero dependency systems architecture"]
    candidates = [
        {"item_id": "signal", "text": "Pure Safe Rust systems architecture guide"},
        {"item_id": "noise", "text": "Buy cheap sunglasses today"},
    ]
    res = filter_stream_by_exemplars(exemplars, candidates, min_score=0.15, backend="python")
    assert res["accepted_count"] == 1
    assert res["rejected_count"] == 1
    assert res["accepted"][0]["item_id"] == "signal"
    assert res["rejected_ids"] == ["noise"]


def test_search_prometheus_vault_highlights_snippet() -> None:
    docs = [
        {"doc_id": "rust.md", "content": "Pure Safe Rust memory safety without raw pointers"},
        {"doc_id": "cook.md", "content": "Cooking pasta recipe with basil"},
    ]
    res = search_prometheus_vault(docs, "Rust safety", top_k=5, backend="python")
    assert res["hit_count"] == 1
    assert res["hits"][0]["doc_id"] == "rust.md"
    assert "<<" in res["hits"][0]["snippet"]


def test_resurface_doppelganger_respects_min_age() -> None:
    notes = [
        {
            "note_id": "old",
            "content": "BM25 ranking and trigram similarity notes",
            "age_days": 90.0,
        },
        {"note_id": "new", "content": "BM25 ranking and trigram similarity notes", "age_days": 5.0},
    ]
    res = resurface_doppelganger(
        notes, "BM25 trigram similarity", min_age_days=30.0, backend="python"
    )
    assert res["eligible_count"] == 1
    assert res["resurfaced_count"] == 1
    assert res["resurfaced"][0]["note_id"] == "old"


def test_scan_vault_audit_and_license(tmp_path: Path) -> None:
    (tmp_path / "note.md").write_text("Zero dependency Rust worker architecture", encoding="utf-8")
    v_res = scan_markdown_vault(tmp_path, "Rust worker", backend="python")
    assert v_res["hit_count"] == 1

    aud = audit_curator_bundle(
        {
            "exemplars": ["Rust worker"],
            "candidates": ["Rust worker guide"],
            "documents": [{"doc_id": "d1", "content": "Rust worker"}],
            "query": "Rust",
            "notes": [{"note_id": "n1", "content": "Rust worker", "age_days": 60.0}],
        },
        backend="python",
    )
    assert aud["sieve"]["accepted_count"] == 1
    assert verify_license_token()["license"] == "MIT"
