"""Mutation-killing boundary tests for curator-bm25-sieve."""
from __future__ import annotations

from curator_bm25_sieve import (
    filter_stream_by_exemplars,
    resurface_doppelganger,
)


def test_doppelganger_exact_age_boundary() -> None:
    notes = [
        {"note_id": "n29", "content": "Rust BM25 ranking", "age_days": 29.9},
        {"note_id": "n30", "content": "Rust BM25 ranking", "age_days": 30.0},
    ]
    res = resurface_doppelganger(notes, "Rust BM25 ranking", min_age_days=30.0, backend="python")
    assert res["eligible_count"] == 1
    assert res["resurfaced"][0]["note_id"] == "n30"


def test_sieve_min_score_threshold() -> None:
    res_high = filter_stream_by_exemplars(
        ["Pure Safe Rust"],
        [{"item_id": "c1", "text": "Pure Safe Rust"}],
        min_score=0.99,
        backend="python",
    )
    assert res_high["accepted_count"] == 0
    res_low = filter_stream_by_exemplars(
        ["Pure Safe Rust"],
        [{"item_id": "c1", "text": "Pure Safe Rust"}],
        min_score=0.10,
        backend="python",
    )
    assert res_low["accepted_count"] == 1
