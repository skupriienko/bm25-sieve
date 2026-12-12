# Changelog

All notable changes to `bm25-sieve` are documented in this file.

## [1.0.2] - 2026-12-12

### Changed
- Standardized CI matrix, packaging floors, 5-tier smoke tests, and release hygiene.

## [1.0.1] - 2026-12-08

### Changed
- Renamed package from `curator-bm25-sieve` (`src/curator_bm25_sieve`) to `bm25-sieve` (`src/bm25_sieve`), updated CLI entry points (`bm25-sieve`, `bm25-sieve-mcp`), `pyproject.toml`, `SECURITY.md`, and all test imports.
- Bumped package, Rust crate (`curator_sieve_core`), and MCP server versions from `1.0.0` to `1.0.1`.
- Rewrote `pyproject.toml` description and `README.md` with pain-first framing, verified API/CLI/MCP examples, `Technical Architecture & Specialist Reference`, `When NOT to Use`, and `Maintainer` sections.
- Cleaned up test fixture wording across Rust tests, Python dispatch benchmarks, and unit tests.

### Added
- Added `examples/quickstart.py` end-to-end verification script.
- Added `docs/spec.md` technical specification.
