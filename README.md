# curator-bm25-sieve

[![CI](https://github.com/skupriienko/curator-bm25-sieve/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/curator-bm25-sieve/actions/workflows/ci.yml) ![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg) ![Safe Rust](https://img.shields.io/badge/rust-%23!%5Bforbid(unsafe__code)%5D-orange.svg) ![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20runtime-brightgreen.svg) ![MCP 2026-07-28](https://img.shields.io/badge/MCP-2026--07--28-purple.svg) ![License: MIT](https://img.shields.io/badge/license-MIT-green.svg) [![Try Live](https://img.shields.io/badge/Try%20Live-skupriienko.github.io%2F%23ai--lab-teal.svg)](https://skupriienko.github.io/#ai-lab)

Zero-dependency BM25 + character-trigram TF-IDF exemplar stream sieve, local Markdown vault search, and age-weighted archival note resurfacer.

## Why It Exists

High-volume text streams and personal/team Markdown vaults bury signal under noise, while vector databases add operational weight. `curator-bm25-sieve` delivers deterministic lexical + subword ranking in zero runtime dependencies.

## First-Principles Architecture

- **BM25 + Char-Trigram TF-IDF Sieve (`engine.py`, `rust_core`)**: Filters noisy document streams (`filter_stream_by_exemplars`) against positive/negative exemplar sets using combined BM25 and character-trigram cosine scoring.
- **Markdown Vault Scanner & Search**: Indexes local Markdown directories (`scan_markdown_vault`, `search_prometheus_vault`) with frontmatter awareness and zero external indexers.
- **Doppelganger Age-Weighted Resurfacer**: Surfaces forgotten archival notes (`resurface_doppelganger`) by balancing lexical relevance against temporal decay.
- **Pure Safe Rust Core (`curator_sieve_core`)**: Line-delimited JSON stdio worker with automatic pure-Python fallback parity.

## Installation

```bash
pip install "git+https://github.com/skupriienko/curator-bm25-sieve.git"

# Optional: build the Pure Safe Rust acceleration worker
cargo build --release --manifest-path rust/Cargo.toml
```

## CLI Quickstart

Available subcommands: `audit`, `benchmark`, `mcp`, `resurface`, `scan-vault`, `search`, `sieve`, `stats`, `verify-license`

```bash
curator-bm25-sieve --help
curator-bm25-sieve sieve --help
```

## Python API Quickstart

```python
from curator_bm25_sieve import filter_stream_by_exemplars

hits = filter_stream_by_exemplars(
    stream=[{"id": "1", "text": "BM25 lexical ranking for local markdown"}],
    exemplars=["lexical ranking markdown"],
)
print(hits)
```

## MCP Server Configuration

Expose this toolkit over stdio JSON-RPC 2.0 (`MCP 2026-07-28`) via `curator-bm25-sieve-mcp`.

Available MCP tools: `curator_filter_stream`, `curator_scan_markdown_vault`, `curator_search_vault`, `curator_resurface_doppelganger`, `curator_audit_bundle`, `curator_vault_stats`, `curator_benchmark`

```json
{
  "mcpServers": {
    "curator-bm25-sieve": {
      "command": "curator-bm25-sieve-mcp",
      "args": []
    }
  }
}
```

## License

Licensed under the **MIT** License. See [LICENSE](LICENSE) for full details.
