"""Core curator-bm25-sieve engine."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .rust_core import (
    filter_stream_by_exemplars_raw,
    resurface_doppelganger_raw,
    search_prometheus_vault_raw,
)


def filter_stream_by_exemplars(
    exemplars: Sequence[Any],
    candidates: Sequence[Any],
    *,
    min_score: float = 0.15,
    backend: str = "auto",
) -> dict[str, Any]:
    """Filter incoming stream items against golden-standard exemplars via BM25 + trigram cosine."""
    return filter_stream_by_exemplars_raw(
        exemplars,
        candidates,
        min_score=min_score,
        backend=backend,
    )


def search_prometheus_vault(
    documents: Sequence[Any],
    query: str,
    *,
    top_k: int = 5,
    backend: str = "auto",
) -> dict[str, Any]:
    """Search local Markdown documents with BM25 and snippet highlighting."""
    return search_prometheus_vault_raw(
        documents,
        query,
        top_k=top_k,
        backend=backend,
    )


def resurface_doppelganger(
    notes: Sequence[Any],
    context_text: str,
    *,
    min_age_days: float = 30.0,
    top_k: int = 3,
    backend: str = "auto",
) -> dict[str, Any]:
    """Resurface age-weighted archival notes relevant to current context."""
    return resurface_doppelganger_raw(
        notes,
        context_text,
        min_age_days=min_age_days,
        top_k=top_k,
        backend=backend,
    )


def scan_markdown_vault(
    vault_dir: Path,
    query: str,
    *,
    top_k: int = 5,
    backend: str = "auto",
) -> dict[str, Any]:
    """Load Markdown files from a directory and run search_prometheus_vault."""
    docs: list[dict[str, str]] = []
    if vault_dir.is_dir():
        for p in sorted(vault_dir.rglob("*.md")):
            docs.append(
                {
                    "doc_id": str(p.relative_to(vault_dir)),
                    "content": p.read_text(encoding="utf-8", errors="replace"),
                }
            )
    return search_prometheus_vault(docs, query, top_k=top_k, backend=backend)


def audit_curator_bundle(bundle: Mapping[str, Any], *, backend: str = "auto") -> dict[str, Any]:
    """Run stream sieve, vault search, and doppelganger resurfacer over a bundle."""
    sieve = filter_stream_by_exemplars(
        bundle.get("exemplars", []),
        bundle.get("candidates", []),
        min_score=float(bundle.get("min_score", 0.15)),
        backend=backend,
    )
    search = search_prometheus_vault(
        bundle.get("documents", []),
        str(bundle.get("query", "")),
        top_k=int(bundle.get("top_k", 5)),
        backend=backend,
    )
    doppel = resurface_doppelganger(
        bundle.get("notes", []),
        str(bundle.get("context_text", bundle.get("query", ""))),
        min_age_days=float(bundle.get("min_age_days", 30.0)),
        top_k=int(bundle.get("top_k", 3)),
        backend=backend,
    )
    return {
        "sieve": sieve,
        "search": search,
        "doppelganger": doppel,
    }


def verify_license_token(token: str | None = None) -> dict[str, Any]:
    """Verify OSS MIT distribution metadata."""
    return {
        "valid": True,
        "tier": "oss",
        "license": "MIT",
        "token_supplied": bool(token),
    }
