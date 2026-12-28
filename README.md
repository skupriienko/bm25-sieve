# bm25-sieve

[![CI](https://github.com/skupriienko/bm25-sieve/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/bm25-sieve/actions/workflows/ci.yml) ![Version 1.0.1](https://img.shields.io/badge/version-1.0.1-blue.svg) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg) ![Safe Rust](https://img.shields.io/badge/rust-%23!%5Bforbid(unsafe__code)%5D-orange.svg) ![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20runtime-brightgreen.svg) ![MCP 2026-07-28](https://img.shields.io/badge/MCP-2026--07--28-purple.svg) ![License: MIT](https://img.shields.io/badge/license-MIT-green.svg) [![Try Live](https://img.shields.io/badge/Try%20Live-skupriienko.github.io%2F%23ai--lab-teal.svg)](https://skupriienko.github.io/#ai-lab)

**Stop drowning in noisy text streams and unsearchable Markdown vaults.** `bm25-sieve` delivers deterministic BM25 + character-trigram TF-IDF exemplar filtering, local Markdown vault search, and age-weighted archival note resurfacing—with zero runtime dependencies and a Pure Safe Rust (`#![forbid(unsafe_code)]`) core.

## The Problem
High-volume feeds, agent logs, and personal or team Markdown vaults bury signal under noise. Standing up an embedding pipeline or vector database just to filter text streams or search local notes adds latency, external services, and non-deterministic drift. `bm25-sieve` gives you fast, reproducible lexical and subword ranking in a single zero-dependency Python package backed by an optional Pure Safe Rust stdio worker.

## Installation

```bash
pip install "git+https://github.com/skupriienko/bm25-sieve.git"

# Optional: build the Pure Safe Rust acceleration worker
cargo build --release --manifest-path rust/Cargo.toml
```

## Quickstart

Run `bm25-sieve` via the Python API, CLI, or MCP server (`2026-07-28`).

### Python API

Run the verified quickstart script at [`examples/quickstart.py`](examples/quickstart.py):

```python
from bm25_sieve import (
    filter_stream_by_exemplars,
    resurface_doppelganger,
    search_prometheus_vault,
    using_rust_backend,
)

print(f"Rust worker active: {using_rust_backend()}")

sieve_res = filter_stream_by_exemplars(
    exemplars=["Pure Safe Rust zero dependency systems architecture"],
    candidates=[
        {"item_id": "sig-1", "text": "Pure Safe Rust systems architecture guide"},
        {"item_id": "noise-1", "text": "Buy discounted sunglasses today"},
    ],
    min_score=0.15,
)
print(sieve_res["accepted"])

search_res = search_prometheus_vault(
    documents=[
        {"doc_id": "rust.md", "content": "BM25 lexical ranking for local Markdown vaults"},
        {"doc_id": "pasta.md", "content": "Boil salted water for ten minutes"},
    ],
    query="BM25 lexical Markdown",
    top_k=5,
)
print(search_res["hits"])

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
print(resurf_res["resurfaced"])
```

### CLI

Available subcommands: `audit`, `benchmark`, `mcp`, `resurface`, `scan-vault`, `search`, `sieve`, `stats`, `verify-license`.

```bash
bm25-sieve --help
bm25-sieve sieve --help
bm25-sieve scan-vault ./docs "BM25" --json
bm25-sieve benchmark --iterations 200 --json
```

### MCP Server (`2026-07-28`)

Expose `bm25-sieve` over stdio JSON-RPC 2.0 via `bm25-sieve-mcp`:

Available MCP tools: `curator_filter_stream`, `curator_search_vault`, `curator_resurface_doppelganger`, `curator_scan_markdown_vault`, `curator_audit_bundle`, `curator_vault_stats`, `curator_verify_license`, `curator_benchmark`.

```json
{
  "mcpServers": {
    "bm25-sieve": {
      "command": "bm25-sieve-mcp",
      "args": []
    }
  }
}
```

## Technical Architecture & Specialist Reference

See [`docs/spec.md`](docs/spec.md) for the full specification.

- **BM25 + Char-Trigram TF-IDF Sieve (`src/bm25_sieve/engine.py`, `rust_core`)**: Ranks candidate items against exemplar sets using combined BM25 and character-trigram cosine scoring.
- **Markdown Vault Scanner & Search (`scan_markdown_vault`, `search_prometheus_vault`)**: Recursively reads `*.md` files from a local directory with `<<term>>` snippet highlighting and no external indexers.
- **Age-Weighted Archival Resurfacer (`resurface_doppelganger`)**: Filters notes by `min_age_days` and ranks them by lexical relevance weighted by age.
- **Pure Safe Rust Worker (`rust/src/lib.rs`, `curator-sieve-worker`)**: Persistent line-delimited JSON stdio worker (`#![forbid(unsafe_code)]`, zero crate dependencies) with exact-parity pure-Python fallback (`src/bm25_sieve/rust_core/fallback.py`). Set `CURATOR_DISABLE_RUST=1` to force the Python fallback.

## Competitive Comparison Matrix

| Dimension | `bm25-sieve` | `rank_bm25` | `bm25s` | `Tantivy` (`tantivy-py`) | `SQLite FTS5` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Deterministic Lexical + Trigram | Yes (BM25 + 3-gram) | BM25 only | BM25 only | Lucene-like | FTS5 BM25 |
| Age-Weighted Archival Resurfacer | Built-in (`resurface_doppelganger`) | No | No | Custom | Custom |
| Local Markdown Vault Scanner | Built-in (`scan_markdown_vault`) | No | No | Schema req. | Custom |
| Safe Rust Zero-Crate Worker | Yes (`curator-sieve-worker`) | No | No | Rust + PyO3 | C extension |
| Stdio MCP Server (`2026-07-28`) | 8 tools built-in | No | No | No | No |
| Runtime Dependencies | `0` (stdlib) | NumPy opt. | NumPy/SciPy | Native wheel | Built-in |

## When NOT to Use

- **Semantic / cross-lingual synonym matching**: `bm25-sieve` uses lexical BM25 and character-trigram overlap; if you need dense vector embeddings for paraphrases with zero token or subword overlap, use an embedding model.
- **Multi-million-document distributed search**: `bm25-sieve` scores in-memory or local directory corpora per call without a persistent inverted index daemon; use a dedicated search engine at cluster scale.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## License

Licensed under the **MIT** License. See [LICENSE](LICENSE) for full details.
