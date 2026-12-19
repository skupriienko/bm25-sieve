"""Quickstart example for bm25-sieve."""

from __future__ import annotations

from bm25_sieve import (
    filter_stream_by_exemplars,
    resurface_doppelganger,
    search_prometheus_vault,
    using_rust_backend,
)


def main() -> None:
    print(f"Rust worker active: {using_rust_backend()}")

    # 1. Sieve noisy stream items against golden exemplars
    sieve_res = filter_stream_by_exemplars(
        exemplars=["Pure Safe Rust zero dependency systems architecture"],
        candidates=[
            {"item_id": "sig-1", "text": "Pure Safe Rust systems architecture guide"},
            {"item_id": "noise-1", "text": "Buy discounted sunglasses today"},
        ],
        min_score=0.15,
    )
    assert sieve_res["accepted_count"] == 1
    assert sieve_res["rejected_count"] == 1
    assert sieve_res["accepted"][0]["item_id"] == "sig-1"
    print("Sieve accepted:", [item["item_id"] for item in sieve_res["accepted"]])

    # 2. Search local documents with BM25 and snippet highlighting
    search_res = search_prometheus_vault(
        documents=[
            {"doc_id": "rust.md", "content": "BM25 lexical ranking for local Markdown vaults"},
            {"doc_id": "pasta.md", "content": "Boil salted water for ten minutes"},
        ],
        query="BM25 lexical Markdown",
        top_k=5,
    )
    assert search_res["hit_count"] == 1
    assert search_res["hits"][0]["doc_id"] == "rust.md"
    print(
        "Search top hit:", search_res["hits"][0]["doc_id"], "->", search_res["hits"][0]["snippet"]
    )

    # 3. Resurface age-weighted archival notes
    resurf_res = resurface_doppelganger(
        notes=[
            {
                "note_id": "arch-1",
                "content": "BM25 ranking and trigram similarity notes",
                "age_days": 90.0,
            },
            {
                "note_id": "fresh-1",
                "content": "BM25 ranking and trigram similarity notes",
                "age_days": 5.0,
            },
        ],
        context_text="BM25 trigram similarity",
        min_age_days=30.0,
        top_k=3,
    )
    assert resurf_res["eligible_count"] == 1
    assert resurf_res["resurfaced"][0]["note_id"] == "arch-1"
    print("Resurfaced note:", resurf_res["resurfaced"][0]["note_id"])


if __name__ == "__main__":
    main()
