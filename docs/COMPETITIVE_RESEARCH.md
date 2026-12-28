# Competitive Research: bm25-sieve

**Document Type:** BM25 Lexical Search & Local Vault Retrieval Ecosystem Analysis  
**Target System:** `bm25-sieve` — zero-dependency Python (`>=3.10`) + Pure Safe Rust (`#![forbid(unsafe_code)]`) BM25 + character-trigram TF-IDF exemplar sieve, Markdown vault scanner, and age-weighted archival note resurfacer.

---

## 1. Executive Summary

Local-first developers and AI agent workflows frequently need fast, deterministic lexical filtering and Markdown vault search without deploying a vector database or persistent search daemon. Four established options dominate Python lexical search: **`rank_bm25`**, **`bm25s`**, **`Tantivy` (`tantivy-py`)**, and **`SQLite FTS5`**.

Each excels at core inverted-index or matrix BM25 scoring. `bm25-sieve` occupies the specialized **zero-dependency curation and agent MCP** wedge: combining BM25 + character-trigram TF-IDF exemplar sieving, recursive `*.md` vault search with `<<term>>` snippet highlighting, age-weighted archival resurfacing (`resurface_doppelganger`), an optional zero-crate Safe Rust worker (`curator-sieve-worker`), and an 8-tool Stdio MCP server (`2026-07-28`).

---

## 2. Key Research Findings

1. **`bm25s` (~1.9k GitHub stars) accelerates Python BM25 via sparse-matrix vectorization.** Using NumPy/SciPy and optional memory-mapping, it runs orders of magnitude faster than naive pure-Python loops for medium-to-large RAG corpora.
   - Source: https://github.com/xhluca/bm25s
2. **`Tantivy` (~16.7k stars core, ~440 for `tantivy-py`) is the Rust equivalent of Apache Lucene.** Exposed to Python via PyO3, it delivers multi-threaded disk-based indexing and boolean/phrase/fuzzy queries for millions of documents.
   - Sources: https://github.com/quickwit-oss/tantivy , https://github.com/quickwit-oss/tantivy-py
3. **`rank_bm25` (`dorianbrown/rank_bm25`) remains a widely cited educational baseline.** It offers clean `BM25Okapi`, `BM25L`, and `BM25+` classes with minimal setup, though pure-Python loops slow down on large corpora.
   - Source: https://github.com/dorianbrown/rank_bm25
4. **`SQLite FTS5` ships built into Python's standard `sqlite3` module.** It provides zero-extra-dependency full-text search with relational filtering and internal BM25 relevance scoring inside a single file.
   - Source: https://www.sqlite.org/fts5.html
5. **Character-trigram TF-IDF complements word-level BM25 on noisy text.** Subword overlap captures typos, compound technical identifiers, and partial stems without requiring language-specific stemming libraries.
   - Source: https://en.wikipedia.org/wiki/Okapi_BM25
6. **Age-weighted resurfacing prevents knowledge-vault decay.** Filtering notes by `min_age_days` before scoring surfaces forgotten archival context that recency-biased feeds bury.
   - Source: https://docs.python.org/3/library/index.html

---

## 3. Competitor Profiles

### 3.1 `bm25s` (`xhluca/bm25s`)

- **Architecture:** Sparse-matrix vectorized BM25 library built on NumPy/SciPy with optional disk memory-mapping.
- **Strengths:** High Python retrieval throughput, low RAM footprint via mmap, and clean RAG framework integrations (~1.9k stars).
- **Gaps vs `bm25-sieve`:** Requires NumPy/SciPy; does not bundle a Markdown vault scanner, age-weighted resurfacer, or Stdio MCP server.
- **Source:** https://github.com/xhluca/bm25s

### 3.2 `Tantivy` / `tantivy-py` (`quickwit-oss`)

- **Architecture:** Disk-backed Rust full-text search engine inspired by Apache Lucene with PyO3 bindings.
- **Strengths:** Handles millions of documents with boolean, phrase, prefix, and fuzzy queries (~16.7k core stars).
- **Gaps vs `bm25-sieve`:** Requires upfront schema definition and native PyO3 wheel/compilation; no built-in exemplar sieve or MCP server.
- **Source:** https://github.com/quickwit-oss/tantivy

### 3.3 `rank_bm25` (`dorianbrown/rank_bm25`)

