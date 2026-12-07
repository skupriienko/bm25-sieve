# curator-bm25-sieve

Zero-dependency BM25 + character-trigram TF-IDF exemplar stream sieve, local Markdown vault search, and age-weighted archival note resurfacer with a Pure Safe Rust core (`#![forbid(unsafe_code)]`), Python fallback parity, 9-command CLI, and stdio MCP server (`protocolVersion: 2026-07-28`).

## Core Capabilities

1. **Exemplar Stream Sieve (`filter_stream_by_exemplars`)**: BM25 + character-trigram TF-IDF cosine sieve trained on golden-standard exemplar texts to reject low-signal incoming items.
2. **Prometheus Vault Search (`search_prometheus_vault`)**: Fast local Markdown corpus search with snippet highlighting.
3. **Doppelganger Resurfacer (`resurface_doppelganger`)**: Age-weighted high-relevance archival note resurfacer for serendipitous synthesis.

## Architecture

- **Pure Safe Rust Worker (`rust/`)**: `curator-sieve-worker` with `#![forbid(unsafe_code)]` and zero external crates.
- **Python Package (`src/curator_bm25_sieve/`)**: Exact fallback parity (`CURATOR_DISABLE_RUST=1` forces pure Python), 9-command CLI (`cli.py`), and 8-tool stdio JSON-RPC 2.0 MCP server (`mcp_server.py`, 4 MiB line guard).
- **5-Tier Tests (`tests/`)**: `unit`, `property`, `mutation`, `fuzz`, and `integration`.

## License

MIT. See [LICENSE](LICENSE).
