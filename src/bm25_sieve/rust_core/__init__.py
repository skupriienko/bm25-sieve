"""Rust-first dispatch layer with exact pure-Python fallback parity."""

from __future__ import annotations

import time
from collections.abc import Sequence
from typing import Any

from . import fallback
from .worker import call_worker, find_worker_binary


def using_rust_backend() -> bool:
    return find_worker_binary() is not None


def _dispatch(op: str, payload: dict[str, Any], backend: str) -> dict[str, Any] | None:
    if backend == "python":
        return None
    if backend in ("auto", "rust"):
        res = call_worker(op, payload)
        if res is not None:
            return res
        if backend == "rust":
            raise RuntimeError("Rust worker binary 'curator-sieve-worker' is unavailable")
        return None
    raise ValueError(f"Unknown backend {backend!r}; expected 'auto', 'rust', or 'python'.")


def ping_raw(*, backend: str = "auto") -> dict[str, Any]:
    res = _dispatch("ping", {}, backend)
    return res if res is not None else fallback.ping()


def filter_stream_by_exemplars_raw(
    exemplars: Sequence[Any],
    candidates: Sequence[Any],
    *,
    min_score: float = 0.15,
    backend: str = "auto",
) -> dict[str, Any]:
    norm_ex = [str(e) for e in exemplars]
    norm_cand = [dict(c) if hasattr(c, "items") else c for c in candidates]
    payload: dict[str, Any] = {
        "exemplars": norm_ex,
        "candidates": norm_cand,
        "min_score": float(min_score),
    }
    res = _dispatch("filter_stream_by_exemplars", payload, backend)
    return (
        res
        if res is not None
        else fallback.filter_stream_by_exemplars(norm_ex, norm_cand, min_score=min_score)
    )


def search_prometheus_vault_raw(
    documents: Sequence[Any],
    query: str,
    *,
    top_k: int = 5,
    backend: str = "auto",
) -> dict[str, Any]:
    norm_docs = [dict(d) if hasattr(d, "items") else d for d in documents]
    payload: dict[str, Any] = {
        "documents": norm_docs,
        "query": query,
        "top_k": int(top_k),
    }
    res = _dispatch("search_prometheus_vault", payload, backend)
    return (
        res if res is not None else fallback.search_prometheus_vault(norm_docs, query, top_k=top_k)
    )


def resurface_doppelganger_raw(
    notes: Sequence[Any],
    context_text: str,
    *,
    min_age_days: float = 30.0,
    top_k: int = 3,
    backend: str = "auto",
) -> dict[str, Any]:
    norm_notes = [dict(n) if hasattr(n, "items") else n for n in notes]
    payload: dict[str, Any] = {
        "notes": norm_notes,
        "context_text": context_text,
        "min_age_days": float(min_age_days),
        "top_k": int(top_k),
    }
    res = _dispatch("resurface_doppelganger", payload, backend)
    return (
        res
        if res is not None
        else fallback.resurface_doppelganger(
            norm_notes,
            context_text,
            min_age_days=min_age_days,
            top_k=top_k,
        )
    )


def benchmark_backends(iterations: int = 200) -> dict[str, Any]:
    iters = max(1, min(int(iterations), 5000))
    exemplars = ["Pure Safe Rust zero dependency systems architecture"]
    candidates = [
        {"item_id": "c1", "text": "Pure Safe Rust systems architecture guide"},
        {"item_id": "c2", "text": "Buy cheap sunglasses today"},
    ]
    docs = [
        {"doc_id": "d1", "content": "Rust memory safety without raw pointers"},
        {"doc_id": "d2", "content": "Cooking pasta recipe"},
    ]
    notes = [
        {"note_id": "n1", "content": "BM25 ranking and trigram similarity notes", "age_days": 90.0}
    ]

    t0 = time.perf_counter()
    for _ in range(iters):
        fallback.filter_stream_by_exemplars(exemplars, candidates)
        fallback.search_prometheus_vault(docs, "Rust safety")
        fallback.resurface_doppelganger(notes, "BM25 trigram similarity")
    py_us = ((time.perf_counter() - t0) / iters) * 1_000_000.0

    rust_avail = using_rust_backend()
    rust_us: float | None = None
    if rust_avail:
        r_iters = min(iters, 100)
        t1 = time.perf_counter()
        for _ in range(r_iters):
            filter_stream_by_exemplars_raw(exemplars, candidates, backend="rust")
            search_prometheus_vault_raw(docs, "Rust safety", backend="rust")
            resurface_doppelganger_raw(notes, "BM25 trigram similarity", backend="rust")
        rust_us = ((time.perf_counter() - t1) / r_iters) * 1_000_000.0

    return {
        "iterations": iters,
        "rust_available": rust_avail,
        "python_us_per_iter": round(py_us, 2),
        "rust_us_per_iter": round(rust_us, 2) if rust_us is not None else None,
        "backend_active": "rust" if rust_avail else "python",
    }