- **Architecture:** Lightweight Python implementation of `BM25Okapi`, `BM25L`, and `BM25+`.
- **Strengths:** Simple readable API ideal for small prototypes and educational experiments.
- **Gaps vs `bm25-sieve`:** No character-trigram fusion, no Rust worker, no Markdown scanner, and no CLI/MCP server.
- **Source:** https://github.com/dorianbrown/rank_bm25

### 3.4 `SQLite FTS5`

- **Architecture:** C full-text search virtual table extension built into SQLite / Python `sqlite3`.
- **Strengths:** Zero extra pip installs; combines SQL `WHERE` filters with `MATCH` queries in one persistent file.
- **Gaps vs `bm25-sieve`:** Requires managing a SQLite database file; no built-in age-weighted resurfacing, trigram cosine sieve, or MCP server.
- **Source:** https://www.sqlite.org/fts5.html

---

## 4. Multi-Dimensional Comparison Matrix

| Dimension | `bm25-sieve` | `rank_bm25` | `bm25s` | `Tantivy` | `SQLite FTS5` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **BM25 + char-trigram fusion** | Built-in | BM25 only | BM25 only | Fuzzy/BM25 | FTS5 BM25 |
| **Exemplar stream sieve** | Built-in | Custom | Custom | Custom | Custom |
| **Age-weighted resurfacer** | Built-in | No | No | Custom | Custom |
| **Markdown vault scanner** | Built-in | No | No | Schema req. | Custom |
| **Persistent disk index** | No (per-call) | No | mmap | Yes (Lucene) | Yes (SQLite) |
| **Safe Rust zero-crate worker** | Yes (stdio) | No | No | Rust + PyO3 | C extension |
| **Stdio MCP server (`2026-07-28`)** | 8 tools | No | No | No | No |
| **Runtime dependencies** | `0` (stdlib) | NumPy opt. | NumPy/SciPy | Native wheel | Built-in |
| **1:1 pure-Python fallback** | Yes | Python only | No | No | C only |

---

## 5. When Competitors Are Strictly Superior

- Choose **`Tantivy` (`tantivy-py`)** for multi-million-document persistent disk-indexed search with complex boolean/phrase queries.
- Choose **`bm25s`** for high-throughput vectorized BM25 inside Python RAG pipelines with memory-mapped indices.
- Choose **`SQLite FTS5`** when your data already lives in SQLite and needs combined SQL `WHERE` filtering and `MATCH` queries.
- Choose **`rank_bm25`** for minimal educational examples comparing `BM25Okapi`, `BM25L`, and `BM25+`.

---

## 6. Hybrid Retrieval Pipeline

1. Use **`bm25-sieve`** for zero-dependency stream filtering, local Markdown vault search, and `bm25-sieve-mcp` agent tools.
2. Promote growing multi-million-document corpora into **`Tantivy`** or **`SQLite FTS5`** when persistent inverted indices become necessary.
3. Combine with dense embeddings only when pure zero-overlap paraphrase matching is required.

---

## 7. Verification & Benchmark Posture

`bm25-sieve` publishes no fabricated competitor benchmarks. Local checks verify exact parity between `curator-sieve-worker` and `CURATOR_DISABLE_RUST=1` Python fallback via `bm25-sieve benchmark --iterations 200 --json`.

---

## 8. Verified Primary Sources

- https://github.com/xhluca/bm25s
- https://github.com/quickwit-oss/tantivy
- https://github.com/quickwit-oss/tantivy-py
- https://github.com/dorianbrown/rank_bm25
- https://www.sqlite.org/fts5.html
- https://en.wikipedia.org/wiki/Okapi_BM25

---

## 9. Maintenance & Re-Evaluation Triggers

- Re-evaluate `engine.py` scoring weights if new lightweight zero-dependency subword ranking methods emerge.
- Keep honest boundary notes that persistent cluster-scale search belongs in **Tantivy** or dedicated search engines.

---

## 10. Quick Subcommand Reference

| Subcommand | Purpose |
| :--- | :--- |
| `bm25-sieve sieve` | Exemplar-based stream filtering |
| `bm25-sieve scan-vault` | Recursive `*.md` search with `<<term>>` snippets |
| `bm25-sieve resurface` | Age-weighted archival note resurfacing |
| `bm25-sieve benchmark` | Safe Rust vs Python fallback timings |
| `bm25-sieve mcp` | Launch 8-tool Stdio MCP server |
