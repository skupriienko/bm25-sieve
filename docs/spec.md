# bm25-sieve Technical Specification (v1.0.1)

## 1. Overview

`bm25-sieve` is a zero-runtime-dependency Python + Pure Safe Rust (`#![forbid(unsafe_code)]`) toolkit for:
- **Exemplar Stream Sieving** (`filter_stream_by_exemplars`): Ranks candidate items against positive exemplar texts using a hybrid BM25 + character-trigram TF-IDF cosine score.
- **Local Markdown Vault Search** (`search_prometheus_vault`, `scan_markdown_vault`): Indexes in-memory documents or `*.md` files under a directory with BM25 scoring and `<<term>>` snippet highlighting.
- **Age-Weighted Archival Note Resurfacing** (`resurface_doppelganger`): Filters notes by `min_age_days` and ranks them by lexical relevance weighted by temporal age.
- **Bundle Audit** (`audit_curator_bundle`): Runs sieve, search, and doppelganger resurfacing in a single call.

## 2. Architecture

### 2.1 Python Package (`src/bm25_sieve/`)
- `__init__.py`: Public API exports and `__version__ = "1.0.1"`.
- `engine.py`: High-level wrappers (`filter_stream_by_exemplars`, `search_prometheus_vault`, `resurface_doppelganger`, `scan_markdown_vault`, `audit_curator_bundle`, `verify_license_token`).
- `rust_core/__init__.py`: Backend dispatcher (`auto`, `rust`, `python`) and `benchmark_backends`.
- `rust_core/worker.py`: Persistent, thread-safe line-delimited JSON stdio client for `curator-sieve-worker --worker` (disable via `CURATOR_DISABLE_RUST=1`).
- `rust_core/fallback.py`: Pure-Python reference implementation with exact parity to the Rust worker.
- `cli.py`: `bm25-sieve` CLI with 9 subcommands (`sieve`, `search`, `resurface`, `scan-vault`, `audit`, `stats`, `verify-license`, `benchmark`, `mcp`).
- `mcp_server.py`: Stdio JSON-RPC 2.0 MCP server (`bm25-sieve-mcp`, `protocolVersion` `2026-07-28`, 4 MiB line guard) exposing 8 tools.

### 2.2 Pure Safe Rust Worker (`rust/`)
- Crate `curator_sieve_core` (`rust/src/lib.rs`) + binary `curator-sieve-worker` (`rust/src/main.rs`).
- Zero external crate dependencies (`[dependencies]` empty in `rust/Cargo.toml`).
- Supports `--version` and `--worker` (line-delimited JSON-RPC over stdin/stdout).

## 3. Verification Targets
- Python test suite (`pytest -q`): unit, integration, property-based (Hypothesis parity), fuzz (4 MiB guard & malformed JSON), and mutation-boundary tests.
- Rust test suite (`cargo test --manifest-path rust/Cargo.toml`): core dispatch tests for sieve, vault search, and doppelganger resurfacing.
