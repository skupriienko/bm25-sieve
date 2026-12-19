"""Property-based tests (Hypothesis) for invariants and Rust/Python parity."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from bm25_sieve import (
    filter_stream_by_exemplars,
    resurface_doppelganger,
    search_prometheus_vault,
    using_rust_backend,
)


@given(
    cands=st.lists(
        st.text(
            alphabet=st.characters(min_codepoint=32, max_codepoint=126), min_size=0, max_size=50
        ),
        min_size=0,
        max_size=6,
    ),
)
@settings(max_examples=20)
def test_sieve_invariants_and_parity(cands: list[str]) -> None:
    exemplars = ["Pure Safe Rust zero dependency systems architecture"]
    py_res = filter_stream_by_exemplars(exemplars, cands, backend="python")
    assert py_res["accepted_count"] + py_res["rejected_count"] == len(cands)
    if using_rust_backend():
        assert filter_stream_by_exemplars(exemplars, cands, backend="rust") == py_res


@given(
    query=st.text(
        alphabet=st.characters(min_codepoint=32, max_codepoint=126), min_size=0, max_size=30
    ),
)
@settings(max_examples=20)
def test_vault_and_doppelganger_parity(query: str) -> None:
    docs = [{"doc_id": "d1", "content": "Rust BM25 trigram architecture"}]
    notes = [{"note_id": "n1", "content": "Rust BM25 trigram architecture", "age_days": 60.0}]
    py_s = search_prometheus_vault(docs, query, backend="python")
    py_r = resurface_doppelganger(notes, query, backend="python")
    if using_rust_backend():
        assert search_prometheus_vault(docs, query, backend="rust") == py_s
        assert resurface_doppelganger(notes, query, backend="rust") == py_r
