"""Zero-dependency BM25 + char-trigram exemplar sieve with Pure Safe Rust core."""

from __future__ import annotations

from .engine import (
    audit_curator_bundle,
    filter_stream_by_exemplars,
    resurface_doppelganger,
    scan_markdown_vault,
    search_prometheus_vault,
    verify_license_token,
)
from .rust_core import benchmark_backends, using_rust_backend

__version__ = "1.0.2"

__all__ = [
    "__version__",
    "audit_curator_bundle",
    "benchmark_backends",
    "filter_stream_by_exemplars",
    "resurface_doppelganger",
    "scan_markdown_vault",
    "search_prometheus_vault",
    "using_rust_backend",
    "verify_license_token",
]
