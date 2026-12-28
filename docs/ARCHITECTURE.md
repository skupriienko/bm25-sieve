# Architecture: bm25-sieve

This document specifies the internal architecture, BM25 + character-trigram TF-IDF exemplar sieve, Markdown vault scanner, age-weighted archival resurfacer, dual-plane Python/Rust parity contract (`curator-sieve-worker`), MCP server (`bm25-sieve-mcp`, `2026-07-28`), and AIAG-VDA FMEA for `bm25-sieve` (`v1.0.2`).

---

## 1. Architectural Overview

`bm25-sieve` is a **zero-runtime-dependency Python (`>=3.10`) lexical ranking and vault curation engine** (`dependencies = []` in `pyproject.toml`) accelerated by a Pure Safe Rust (`#![forbid(unsafe_code)]`, zero external crates) line-delimited JSON stdio worker (`curator-sieve-worker`). It replaces vector-database infrastructure for local Markdown search, exemplar stream filtering, and age-weighted note resurfacing.

---

## 2. End-to-End Ranking & Curation Pipeline

```text
  +----------------------------+     +----------------------------+
  | Exemplars / Queries /      | --> | cli.py (bm25-sieve) /      |
  | Local *.md Vault / Notes   |     | mcp_server.py (8 tools)    |
  +----------------------------+     +----------------------------+
                                                  |
                                                  v
                                     +----------------------------+
                                     | engine.py                  |
                                     |  - filter_stream_by_       |
                                     |    exemplars()             |
                                     |  - search_prometheus_vault |
                                     |  - scan_markdown_vault()   |
                                     |  - resurface_doppelganger()|
                                     +----------------------------+
                                                  |
                          +-----------------------+-----------------------+
                          v                                               v
          +-------------------------------+               +-------------------------------+
          | curator-sieve-worker (rust/)  |               | rust_core/fallback.py         |
          | #![forbid(unsafe_code)]       |               | (1:1 pure-Python parity)      |
          | line-delimited JSON stdio     |               | CURATOR_DISABLE_RUST=1        |
          +-------------------------------+               +-------------------------------+
```

---

## 3. Core Module Responsibilities (`src/bm25_sieve/`)

| Module | Key Symbols / Responsibility |
| :--- | :--- |
| `src/bm25_sieve/engine.py` | Public API: `filter_stream_by_exemplars()`, `search_prometheus_vault()`, `scan_markdown_vault()`, `resurface_doppelganger()`, and `using_rust_backend()`. |
| `src/bm25_sieve/cli.py` | `bm25-sieve` CLI entrypoint supporting `audit`, `benchmark`, `mcp`, `resurface`, `scan-vault`, `search`, `sieve`, `stats`, and `verify-license`. |
| `src/bm25_sieve/mcp_server.py` | `bm25-sieve-mcp` Stdio JSON-RPC 2.0 server (`2026-07-28`) exposing 8 tools (`curator_filter_stream`, `curator_search_vault`, `curator_resurface_doppelganger`, `curator_scan_markdown_vault`, `curator_audit_bundle`, `curator_vault_stats`, `curator_verify_license`, `curator_benchmark`). |
| `src/bm25_sieve/rust_core/fallback.py` | Pure-Python exact-parity implementation of BM25 + character-trigram TF-IDF cosine scoring and age-weighted resurfacing. |
| `rust/src/lib.rs` | Pure Safe Rust (`#![forbid(unsafe_code)]`, zero Cargo crates) stdio worker `curator-sieve-worker`. |

---

## 4. Ranking & Parity Invariants

1. **Zero Vector-DB Drift:** Identical exemplar sets, candidates, and queries return deterministic scores and orderings across runs.
2. **Subword Resilience:** Combining BM25 with character-trigram TF-IDF cosine scoring handles partial morphological variations and minor typos without external stemmers.
3. **Age-Weighted Resurfacing:** `resurface_doppelganger()` enforces `min_age_days` before weighting lexical relevance by note age so fresh notes do not crowd out forgotten archival gems.
4. **1:1 Rust/Python Parity:** Setting `CURATOR_DISABLE_RUST=1` routes all scoring through `rust_core/fallback.py` with identical outputs.

---

## 5. AIAG-VDA Failure Mode & Effects Analysis (FMEA)

| Failure Mode | Potential Effect | Root Cause | Severity | Mitigation | Verification |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Noisy feed buries signal | Missed high-value items | Unranked text stream | Medium | `filter_stream_by_exemplars()` | Unit + fixture tests |
| Missing Rust worker | Higher latency | Release crate unbuilt | Low | Automatic `fallback.py` routing | `CURATOR_DISABLE_RUST=1` test |
| Rust/Python score drift | Divergent top-K order | Single-plane edit | High | Shared golden fixtures | CI parity gate |
| Fresh note drowns archive | Useless resurfacing | Missing age floor | Low | `min_age_days` filter | Resurfacer unit tests |
| Zero-token query crash | Division by zero | Empty input text | Medium | Guarded scoring denominator | Edge/property tests |
| Unindexed vault sprawl | Slow per-call scan | Huge multi-million corpus | Medium | Honest scope boundary in README | Doc + benchmark check |

---

## 6. Exit Codes & Integration

| Exit Code | Meaning | Action |
| :--- | :--- | :--- |
| `0` | Sieve, search, scan, or resurface succeeded | Consume JSON hits/receipt |
| `1` | Vault path error or scoring failure | Inspect error message |
| `2` | Invalid CLI flag or argument | Run `bm25-sieve --help` |

---

## 7. Related Documentation

- [README](../README.md) — overview, quickstart, CLI/MCP, and competitive matrix
- [Specification](spec.md) — formal specification
- [Quickstart Example](../examples/quickstart.py) — runnable end-to-end script
- [Competitive Research](COMPETITIVE_RESEARCH.md) — comparison vs `rank_bm25`, `bm25s`, `Tantivy`, and `SQLite FTS5`

## 8. Operational Constraints

- Local per-call scoring over in-memory or directory corpora: not a distributed cluster search daemon.
- Lexical/subword only: pair with an embedding model when matching pure paraphrases with zero token or trigram overlap.
- Licensed under the **MIT** License (`LICENSE`).

## 9. Verification Summary

- Run `pytest -W error` and `mypy src/bm25_sieve` to verify scoring, fallback parity, and strict typing.
- Run `bm25-sieve benchmark --iterations 200 --json` to measure local Rust vs Python latency.
- Run `python examples/quickstart.py` to exercise all three core APIs end to end.

## 10. MCP Tool Surface (`2026-07-28`)

- `curator_filter_stream`, `curator_search_vault`, `curator_resurface_doppelganger`, `curator_scan_markdown_vault`
- `curator_audit_bundle`, `curator_vault_stats`, `curator_verify_license`, `curator_benchmark`
- Pure-Python fallback stays exercised in CI via `CURATOR_DISABLE_RUST=1`.
- Refer to `docs/spec.md` for full scoring parameters and exit codes.
