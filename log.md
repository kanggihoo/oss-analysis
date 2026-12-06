# Wiki Log

> Chronological record of wiki actions. Append-only.
> Format: `## [YYYY-MM-DD] action | subject`
> Actions: create, update, ingest, query, lint, archive, delete

## [2026-06-09] create | oss-analysis wiki initialized
- Created initial wiki structure under `/Users/kkh/Desktop/oss-analysis/wiki`.
- Domain: open-source codebase analysis and cross-project architecture knowledge.

## [2026-06-09] update | Rebuilt wiki structure for current workspace layout
- Confirmed current workspace roles: `repos/` for source checkouts, `artifacts/` for analyzer/external-baseline outputs, `reports/` for human-facing reports, `wiki/` for durable LLM-managed synthesis.
- Rebuilt `SCHEMA.md`, `index.md`, and `README.md` around the current layout.
- Created seed pages: [[oss-analysis-workspace]], [[workspace-boundaries]], [[llm-wiki-operating-model]], [[evidence-backed-analysis]], [[deepwiki-first-baseline]], [[how-to-update-this-wiki]].

## [2026-06-09] update | Workflow and wiki maintenance initialized
- Updated root `OSS_ANALYSIS_WORKFLOW.md` to match the canonical workspace layout and wiki ownership model.
- Added `scripts/wiki-lint.py` as the wiki health-check command referenced by the workflow.
- Verified wiki health with `python3 scripts/wiki-lint.py`: 0 issues, 0 warnings, 6 indexed pages.

## [2026-06-10] update | graphify overview and architecture notes
- Added [[graphify]] as a project overview based on `artifacts/graphify/deepwiki/pages-md/2-core-architecture.md` and verified source paths under `repos/graphify/`.
- Added [[graphify-knowledge-graph-pipeline]] as a reusable concept page for the detect/extract/build/dedup/cluster/analyze/report/export pipeline.
- Updated `index.md` to list 8 indexed pages.

## [2026-06-10] update | graphify LLM backend semantics
- Added [[graphify-llm-semantic-extraction]] based on `artifacts/graphify/deepwiki/pages-md/2.2-extraction-engine.md` and verified source paths under `repos/graphify/graphify/llm.py` and `repos/graphify/graphify/__main__.py`.
- Updated [[graphify]] and [[graphify-knowledge-graph-pipeline]] with links to the LLM backend page.
- Updated `index.md` to list 9 indexed pages.

## [2026-06-10] update | graphify graph analysis process
- Added [[graphify-graph-analysis]] based on `artifacts/graphify/deepwiki/pages-md/2.4-graph-analysis.md` and verified implementation paths under `repos/graphify/graphify/analyze.py`, `repos/graphify/graphify/affected.py`, and related tests.
- Updated [[graphify]] and [[graphify-knowledge-graph-pipeline]] with links to the graph analysis page.
- Updated `index.md` to list 10 indexed pages.

## [2026-06-10] update | graphify report generation process
- Added [[graphify-report-generation]] based on `artifacts/graphify/deepwiki/pages-md/2.5-report-generation.md` and verified implementation paths under `repos/graphify/graphify/report.py`, `repos/graphify/graphify/__main__.py`, and `repos/graphify/tests/test_report.py`.
- Updated [[graphify]], [[graphify-knowledge-graph-pipeline]], and [[graphify-graph-analysis]] with links to the report generation page.
- Updated `index.md` to list 11 indexed pages.

## [2026-06-10] update | graphify export and visualization
- Added [[graphify-export-and-visualization]] based on `deepwiki-ko/graphify/3-export-and-visualization.md` and verified implementation paths under `repos/graphify/graphify/export.py`, `repos/graphify/graphify/tree_html.py`, `repos/graphify/graphify/callflow_html.py`, `repos/graphify/graphify/wiki.py`, and `repos/graphify/graphify/__main__.py`.
- Updated [[graphify]], [[graphify-knowledge-graph-pipeline]], [[graphify-report-generation]], and [[graphify-graph-analysis]] with links to the export/visualization page.
- Updated `index.md` to list 12 indexed pages.

## [2026-06-10] update | graphify CLI reference
- Added [[graphify-cli-reference]] based on `artifacts/graphify/deepwiki/pages-md/4.1-cli-reference.md` and verified implementation paths under `repos/graphify/graphify/__main__.py`, `repos/graphify/graphify/skill.md`, `repos/graphify/graphify/querylog.py`, and `repos/graphify/graphify/benchmark.py`.
- Verified the current CLI shape with `python3 -m graphify --help` from `repos/graphify`.
- Updated [[graphify]], [[graphify-knowledge-graph-pipeline]], [[graphify-report-generation]], [[graphify-graph-analysis]], and [[graphify-export-and-visualization]] with links to the CLI page.
- Updated `index.md` to list 13 indexed pages.

## [2026-06-10] update | graphify extract/query mechanics
- Added [[graphify-extract-query-mechanics]] based on source-verified behavior in `repos/graphify/graphify/__main__.py`, `repos/graphify/graphify/serve.py`, `repos/graphify/graphify/llm.py`, and `repos/graphify/graphify/extract.py`.
- Recorded the distinction between code-only AST extraction, semantic LLM extraction for docs/papers/images, `cluster-only` placeholder labels without backend, and query's lexical scoring plus BFS/DFS traversal.
- Updated [[graphify]], [[graphify-cli-reference]], [[graphify-knowledge-graph-pipeline]], and [[graphify-llm-semantic-extraction]] with links to the new page.
- Updated `index.md` to list 14 indexed pages.

## [2026-06-10] update | graphify agent skill integration
- Added [[graphify-agent-skill-integration]] based on `deepwiki-ko/graphify/4.4-claude-code-skill-integration.md` and verified Codex-specific implementation paths under `repos/graphify/graphify/__main__.py`, `repos/graphify/graphify/skill-codex.md`, `repos/graphify/graphify/skills/codex/references/`, and `repos/graphify/graphify/always_on/agents-md.md`.
- Recorded the distinction between graphify Python LLM backends and host-agent LLM work for docs/images semantic extraction and community naming.
- Clarified that current Codex `.codex/hooks.json` registers `graphify hook-check`, but `hook-check` is a no-op and guidance comes from `AGENTS.md` plus the skill.
- Updated [[graphify]], [[graphify-cli-reference]], [[graphify-extract-query-mechanics]], and [[graphify-llm-semantic-extraction]] with links to the new page.
- Updated `index.md` to list 15 indexed pages.

## [2026-06-10] update | claude-code-history-viewer DeepWiki baseline and overview
- Extracted DeepWiki baseline for `jhlee0409/claude-code-history-viewer` into `artifacts/claude-code-history-viewer/deepwiki/` with 51/51 pages matched and 0 missing pages.
- Cloned local source into `repos/claude-code-history-viewer/` at commit `9d86b46e0312b1533d24875cf35b33ebacf9723b`.
- Added source-verified reports: `reports/claude-code-history-viewer/overview.md` and `reports/claude-code-history-viewer/deepwiki-comparison.md`.
- Added [[claude-code-history-viewer]] project page and updated `index.md` to list 16 indexed pages.

## [2026-06-10] update | codeburn domain terminology
- Updated local checkout `repos/codeburn/` to commit `f1bf7a197bb38e70cc71cf1905bfa5cbd92c1cc3` for source verification.
- Added [[codeburn-domain-terminology]] based on DeepWiki `artifacts/codeburn/deepwiki/pages-md/1.2-key-concepts-and-terminology.md` and verified implementation paths under `repos/codeburn/src/types.ts`, `repos/codeburn/src/providers/types.ts`, `repos/codeburn/src/providers/index.ts`, `repos/codeburn/src/parser.ts`, `repos/codeburn/src/classifier.ts`, `repos/codeburn/src/optimize.ts`, `repos/codeburn/src/config.ts`, and `repos/codeburn/src/plan-usage.ts`.
- Updated `index.md` to list 17 indexed pages.

## [2026-06-10] update | tokscale architecture structure
- Added [[tokscale]] project page based on `artifacts/tokscale/deepwiki/pages-md/2-architecture.md` and Korean translation `deepwiki-ko/tokscale/2-architecture.md`.
- Source-verified architecture claims against `repos/tokscale/Cargo.toml`, `repos/tokscale/crates/tokscale-core/src/lib.rs`, `repos/tokscale/crates/tokscale-core/src/clients.rs`, `repos/tokscale/crates/tokscale-core/src/scanner.rs`, `repos/tokscale/crates/tokscale-core/src/aggregator.rs`, `repos/tokscale/crates/tokscale-core/src/pricing/mod.rs`, `repos/tokscale/crates/tokscale-cli/src/main.rs`, `repos/tokscale/crates/tokscale-cli/src/tui/data/mod.rs`, `repos/tokscale/packages/cli/package.json`, `repos/tokscale/packages/frontend/package.json`, `repos/tokscale/packages/frontend/src/lib/db/schema.ts`, and `repos/tokscale/packages/frontend/src/app/api/submit/route.ts` at commit `aebe4ea8b9a80d84cb2ff0e3b3472db9ac34051d`.
- Updated `index.md` to list 18 indexed pages.

## [2026-06-10] update | codeburn architecture structure
- Added [[codeburn]] project page based on `artifacts/codeburn/deepwiki/pages-md/2-core-architecture.md` and Korean translation `deepwiki-ko/codeburn/2-core-architecture.md`.
- Source-verified architecture claims against `repos/codeburn/package.json`, `repos/codeburn/src/cli.ts`, `repos/codeburn/src/main.ts`, `repos/codeburn/src/providers/types.ts`, `repos/codeburn/src/providers/index.ts`, `repos/codeburn/src/parser.ts`, `repos/codeburn/src/classifier.ts`, `repos/codeburn/src/models.ts`, `repos/codeburn/src/day-aggregator.ts`, `repos/codeburn/src/daily-cache.ts`, `repos/codeburn/src/usage-aggregator.ts`, `repos/codeburn/src/menubar-json.ts`, `repos/codeburn/src/dashboard.tsx`, `repos/codeburn/src/format.ts`, and `repos/codeburn/src/mcp/server.ts` at commit `f1bf7a197bb38e70cc71cf1905bfa5cbd92c1cc3`.
- Recorded DeepWiki drift notes: `src/cli.ts` is currently a launcher, `hydrateCache()` lives in `src/usage-aggregator.ts`, and `DailyCache` defaults to `~/.cache/codeburn/daily-cache.json`.
- Updated `index.md` to list 19 indexed pages.

## [2026-06-10] update | tokscale data flow pipeline
- Added [[tokscale-data-flow-pipeline]] based on `artifacts/tokscale/deepwiki/pages-md/2.2-data-flow-pipeline.md`.
- Source-verified the local-first ETL path against `repos/tokscale/crates/tokscale-core/src/clients.rs`, `repos/tokscale/crates/tokscale-core/src/scanner.rs`, `repos/tokscale/crates/tokscale-core/src/sessions/mod.rs`, `repos/tokscale/crates/tokscale-core/src/sessions/codex.rs`, `repos/tokscale/crates/tokscale-core/src/message_cache.rs`, `repos/tokscale/crates/tokscale-core/src/pricing/lookup.rs`, `repos/tokscale/crates/tokscale-core/src/aggregator.rs`, `repos/tokscale/crates/tokscale-core/src/lib.rs`, `repos/tokscale/crates/tokscale-cli/src/commands/wrapped.rs`, `repos/tokscale/crates/tokscale-cli/src/tui/data/mod.rs`, and `repos/tokscale/packages/frontend/src/app/api/submit/route.ts` at commit `aebe4ea8b9a80d84cb2ff0e3b3472db9ac34051d`.
- Updated [[tokscale]] with a cross-link to the pipeline page and updated `index.md` to list 20 indexed pages.

## [2026-06-10] update | codeburn data ingestion and caching
- Added [[codeburn-data-ingestion-and-caching]] based on `artifacts/codeburn/deepwiki/pages-md/2.1-data-ingestion-and-parsing-pipeline.md`.
- Source-verified discovery, file reading, large JSONL line parsing, turn grouping, session cache, and daily cache behavior against `repos/codeburn/src/fs-utils.ts`, `repos/codeburn/src/parser.ts`, `repos/codeburn/src/session-cache.ts`, `repos/codeburn/src/daily-cache.ts`, `repos/codeburn/src/cli-date.ts`, `repos/codeburn/src/providers/types.ts`, and `repos/codeburn/src/providers/index.ts` at commit `f1bf7a197bb38e70cc71cf1905bfa5cbd92c1cc3`.
- Recorded the current-source correction that `readSessionFile()` uses a 128MB whole-file cap while `readSessionLines()` is the 2GB streaming path; the DeepWiki 8MB tier description is not current for this checkout.
- Updated [[codeburn]] with a cross-link to the focused deep dive and updated `index.md` to list 21 indexed pages.

## [2026-06-10] update | tokscale rust core processing layer
- Added [[tokscale-rust-core-processing-layer]] based on `artifacts/tokscale/deepwiki/pages-md/3.4.1-core-architecture-and-napi-integration.md`.
- Source-verified the Rust core hierarchy against `repos/tokscale/Cargo.toml`, `repos/tokscale/crates/tokscale-core/Cargo.toml`, `repos/tokscale/crates/tokscale-cli/Cargo.toml`, `repos/tokscale/crates/tokscale-core/src/lib.rs`, `repos/tokscale/crates/tokscale-core/src/clients.rs`, `repos/tokscale/crates/tokscale-core/src/scanner.rs`, `repos/tokscale/crates/tokscale-core/src/sessions/mod.rs`, `repos/tokscale/crates/tokscale-core/src/message_cache.rs`, `repos/tokscale/crates/tokscale-core/src/pricing/mod.rs`, `repos/tokscale/crates/tokscale-core/src/pricing/lookup.rs`, `repos/tokscale/crates/tokscale-core/src/aggregator.rs`, `repos/tokscale/packages/cli/src/index.ts`, `repos/tokscale/packages/cli/package.json`, and `repos/tokscale/.github/workflows/build-native.yml` at commit `aebe4ea8b9a80d84cb2ff0e3b3472db9ac34051d`.
- Recorded current-source correction: DeepWiki's NAPI native-addon bridge claim is stale for this checkout; current production packaging is an npm wrapper that locates and spawns a platform-specific standalone `tokscale-cli` Rust binary using `tokscale-core` as an `rlib` dependency.
- Updated [[tokscale]] and [[tokscale-data-flow-pipeline]] with cross-links and updated `index.md` to list 22 indexed pages.

## [2026-06-10] update | codeburn turn classification engine
- Added [[codeburn-turn-classification-engine]] based on `artifacts/codeburn/deepwiki/pages-md/2.2-turn-classification-engine.md`.
- Source-verified deterministic turn classification against `repos/codeburn/src/classifier.ts`, `repos/codeburn/src/bash-utils.ts`, `repos/codeburn/src/parser.ts`, and `repos/codeburn/src/types.ts` at commit `f1bf7a197bb38e70cc71cf1905bfa5cbd92c1cc3`.
- Recorded the distinction between category classification, which primarily uses tool-set and user-message regex rules, and bash command breakdown, which stores extracted command base names for reporting.
- Updated [[codeburn]] with a cross-link to the focused deep dive and updated `index.md` to list 23 indexed pages.

## [2026-06-10] update | codeburn pricing and currency resolution
- Added [[codeburn-pricing-and-currency-resolution]] based on `artifacts/codeburn/deepwiki/pages-md/2.3-pricing-and-cost-calculation.md`.
- Source-verified model price source/caching and FX source/caching against `repos/codeburn/package.json`, `repos/codeburn/scripts/bundle-litellm.mjs`, `repos/codeburn/src/models.ts`, `repos/codeburn/src/currency.ts`, `repos/codeburn/src/config.ts`, `repos/codeburn/src/fetch-utils.ts`, `repos/codeburn/src/parser.ts`, `repos/codeburn/src/session-cache.ts`, `repos/codeburn/src/daily-cache.ts`, and `repos/codeburn/src/main.ts` at commit `f1bf7a197bb38e70cc71cf1905bfa5cbd92c1cc3`.
- Recorded current-source distinctions: runtime model price fetch uses LiteLLM GitHub JSON, build-time fallback generation uses models.dev/OpenRouter, model pricing cache respects `CODEBURN_CACHE_DIR`, exchange-rate cache is fixed under `~/.cache/codeburn/exchange-rate.json`, and currency preference is stored under `~/.config/codeburn/config.json`.
- Updated [[codeburn]] with a cross-link to the focused deep dive and updated `index.md` to list 24 indexed pages.

## [2026-06-10] update | tokscale session parsing and source cache
- Added [[tokscale-session-parsing-and-source-cache]] based on `artifacts/tokscale/deepwiki/pages-md/3.4.2-session-parsing-and-data-sources.md`.
- Source-verified client registry, scanner source discovery, source-message cache/fingerprinting, Codex incremental JSONL parsing, Claude Code sidechain/subagent handling, OpenCode/Kilo SQLite parsing, Cursor CSV format detection, and Gemini JSON/JSONL fallback against `repos/tokscale/crates/tokscale-core/src/clients.rs`, `repos/tokscale/crates/tokscale-core/src/scanner.rs`, `repos/tokscale/crates/tokscale-core/src/sessions/mod.rs`, `repos/tokscale/crates/tokscale-core/src/sessions/claudecode.rs`, `repos/tokscale/crates/tokscale-core/src/sessions/codex.rs`, `repos/tokscale/crates/tokscale-core/src/sessions/opencode.rs`, `repos/tokscale/crates/tokscale-core/src/sessions/cursor.rs`, `repos/tokscale/crates/tokscale-core/src/sessions/gemini.rs`, `repos/tokscale/crates/tokscale-core/src/sessions/kilo.rs`, `repos/tokscale/crates/tokscale-core/src/message_cache.rs`, and `repos/tokscale/crates/tokscale-core/src/lib.rs` at commit `aebe4ea8b9a80d84cb2ff0e3b3472db9ac34051d`.
- Recorded the current-source correction that `SourceFingerprint` includes sampled hashes plus a full SHA-256 content hash, and that Codex receives a special append-only incremental parse path while most other sources use fingerprint hit/miss caching.
- Updated [[tokscale]], [[tokscale-data-flow-pipeline]], [[tokscale-rust-core-processing-layer]], and `index.md` to cross-link the focused deep dive and list 25 indexed pages.

## [2026-06-10] update | tokscale pricing cost and cache
- Added [[tokscale-pricing-cost-and-cache]] based on `artifacts/tokscale/deepwiki/pages-md/3.4.3-pricing-system.md`.
- Source-verified pricing source fetch, custom/Cursor overrides, model lookup, cost calculation, pricing dataset cache, stale-cache fallback, and in-memory lookup cache against `repos/tokscale/crates/tokscale-core/src/pricing/mod.rs`, `repos/tokscale/crates/tokscale-core/src/pricing/cache.rs`, `repos/tokscale/crates/tokscale-core/src/pricing/litellm.rs`, `repos/tokscale/crates/tokscale-core/src/pricing/openrouter.rs`, `repos/tokscale/crates/tokscale-core/src/pricing/models_dev.rs`, `repos/tokscale/crates/tokscale-core/src/pricing/custom.rs`, `repos/tokscale/crates/tokscale-core/src/pricing/lookup.rs`, `repos/tokscale/crates/tokscale-core/src/pricing/aliases.rs`, `repos/tokscale/crates/tokscale-core/src/paths.rs`, `repos/tokscale/crates/tokscale-core/src/lib.rs`, `repos/tokscale/crates/tokscale-cli/src/main.rs`, and `repos/tokscale/README.md` at commit `aebe4ea8b9a80d84cb2ff0e3b3472db9ac34051d`.
- Recorded the current-source correction that Tokscale now fetches three external pricing datasets—LiteLLM, OpenRouter, and models.dev—while Cursor prices are internal static overrides and custom prices are local exact overrides.
- Updated [[tokscale]], [[tokscale-data-flow-pipeline]], [[tokscale-rust-core-processing-layer]], and `index.md` to cross-link the focused deep dive and list 27 indexed pages; also indexed the pre-existing [[codeburn-day-aggregation-and-caching]] page to restore wiki-lint consistency.

## [2026-06-10] update | codeburn day aggregation and caching
- Added/verified [[codeburn-day-aggregation-and-caching]] based on `artifacts/codeburn/deepwiki/pages-md/2.4-day-aggregation-and-caching.md`.
- Source-verified day bucketing, `DailyEntry`/`DailyCache` shape, cache hydration, retention, atomic writes, period rollup, menubar/status/MCP integration, and export differences against `repos/codeburn/src/day-aggregator.ts`, `repos/codeburn/src/daily-cache.ts`, `repos/codeburn/src/usage-aggregator.ts`, `repos/codeburn/src/menubar-json.ts`, `repos/codeburn/src/export.ts`, `repos/codeburn/src/currency.ts`, and `repos/codeburn/src/types.ts` at commit `f1bf7a197bb38e70cc71cf1905bfa5cbd92c1cc3`.
- Recorded current-source corrections: `DAILY_CACHE_VERSION` is now 8, minimum supported version is 8, `CODEBURN_CACHE_DIR` overrides the daily-cache path, process-local lock chain is distinct from cross-process atomic rename safety, and export rows are built from `ProjectSummary[]` rather than reading `daily-cache.json` directly.
- Updated [[codeburn]] with a cross-link to the focused deep dive and confirmed `index.md` lists 27 indexed pages.

## [2026-06-10] update | codeburn optimization engine
- Added [[codeburn-optimization-engine]] based on `artifacts/codeburn/deepwiki/pages-md/3.3-optimization-engine-(codeburn-optimize).md`.
- Source-verified `codeburn optimize` command flow, Claude JSONL scanner, `ScanData` extraction, detector order, MCP schema-tax costing, ghost entity detection, low-worth/context-heavy/outlier detectors, health scoring, trend logic, urgency sorting, rendering, and context-budget utility boundaries against `repos/codeburn/src/main.ts`, `repos/codeburn/src/optimize.ts`, `repos/codeburn/src/context-budget.ts`, `repos/codeburn/src/providers/index.ts`, `repos/codeburn/src/parser.ts`, and `repos/codeburn/src/types.ts` at commit `f1bf7a197bb38e70cc71cf1905bfa5cbd92c1cc3`.
- Recorded current-source corrections: DeepWiki line ranges are stale, current detector set is broader than the DeepWiki page, unused-MCP logic is date-range/config-aware rather than a fixed 30-day rule, and `context-budget.ts` is an exported utility not directly invoked by `scanAndDetect()`.
- Updated [[codeburn]] with a cross-link to the focused deep dive and updated `index.md` to list 28 indexed pages.

## [2026-06-11] update | tokscale report generation and aggregation
- Added [[tokscale-report-generation-and-aggregation]] based on `artifacts/tokscale/deepwiki/pages-md/3.4.4-report-generation-and-aggregation.md`.
- Source-verified model/month/hour report entrypoints, `GroupBy` variants, core graph aggregation, TUI `DataLoader::aggregate_messages()`, wrapped PNG summary generation, intensity/streak logic, and source-message cache boundary against `repos/tokscale/crates/tokscale-core/src/aggregator.rs`, `repos/tokscale/crates/tokscale-core/src/lib.rs`, `repos/tokscale/crates/tokscale-core/src/message_cache.rs`, `repos/tokscale/crates/tokscale-cli/src/main.rs`, `repos/tokscale/crates/tokscale-cli/src/tui/data/mod.rs`, and `repos/tokscale/crates/tokscale-cli/src/commands/wrapped.rs` at commit `aebe4ea8b9a80d84cb2ff0e3b3472db9ac34051d`.
- Recorded current-source corrections: current report code is not centered on a single `finalize_report()` function, `GroupBy` now includes `Session` and `ClientSession`, and graph intensity differs by surface (`u8` 0-4 in core/wrapped versus `f64` 0.0-1.0 in TUI).
- Updated [[tokscale]], [[tokscale-data-flow-pipeline]], [[tokscale-pricing-cost-and-cache]], and `index.md` to cross-link the focused deep dive and list 29 indexed pages.

## [2026-06-11] update | codeburn subscription plans and currency
- Added [[codeburn-subscription-plans-and-currency]] based on `artifacts/codeburn/deepwiki/pages-md/3.5-subscription-plans-and-currency.md`.
- Source-verified provider-keyed plan config, preset monthly USD budgets, `codeburn plan` command behavior, reset-day billing period, median-daily projection, multiple provider-scoped usage calculation, plan JSON currency conversion, FX fetch/cache/validation, rounding boundaries, and subscription-covered proxy cost attribution against `repos/codeburn/src/config.ts`, `repos/codeburn/src/plans.ts`, `repos/codeburn/src/plan-usage.ts`, `repos/codeburn/src/currency.ts`, `repos/codeburn/src/main.ts`, `repos/codeburn/src/export.ts`, `repos/codeburn/src/types.ts`, and `repos/codeburn/src/parser.ts` at commit `f1bf7a197bb38e70cc71cf1905bfa5cbd92c1cc3`.
- Recorded current-source corrections: current config prefers provider-keyed `plans` over legacy `plan`, `claude-max` displays as `Claude Max 20x`, plan budgets are stored in USD and converted only at report/status/export boundaries, and exchange-rate cache remains fixed under `~/.cache/codeburn/exchange-rate.json`.
- Updated [[codeburn]] with a cross-link to the focused deep dive and updated `index.md` to list 30 indexed pages.

## [2026-06-11] update | codeburn provider plugin system
- Added [[codeburn-provider-plugin-system]] based on `artifacts/codeburn/deepwiki/pages-md/4-provider-plugin-system.md`.
- Source-verified provider interface shape, `ParsedProviderCall` schema, core provider registry, optional lazy provider loaders, `discoverAllSessions()` provider filtering, `parseProviderSources()` cache/dedup/date-filter integration, SQLite provider shim/parser, and representative Codex/Cursor/OpenCode/Antigravity behavior against `repos/codeburn/src/providers/types.ts`, `repos/codeburn/src/providers/index.ts`, `repos/codeburn/src/providers/codex.ts`, `repos/codeburn/src/providers/cursor.ts`, `repos/codeburn/src/providers/opencode.ts`, `repos/codeburn/src/providers/antigravity.ts`, `repos/codeburn/src/providers/sqlite-session-parser.ts`, `repos/codeburn/src/sqlite.ts`, `repos/codeburn/src/parser.ts`, and `repos/codeburn/tests/provider-registry.test.ts` at commit `f1bf7a197bb38e70cc71cf1905bfa5cbd92c1cc3`.
- Recorded current-source corrections: the registry is larger than DeepWiki's provider list, SQLite integration now uses `node:sqlite` rather than `better-sqlite3`, `providers` exports only core providers while `getAllProviders()` includes lazy providers, Cursor uses workspace mapping plus orphan sources, and Antigravity includes statusline plus RPC/cache paths.
- Updated [[codeburn]] with a cross-link to the focused deep dive and updated `index.md` to list 32 indexed pages.
- Added `cli`, `terminal`, and `commands` to `wiki/SCHEMA.md` tag taxonomy because the follow-up wiki-lint surfaced those pre-existing tags on [[tokscale-cli-terminal-commands]].

## [2026-06-11] update | codeburn codex provider
- Added [[codeburn-codex-provider]] based on `artifacts/codeburn/deepwiki/pages-md/4.3-other-providers-(codex-copilot-opencode-piomp-and-more).md`, focused on the Codex provider rather than all secondary providers.
- Source-verified Codex provider registry membership, `CODEX_HOME`/`~/.codex` discovery, `sessions/YYYY/MM/DD/rollout-*.jsonl` scan, large `session_meta` handling, streaming JSONL parser, tool normalization, `last_token_usage` vs `total_token_usage` handling, cached-token subtraction, cost calculation, fork replay deduplication, Codex-specific `codex-results.json` cache, and test-backed edge cases against `repos/codeburn/src/providers/codex.ts`, `repos/codeburn/src/codex-cache.ts`, `repos/codeburn/src/fs-utils.ts`, `repos/codeburn/src/parser.ts`, `repos/codeburn/src/providers/index.ts`, `repos/codeburn/tests/providers/codex.test.ts`, and `repos/codeburn/tests/provider-registry.test.ts` at commit `f1bf7a197bb38e70cc71cf1905bfa5cbd92c1cc3`.
- Recorded current-source corrections: DeepWiki's cumulative-delta summary is incomplete because `last_token_usage` is preferred, Codex cache stores project plus parsed calls in cache version 3, fork dedup uses parent namespace plus cumulative token breakdown, and DeepWiki line ranges are stale for the current checkout.
- Attempted `pnpm exec vitest run tests/providers/codex.test.ts tests/provider-registry.test.ts`; it failed because `vitest` is not installed in the checkout (`node_modules/.bin/vitest` missing), so this update is source/test-file inspected rather than locally test-executed.
- Updated [[codeburn]] and [[codeburn-provider-plugin-system]] with cross-links and updated `index.md` to list 33 indexed pages.

## [2026-06-11] update | codeburn report status export commands
- Added [[codeburn-report-status-export-commands]] based on `artifacts/codeburn/deepwiki/pages-md/3.2-report-status-and-export-commands.md`.
- Source-verified the launcher-vs-command split, `report --format json`, `status` terminal/json/menubar-json paths, `today`/`month` JSON shortcuts, export period construction, CSV directory output, JSON export schema, currency loading/rounding, CSV injection guard, and overwrite safety against `repos/codeburn/src/cli.ts`, `repos/codeburn/src/main.ts`, `repos/codeburn/src/export.ts`, `repos/codeburn/src/format.ts`, `repos/codeburn/src/currency.ts`, `repos/codeburn/src/usage-aggregator.ts`, `repos/codeburn/src/menubar-json.ts`, `repos/codeburn/tests/export.test.ts`, `repos/codeburn/tests/menubar-json.test.ts`, `repos/codeburn/tests/cli-status-menubar.test.ts`, and `repos/codeburn/tests/cli-export-date-range.test.ts` at commit `f1bf7a197bb38e70cc71cf1905bfa5cbd92c1cc3`.
- Recorded current-source corrections: current command logic lives in `src/main.ts` rather than `src/cli.ts`, `report` defaults to TUI and needs `--format json` for JSON, status terminal and JSON report use different date attribution boundaries, CSV export uses a `.codeburn-export` marker guard, JSON export uses a schema-marker overwrite guard, and export output includes `README.txt` plus `summary.csv`.
- Verified actual CLI help after `npm ci` with `npx tsx src/main.ts --help`, `report --help`, `status --help`, and `export --help`; the help commands succeeded while Node printed `DEP0205 module.register()` deprecation warnings through the `tsx` path.
- Ran `npm exec vitest -- run tests/export.test.ts tests/menubar-json.test.ts tests/cli-status-menubar.test.ts tests/cli-export-date-range.test.ts`: 4 test files / 24 tests passed.
- Updated [[codeburn]] with a cross-link and updated `index.md` to list 34 indexed pages.

## [2026-06-11] update | tokscale CLI terminal commands
- Added [[tokscale-cli-terminal-commands]] based on DeepWiki `artifacts/tokscale/deepwiki/pages-md/3.2-commands-reference.md` and source-verified current `clap` command definitions/help output against `repos/tokscale/crates/tokscale-cli/src/main.rs`, `repos/tokscale/crates/tokscale-core/src/clients.rs`, `repos/tokscale/crates/tokscale-core/src/lib.rs`, npm wrapper packages, and README at commit `aebe4ea8b9a80d84cb2ff0e3b3472db9ac34051d`.
- Recorded current-source corrections: canonical client filtering is `--client/-c` while legacy boolean client flags are hidden deprecated compatibility flags; current command surface includes additional commands such as `qr`, `usage`, `codex`, `antigravity`, `trae`, `warp`, `delete-submitted-data`, and `time-metrics` beyond the DeepWiki table; current provider filter accepts `custom`, `litellm`, `openrouter`, and `models.dev`.
- Updated [[tokscale]], [[tokscale-report-generation-and-aggregation]], and `index.md` to cross-link the command reference; `scripts/wiki-lint.py` currently reports 34 indexed pages.

## [2026-06-11] update | Open-source analysis judgment model
- Added [[open-source-analysis-judgment-model]] as the shared lens for turning source-verified repo analysis into `Taste Notes`, `stealable-pattern-*` concept pages, and future `comparisons/` pages.
- Updated [[llm-wiki-operating-model]] with the judgment accumulation layer.
- Updated `wiki/SCHEMA.md` with `judgment` and `pattern` tags plus the default `Taste Notes` dimensions: `Responsibility Boundaries`, `Architecture Decision Taste`, `Trade-offs / Risks`, `Stealable Patterns`, and `Comparison Hooks`.
- Recorded the agreed exclusions from default wiki sections: `Quality Signals`, `First Meaningful Success`, `Prompt / Intent Review`, and a separate `Taste Rubric` file.
- Updated `index.md` to list 36 indexed pages.
- Verified wiki health with `python3 scripts/wiki-lint.py`: 0 issues, 0 warnings, 36 indexed pages.

## [2026-06-14] update | career-ops project structure and setup
- Added [[career-ops]] based on DeepWiki overview/setup/config/examples pages and source verification against `repos/career-ops` at commit `57b34c07e01cd106528936398507e1b4552ca295`.
- Source-verified setup and architecture claims against `repos/career-ops/README.md`, `repos/career-ops/AGENTS.md`, `repos/career-ops/DATA_CONTRACT.md`, `repos/career-ops/package.json`, `repos/career-ops/doctor.mjs`, `repos/career-ops/scaffolder/bin/cli.mjs`, `repos/career-ops/config/profile.example.yml`, `repos/career-ops/templates/portals.example.yml`, `repos/career-ops/modes/_shared.md`, `repos/career-ops/modes/auto-pipeline.md`, `repos/career-ops/modes/oferta.md`, `repos/career-ops/scan.mjs`, `repos/career-ops/generate-pdf.mjs`, `repos/career-ops/generate-latex.mjs`, `repos/career-ops/merge-tracker.mjs`, and `repos/career-ops/dashboard/main.go`.
- Verified current cold-start signal with `node doctor.mjs --json`: onboarding needed in the analysis checkout because `cv.md`, `config/profile.yml`, `modes/_profile.md`, and `portals.yml` are absent; Playwright MCP warning is reported.
- Updated `index.md` to list 37 indexed pages.

## [2026-06-15] update | graphify coding query practices
- Added [[graphify-query-practices-for-coding]] based on source verification against `repos/graphify/graphify/serve.py`, `repos/graphify/graphify/__main__.py`, `repos/graphify/graphify/querylog.py`, `repos/graphify/graphify/skill.md`, `repos/graphify/tools/skillgen/fragments/references/query/cli.md`, and installed Codex skill files under `/Users/kkh/.codex/skills/graphify/`.
- Recorded the current CLI behavior verified with `uv run python -m graphify --help` at `repos/graphify` commit `8a04560`: `query` is lexical seed selection plus BFS/DFS traversal, while coding-work prompts should ask the AI to expand Korean/abstract intent into actual graph node label/source_file vocabulary before running `graphify query`.
- Updated [[graphify]], [[graphify-cli-reference]], and [[graphify-extract-query-mechanics]] with cross-links to the focused query-practices page.
- Updated `index.md` to list 38 indexed pages.


## [2026-06-15] update | Understand-Anything source-verified analysis
- Added [[Understand-Anything]] based on Gemini baseline artifacts and source verification against `repos/Understand-Anything` at commit `7a3b7511b26a1816be3b6cc5683b34779e0abce9`.
- Wrote reports: `reports/Understand-Anything/overview.md`, `architecture.md`, `pipeline.md`, `core.md`, `dashboard.md`, and `gemini-baseline-comparison.md`.
- Source-verified pipeline/core/dashboard claims against `understand-anything-plugin/skills/*`, `agents/*`, `hooks/*`, `packages/core/src/*`, and `packages/dashboard/*`.
- Verified commands after `pnpm install --frozen-lockfile`: core build/test, skill build, dashboard build, root tests, and lint all succeeded; dashboard build emitted a large ELK chunk warning.
- Updated `index.md` to list 39 indexed pages.

## [2026-06-17] update | claude-devtools 1차 core wiki ingestion
- Added [[claude-devtools]], [[claude-devtools-electron-process-and-ipc]], [[claude-devtools-session-discovery-and-jsonl-parsing]], and [[claude-devtools-context-token-and-session-analysis]].
- Wrote follow-up plan: `reports/claude-devtools/wiki-ingestion-plan.md` with 0차 status, 1차 completed scope, and 2차~5차 goal roadmap.
- Source-verified against `repos/claude-devtools` at commit `16cc3c87c1e4d0e08ee101fb52dad1b85dbbe48a` / `v0.5.0`; key paths included `src/main/index.ts`, `src/main/ipc/sessions.ts`, `src/main/services/infrastructure/ServiceContext.ts`, `ServiceContextRegistry.ts`, `DataCache.ts`, `src/main/services/discovery/ProjectScanner.ts`, `SubagentResolver.ts`, `src/main/services/parsing/SessionParser.ts`, `MessageClassifier.ts`, `src/main/services/analysis/ChunkBuilder.ts`, `ConversationGroupBuilder.ts`, `src/main/utils/jsonl.ts`, `pathDecoder.ts`, `src/preload/index.ts`, `src/shared/types/api.ts`, `src/renderer/store/index.ts`, `src/renderer/types/contextInjection.ts`, and `src/renderer/utils/contextTracker.ts`.
- Recorded current-source corrections: no standalone `SessionAnalyzer.ts`, cost metrics do not currently compute actual USD pricing, encoded path decode is lossy and prefers `cwd`, session detail IPC strips raw messages, and `DataCache` is in-memory LRU/TTL with fingerprint invalidation.
- Updated `index.md` to list 43 indexed pages.

## [2026-06-20] update | DeepTutor intelligent learning-agent modules
- Added [[deeptutor]] based on the provided `deepwiki-ko/DeepTutor/4*` module pages and source verification against `repos/DeepTutor` at commit `88c2565389dd6b8bdee228b50f8c76d8c990d6b6`.
- Added [[stealable-pattern-learning-ai-agent-modules]] to preserve reusable learning-AI design patterns: explicit prompt context sections, Explore→Plan→Generate, educational IRs, label/tool action grammar, evidence compression, local validation/repair, streamable artifacts, and deterministic mastery gates.
- Source-verified important module claims against current paths including `deeptutor/runtime/bootstrap/builtin_capabilities.py`, `deeptutor/agents/chat/agentic_pipeline.py`, `deeptutor/capabilities/solve/*`, `deeptutor/agents/research/pipeline.py`, `deeptutor/agents/question/pipeline.py`, `deeptutor/book/*`, `deeptutor/co_writer/*`, `deeptutor/agents/vision_solver/vision_solver_agent.py`, `deeptutor/agents/visualize/*`, `deeptutor/agents/math_animator/*`, `deeptutor/capabilities/mastery/*`, and `deeptutor/learning/*`.
- Recorded current-source corrections: DeepWiki's separate Auto Mode capability is not registered in current source; Smart Solver is a chat-loop extension rather than a standalone solve pipeline; several older `deeptutor/capabilities/deep_*.py` paths have moved.
- Updated `index.md` to list 45 indexed pages.

## [2026-06-20] update | DeepTutor mode workflow details
- Added [[deeptutor-mode-workflows]] as a source-verified per-mode runtime map for `chat`, `deep_solve`, `deep_research`, `deep_question`, `book`, `co_writer`, `visualize`, `math_animator`, `geogebra_analysis`/Vision Solver, and `mastery_path`.
- Recorded each mode/service's entrypoint, LLM prompt/context construction, tool or validator usage, streaming/result shape, and persistence location, verified against `repos/DeepTutor` at commit `88c2565389dd6b8bdee228b50f8c76d8c990d6b6`.
- Updated [[deeptutor]] with a cross-link to the detailed mode workflow page and updated `index.md` to list 46 indexed pages.

## [2026-06-21] update | ponytail project overview
- Added [[ponytail]] based on `deepwiki-ko/ponytail/1-overview.md`, `1.1-the-ponytail-philosophy.md`, and `1.2-agent-portability-and-supported-hosts.md`.
- Source-verified ladder philosophy, safety boundaries, adapter model, runtime mode state, OpenCode/Pi injection surfaces, MCP prompt/tool surface, and test/CI status against `repos/ponytail` at commit `6da37bfa7d0282522c7785759f4d2f1544015354`.
- Updated `index.md` to list 47 indexed pages.

## [2026-09-11] update | workspace operating model and templates
- Overhauled `AGENTS.md` and `OSS_ANALYSIS_WORKFLOW.md` around the core flow: **archify로 파악 → 질문 → 코드 검증 → reports 기록 → wiki 축적**.
- Established strict distinction between `reports/` (detailed question investigations, evidence paths, diagrams, and `next.md`) and `wiki/` (durable, reusable synthesized knowledge).
- Added standardized workspace templates under `templates/`: `request-template.md`, `overview-template.md`, `question-template.md`, and `next-template.md`.
- Updated `scripts/analyze-repo.sh` to initialize the updated report structure (`diagrams/`, `questions/`, `overview.md`, and `next.md`).
- Aligned `wiki/SCHEMA.md` workspace boundary and Git ignore policy (`/repos/` ignored, tracking reports/wiki/diagrams/templates).

## [2026-09-15] update | Graft first analysis pass
- Added [[graft]] (`wiki/projects/graft.md`) from a first analysis pass over `repos/Graft` at commit `f9e65396e638e517aecae0d731017f53084d70ed` (shallow clone, clean worktree).
- Created `reports/Graft/` with `overview.md`, `next.md`, and two archify diagrams in `diagrams/` (`structure.json`/`.html` — module map with the deterministic-core boundary; `flow.json`/`.html` — one `graft ask` call end to end). Both delivered at showcase quality: 9/9 artifact checks, 0 composition errors/warnings, 17 source references verified against the local checkout; `visual-check` passed at 1440x900, 1600x1000, 1920x1080, and 2048x1320. Receipts kept in `artifacts/Graft/`.
- Source-verified the load-bearing claims: the two-tier pipeline (`src/graph/extract.ts` tree-sitter Tier 1 vs `src/ai/*` `--deep`), refresh-on-query via `src/graph/refresh.ts:150 ensureFreshGraph()` comparing working-tree bytes rather than git state, the vendor-neutral provider factory (`src/ai/llm/factory.ts`), and the two integration surfaces (`src/cli.ts` 24 commands, `src/mcp/server.ts` with `src/mcp/tools.ts` calling the engine directly).
- Marked as unverified: README's benchmark numbers (tool call -46%, tokens -42%, time -60%, correctness 54% -> 66%) — no reproduction procedure found in the repo, and nothing was executed this session (`npm test`, 122 test files, not run).
- Left unread and queued in `reports/Graft/next.md`: `src/ask/ask.ts` ranking internals (1,588 lines, the largest file), `src/brain/*` (the open-source/cloud boundary), and `src/app/*` (GitHub App runtime).
- Added the `graft` tag to `wiki/SCHEMA.md`; updated `index.md` to list 48 indexed pages.


## [2026-09-14] add | rsshub and folo project pages
- Added [[rsshub]] — source-verified layered architecture (entrypoint / middleware / registry / route plugins), request-coalescing cache, HTTP-vs-browser collection split, and static catalog stats (1,906 sites, 3,462 routes, 3.0% browser-based, 58.2% Chinese-language) at commit `0a4ecdb02390fb047bb675a1764e1dedbf5cf9bc`.
- Added [[folo]] — source-verified client-only monorepo: public `@follow-app/client-sdk` boundary to a closed backend (`api.folo.is`), one React codebase for web + Electron desktop, and one drizzle schema over two SQLite engines (wa-sqlite WASM / expo-sqlite) at commit `44f0e5df06eba774afe1f1aea30d90a742da5dec`.
- Recorded the complementary relationship between the two: RSSHub generates feeds (fully open, self-hostable), Folo reads them (client open, backend closed).
- Updated `index.md` to list 50 indexed pages.

## [2026-09-20] update | rsshub as an endpoint catalog, not a dependency
- Added [reports/rsshub/questions/q3-vps-info-adoption.md](../reports/rsshub/questions/q3-vps-info-adoption.md): how far to adopt RSSHub in the scheduler-based `vps-info` (signal-archive) collector, and which providers to pull.
- Verified at commit `0a4ecdb02390fb047bb675a1764e1dedbf5cf9bc` that **RSSHub has no persistence layer at all** — zero DB dependencies in `package.json`, state limited to TTL caches (`routeExpire` 300s / `contentExpire` 3600s, `lib/config.ts:795-796`). It is a request-time transformer, not an archive, so the only overlap with a collect-and-store project is the single "site → normalized item list" step.
- Concluded the practical use is as an **endpoint catalog**: read `lib/routes/<site>/*.ts` for the URL each site is actually called with, and implement directly — the real cost of adding a provider is endpoint discovery, which RSSHub has already done for 1,906 sites.
- Recorded that `DataItem` is not worth adopting as a common format (half of it is feed-rendering-only; it has no dedup/first-seen/run-history concepts), that some routes proxy official feeds (`theverge`, `openai`), and that `/hackernews/*` is HTML scraping — a downgrade from the Firebase official API.
- Updated [[rsshub]] with a "소비하는 쪽에서 쓸 때" section and refreshed `reports/rsshub/next.md`.

## [2026-09-24] update | rsshub re-verified against the vps-info TypeScript redesign
- Added [reports/rsshub/questions/q4-vps-info-typescript-redesign.md](../reports/rsshub/questions/q4-vps-info-typescript-redesign.md): what to adopt from RSSHub now that `vps-info` is a TypeScript (Fastify + Drizzle) resident collector with a DB-owned schedule.
- Re-verified the main [[rsshub]] claims at commit `0a4ecdb02390fb047bb675a1764e1dedbf5cf9bc`, and newly recorded `Data.allowEmpty` + the empty-route exception (`lib/middleware/parameter.ts:71`), the shared `ofetch` client's retry status codes (including 400/409) with `timeout` commented out (`lib/utils/ofetch.ts`), and the typed error-to-status mapping (`lib/errors/`).
- Kept the endpoint-catalog conclusion; added that TypeScript consumers can reuse the MIT libraries (`ofetch`, `rss-parser`, `cheerio`) but must not copy AGPL route code, and that directory-scan registration only pays off at thousands of plugins.
- Marked the Python-era parts of Q3 as superseded, linked Q4 from `overview.md`, and refreshed `reports/rsshub/next.md`.

## [2026-09-29] setup | claude-devtools re-baselined for a new analysis round
- Fast-forwarded `repos/claude-devtools` from `16cc3c8` (v0.5.0) to `1486f2042c87bb547a4e34808ab54ab34a33f132` (8 commits, 13 files, small UI/deploy changes); kept the old metadata as `artifacts/claude-devtools/repo-metadata.2026-05-deepwiki-baseline.txt`.
- Created [reports/claude-devtools/overview.md](../reports/claude-devtools/overview.md) and [next.md](../reports/claude-devtools/next.md) in the current template format. No change to [[claude-devtools]] content yet.
- Re-cloned `repos/claude-devtools` fresh (same HEAD `1486f20`) and added the archify architecture map [reports/claude-devtools/diagrams/structure.html](../reports/claude-devtools/diagrams/structure.html) (showcase 9/9, visual-check pass).


## [2026-09-30] analysis | Understand-Anything CodeWiki baseline
- Re-pointed `repos/Understand-Anything` origin to Egonex-AI and fast-forwarded to `b05cc3b20990afca537b4fc0a49b4d7fbdc65bb0`; generated CodeWiki output in `artifacts/Understand-Anything/codewiki/`.
- Verified key claims against source and wrote [reports/Understand-Anything/overview.md](../reports/Understand-Anything/overview.md), and `next.md`; existing [[Understand-Anything]] wiki page (2026-06) left unchanged, not yet reconciled. archify structure map added at reports/Understand-Anything/diagrams/structure.html and /understand flow diagram at diagrams/flow.html; agent-to-Phase mapping verified in overview.

## [2026-09-30] analysis | CodeWiki cloned, run on itself, and fact-checked
- Cloned `repos/CodeWiki` at `3e3d848698c7bf1a0ce2e0b49e66841acd0248aa`; installed into `repos/CodeWiki/.venv` (uv, Python 3.12) and set the claude-code subscription provider (`claude-sonnet-5-5`). Usage notes added to the root `AGENTS.md`.
- Generated Korean self-docs twice (`artifacts/CodeWiki/codewiki/` with depth 2, `codewiki-depth4/` with depth 4) and fact-checked samples against source, including the upstream 1.0.1 `docs/`: [reports/CodeWiki/questions/q1-output-quality.md](../reports/CodeWiki/questions/q1-output-quality.md).
- Added [reports/CodeWiki/overview.md](../reports/CodeWiki/overview.md), [next.md](../reports/CodeWiki/next.md), the archify map [diagrams/structure.html](../reports/CodeWiki/diagrams/structure.html) (showcase 9/9, visual-check pass), and [[codewiki]].
## [2026-09-15] update | Graft full system architecture
- Added a third archify diagram, `reports/Graft/diagrams/system.json`/`.html`, covering the whole system rather than the module map: local CLI runtime, the separate GitHub App runtime, and every external service. Delivered at showcase quality (9/9 artifact checks, 0 errors/warnings, 21 source references verified against the local checkout) and `visual-check` passed at 1440x900, 1600x1000, 1920x1080, and 2048x1320.
- Source-verified the four network egress points and recorded them in [[graft]]: `--deep` to the user's own LLM endpoint, opt-in brain rules to `/api/public/brains/<id>/rules/anchors` (`src/brain/link.ts:133`), `https://api.github.com` from the GitHub App runtime only (`src/app/identity.ts:115`), and telemetry to the baked `https://events.nanonets.com` (`src/telemetry/key.ts:44`).
- Recorded that brain-rule fetches are bounded by `AbortSignal.timeout(5000)` with a 6-hour cache TTL and a 6-rule prompt cap, and that `src/app/*` is a webhook server plus `WorkQueue` plus forked child workers reusing the same Graph Core without going through the CLI.
- Narrowed the open questions in `reports/Graft/next.md` accordingly: `src/brain` and `src/app` are now confirmed at import-graph and signature level; their runtime semantics remain unread.


## [2026-09-21] update | Codenotch first analysis pass
- Cloned `vinzdg/codenotch` into `repos/codenotch` (shallow `--depth 50`) at commit `414ceaf6173d9988c01ed76d8e924cf0118e3755` (2026-09-20, "Codenotch 1.16.0 appcast"), clean worktree. Baseline recorded in `artifacts/codenotch/repo-metadata.txt`.
- Added [[codenotch]] (`wiki/projects/codenotch.md`) and `reports/codenotch/` with `overview.md`, `next.md`, and two archify diagrams in `diagrams/` (`structure.json`/`.html` — `Sources/` module map with the AppDelegate wiring and the usage/activity split; `flow.json`/`.html` — one usage refresh pass from timer tick to notch publish, including the deadline/abandon path). Both delivered at showcase quality: 9/9 artifact checks, 0 composition errors/warnings; the module map verified 10 source references against the local checkout at the pinned revision. `visual-check` passed at 1440x900, 1600x1000, 1920x1080, and 2048x1320 in both themes.
- Source-verified the load-bearing design claims: `Fidelity { official, derived, manual }` with a `~` qualifier (`Sources/Model/UsageModel.swift:15`); the deliberate split between `needsAuth`, `signedOutByOwner`, and `accessDenied` in `UsageProviderError` (`Sources/Providers/UsageProvider.swift:70-118`); declared `headlineID`/`weeklyID` rather than positional window selection; the pure `UsageStore.shouldRefresh(...)` polling predicate and `hasWindowRolledOver(...)` (`Sources/Model/UsageStore.swift:296-337`); the deadline that abandons rather than cancels a pass because `SecItemCopyMatching` blocks past `Task.cancel()`; `ActivityCoordinator` feeding only `isBusy` into the store; `SessionCompletionWatcher` reporting transitions rather than states; and `NotchPlacement` as the single mapping from 1-D stack space to screen coordinates.
- Marked as unverified: the 429 back-off (60s doubling to a 15-minute cap, persisted across relaunch) is a README claim whose implementation was not located this session; the "every adapter's response shape is pinned by tests" claim was not checked against `Tests/`; the `windows/` Rust/Tauri port was only counted, not read.
- Recorded a hard constraint in `reports/codenotch/next.md`: the app is macOS-only (`xcodegen` + `xcodebuild`) and the analysis machine is Windows, so **the verification ceiling for this repo is `코드 확인` — `실행 확인` is not reachable here.**
- Left unread and queued: 76 of 77 files under `Sources/Providers` (only the protocol was read; `ClaudeOAuthProvider.swift`'s 663 lines are doc-comment only), all of `Sources/Notch`/`Features`/`Settings`, and all 93 test files. Five entry questions drafted in `overview.md`, with `ClaudeOAuthProvider`'s three-source fallback recommended first.
- Updated `wiki/index.md` to 49 indexed pages.

## [2026-09-21] update | Codenotch usage-acquisition deep dive (Q1)
- Answered the session's driving question — how Codex / Claude Code / Gemini usage is actually obtained — in `reports/codenotch/questions/q1-how-usage-is-fetched.md`, and added a third archify diagram `reports/codenotch/diagrams/system.json`/`.html` (Korean-authored; archify's `meta.locale` supports only `en`/`zh-CN`, so the Viewer UI and `<html lang>` fall back to English while the authored content stays Korean). Delivered at showcase quality: 9/9 artifact checks, 0 errors/warnings, 10 source references verified against the local checkout at `414ceaf…`; `visual-check` passed at 1440x900, 1600x1000, 1920x1080, and 2048x1320 in both themes. Receipt in `artifacts/codenotch/`.
- Source-verified that **no vendor publishes a usage API**: every host the code calls is an internal path — `api.anthropic.com/api/oauth/usage` with an `anthropic-beta: oauth-2025-04-20` header, `chatgpt.com/backend-api/wham/usage`, `cloudcode-pa.googleapis.com/v1internal:loadCodeAssist` and `daily-cloudcode-pa.googleapis.com/v1internal:retrieveUserQuotaSummary`, `cursor.com/api/usage-summary`, `api.github.com/copilot_internal/user`, `opencode.ai/zen/go/v1/usage`, `cli-chat-proxy.grok.com/v1/billing`, `api.kimi.com/coding/v1/usages`. Extracted by grepping every HTTPS literal under `Sources/Providers/` and confirming each in its file. No network call was made.
- Recorded the five acquisition mechanisms in [[codenotch]]: CLI subprocess (`claude --print --no-session-persistence --strict-mcp-config /usage`, which removes this app's need for keychain access entirely because Claude Code files a new keychain item on every token rotation), the login keychain, read-only files/SQLite/Chromium HTTP cache (`~/.codex/auth.json`, Cursor's `state.vscdb`, Claude Desktop's zstd-encoded cache — the reason a decode-only Zstandard is vendored), local daemons and language servers, and Codenotch's own WKWebView session for the three providers that have no borrowable credential.
- The Antigravity/Gemini path is the notable one and is now a stealable pattern in [[codenotch]]: Google's `retrieveUserQuotaSummary` answers 403 to a personal account because the API judges *which client* is asking, so the provider calls **Antigravity's own language server on this machine** — the same door Antigravity's window uses. Port discovery spawns `ps` and `lsof`, both of the server's two ports are tried because it does not advertise which serves the RPC, and the CSRF header is `x-codeium-csrf-token` (`AntigravityBridge.swift:1-35`).
- Account auto-discovery is a two-stage test, source-verified at `ClaudeProfile.swift:33-90`: the `~/.claude-<slug>` / `~/.codex-<slug>` directory convention (used because a Finder-launched app never inherits a shell's `CLAUDE_CONFIG_DIR` or `CODEX_HOME`), then whether a keychain item exists under that directory's own service name. The second stage is what keeps the `claude-mem` plugin — which passes every filename rule — from being drawn as an account. Discovery runs once at launch (`AppDelegate.swift:69-71`), so adding a profile needs a restart; local runtimes are judged by whether their port answers and return `isVisibleWhenAbsent = false` so a stopped daemon takes no ring.
- Resolved the previously open Q3: the 429 back-off lives in the *provider*, not the store — `min(15min, max(60 * 2^min(n,4), Retry-After))` at `ClaudeOAuthProvider.swift:429-435`, with the server's `Retry-After: 0` honoured only as a floor-raiser, and the deadline persisted through `UsageArchive.saveBackoffUntil` / `loadBackoffUntil` so a relaunch cannot bypass it (`CodexLocalProvider.swift:27`).
- Still unread and queued in `reports/codenotch/next.md`: every `*Usage.swift` response parser (~20 files, where `LimitWindow` normalization lives), `fetch(retryingOnUnauthorized:)`'s HTTP-to-`ProviderStatus` mapping, `CredentialCache`'s modification-date invalidation, and all 93 test files. Verification ceiling remains `코드 확인` — the app is macOS-only and this machine is Windows.

## [2026-10-06] create | pi `ai` package summary and reusable patterns
- Created [[pi]] (`wiki/projects/pi.md`) from the 13-document analysis in `reports/pi/ai/` (00-role through 06-call-flow, including 03-1~03-4 and 04-01) at commit `3874b3e98` (2026-10-02). Scope is the `ai` package only; `confidence: medium` at page level because the other packages are declared-only, while the `ai` claims are source-verified (and run where cheap).
- Created three concept pages: [[pi-ai-provider-api-separation]] (api vs provider with per-model `compat`), [[stealable-pattern-async-event-stream-with-final-result]] (`EventStream<T, R>`: push, `for await`, and a `result()` that never rejects), and [[stealable-pattern-stored-credential-owns-provider]] (precedence, no silent env fallback, serialized `modify`).
- Evidence by execution (cheap local runs of the real source with fake inputs, scripts and dated logs in `artifacts/pi/ai-demos/`): event-stream producer/consumer timing, SSE and WebSocket parsing, OpenAI Responses event conversion, the auth precedence cases and single-refresh locking, retry/overflow/token-estimate behavior, `detectCompat` per provider, and an end-to-end call with a fake wire layer. `partial-json` and `typebox` were not installed, so `parseStreamingJson`'s partial parse and `validateToolArguments` were read but not run.
- Corrected earlier claims from the 4259686d9-era analysis: retry is no longer done by an agent harness (it was deleted in `7fd478a2e`; `coding-agent` and `durable` do it); the synchronous throw on missing auth applies only when a wire module's `streamSimple` is called directly; `openai` with Sign in with ChatGPT is the current path and `openai-codex` is legacy. Q5~Q8 are flagged for re-verification at the `agent` stage.
- Web check (OpenAI developer docs): the Sign in with ChatGPT token-sharing flow matches `auth/oauth/openai-chatgpt.ts` (`dynamic_agent_client`, `resource=https://api.openai.com/v1`, `chatgpt.tokens.use.direct`). No official statement about retiring the older Codex backend path was found.
- Updated `wiki/index.md` to 56 indexed pages (matches `scripts/wiki-lint.py`).

## [2026-10-06] update | pi `agent` package analysis complete
- Read `agent-loop.ts` (940 lines), `agent.ts` (613), `proxy.ts` (406), `stream-fn.ts` and wrote `reports/pi/agent/02-agent-loop`, `03-agent-class`, `04-proxy`, `05-call-flow`. Analyzed at `28dcce2ba` (v1.0.4); `packages/agent/src` is identical to `3874b3e98` (the diff is `CHANGELOG.md` and `package.json` only).
- Ran the real `agent.ts`/`agent-loop.ts`/`proxy.ts` against fake `streamFn`s and a local SSE server (127.0.0.1 only) in `artifacts/pi/agent-demos/`. `typebox@1.3.27` and `partial-json@0.1.7` were installed with `--ignore-scripts` into that folder only (user-approved); `repos/pi` untouched. All 15 loop/Agent claims and the proxy claims matched the code reading.
- Findings: termination priority has seven levels and `error`/`aborted` beats `finishTurn`; parallel tools prepare sequentially, run concurrently, end in completion order, and write results in call order; abort during sequential tools leaves a `toolCall` without `toolResult` and `Agent` does not fill it; `agentLoop` (stream-returning) never ends if the loop rejects; a failed run's `agent_end.messages` is only the synthetic failure message; `streamProxy` leaves `partialJson` in the final message when cut mid tool call and is not used by coding-agent.
- Re-verified earlier Q5 and Q6 (match); added notes to both. Q7/Q8 wait for the coding-agent stage.
- Added [[stealable-pattern-hook-injected-loop-with-throw-contract]] and [[pi-agent-turn-end-decision-priority]]; updated [[pi]] and `wiki/index.md`.

## [2026-10-06] update | pi ai docs re-checked against `28dcce2ba`
- Read the `3874b3e98..28dcce2ba` diff for the `ai` files our docs cite (`auth/resolve.ts`, `auth/oauth/openai-chatgpt.ts`, `api/anthropic-messages.ts`, `api/simple-options.ts`, `api/openai-*.ts`, `models.ts`, `types.ts`, `utils/transcript.ts`, `utils/retry.ts`, `providers/azure*`) and patched `reports/pi/ai/01, 02, 03-1, 03-2, 03-3, 04, 05, 06` with dated NOTE blocks. Whole-repo diff is 280 files but the new work is `packages/env` and `durable`, outside what was analyzed; `packages/agent/src` is unchanged.
- Behavior changes recorded: OAuth refresh now ignores the caller's signal once started (only the lock wait is cancellable); `samplingParamsByThinkingLevel`; Anthropic `tool_addition` carries the definition by value; provider `azure-openai-responses` became `azure`; ChatGPT login fails on a busy callback port instead of falling back to paste. Not re-run: model data counts and the 03-1 line numbers beyond the edited paragraph.
- Updated [[pi]] and [[stealable-pattern-stored-credential-owns-provider]].

## [2026-10-09] ingest | jev-ultrafast first pass
- Analyzed `repos/jev-ultrafast` at `1231850a0bf1` with the `open-source-codebase-understanding` skill (registered via symlink `.claude/skills/open-source-codebase-understanding`). 40 tracked files, so analyzed directly without subagents.
- Ran `uv run pytest`: 31 passed (offline). Live/paid scripts and `scripts/check_guards.py` (real Chrome) not run.
- Wrote `reports/jev-ultrafast/overview.md`, `next.md`, archify diagrams `structure` (architecture) and `tick-flow` (sequence), both showcase-validated and visual-checked; metadata in `artifacts/jev-ultrafast/repo-metadata.txt`.
- Added [[jev-ultrafast]]; updated `wiki/index.md` to 57 pages.

## [2026-10-14] ingest | e2e first pass
- Cloned `repos/e2e` (shallow, depth 50) at `dbdec7088693`; worktree clean. Read-only analysis: no install, build, test, or model call.
- Wrote `reports/e2e/overview.md`, `next.md`, archify diagrams `structure` (architecture) and `flow` (sequence), both showcase-validated and visual-checked; metadata in `artifacts/e2e/repo-metadata.txt`.
- Added [[e2e]]; updated `wiki/index.md` to 58 pages.

## [2026-10-14] create | rea
- First-pass analysis of morluto/rea @ 60c0880: reports/rea (overview, next, 2 archify diagrams), wiki/projects/rea.md.

## [2026-10-14] update | pi agent layering
- Added `reports/pi/agent/06-layering.md` (agent vs coding-agent relationship, why the layers are split; reasons marked `추론`). Added a summary bullet to [[pi]]. Rewrote `reports/pi/agent/00~05` with the humanizer skill (prose only, no fact changes).

## [2026-10-15] update | pi tool-change cache run
- Ran `artifacts/pi/agent-demos/tool-change-demo.ts` against both `3874b3e98` and `28dcce2ba` (git archive extracts in scratchpad, SDK stubbed, no network): real `Agent` + real `anthropic-messages.ts` request builder. Resolved the 03-1 vs checkout discrepancy (different commits, no contradiction). Updated `reports/pi/agent/00,02,05`, `reports/pi/ai/03-1`, [[pi]].

## [2026-10-15] update | pi agent hooks
- Added `reports/pi/agent/07-hooks.md` (10 hooks: who fills, when called, extension handlers, throw policy). Linked from `00-role` §8, `01-types` §4, `06-layering` §3.3; summary bullet in [[pi]]. Corrected hook line refs (sdk.ts convertToLlm :395, streamFn :396, transformContext :412).

## [2026-10-15] update | pi agent StreamFn
- Added `reports/pi/agent/08-stream-fn.md` (StreamFn input/output, call sequence, who supplies it, relation to ai `StreamFunction`, failure contract). `01-types` §6 shortened with a link; summary bullet in [[pi]].
## [2026-10-15] ingest | cc-switch first pass (proxy and session manager)
- Read `repos/cc-switch` at `d35726e` while answering questions: proxy interception, settings.json write timing, Session Manager vs proxy, format conversion. Wrote `reports/cc-switch/overview.md`, `next.md`, `questions/q1-q4`; metadata appended to `artifacts/cc-switch/repo-metadata.txt` (earlier entry was shallow clone `bfaaba1`).
- Findings: proxy works by rewriting each CLI base URL to `127.0.0.1:15721` (not MITM); install alone does not modify `~/.claude/settings.json` (confirmed on this PC); Session Manager reads `~/.claude/projects/**/*.jsonl`, unrelated to the proxy; Anthropic<->Gemini/OpenAI conversion lives in `proxy/providers/transform*.rs` with 193 commits touching it.
- Not done: archify diagrams, restore-on-exit/startup code, `usage/logger.rs`. Added [[cc-switch]]; updated `wiki/index.md` to 58 pages.

## [2026-10-15] update | cc-switch skills/MCP management and same-name skill probe
- Read `services/skill.rs` and `mcp/`; ran the real `SkillService` in an isolated test home (`CC_SWITCH_TEST_HOME`) from a scratch copy of the repo; test source and output in `artifacts/cc-switch/skill-dup-probe/`. `repos/cc-switch` untouched.
- Result: for a same-named skill with different content in Claude and Codex, import takes the first-found (Claude) as SSOT and a later `resync_all_apps` replaces the Codex folder, dropping its `agents/openai.yaml`. Wrote `reports/cc-switch/questions/q5-skills-mcp-management.md`; updated overview, next, [[cc-switch]].

## [2026-10-15] update | cc-switch MCP per-app conversion documented
- Read `mcp/*.rs`, `services/mcp.rs`, `claude_plugin.rs`. Wrote `reports/cc-switch/questions/q6-mcp-per-app-conversion.md` (code reading only, not executed); added skill sync problem summary to q5; updated overview, next, [[cc-switch]].

## [2026-10-15] ingest | skills-manager first pass
- Cloned `repos/skills-manager` at `e6dcedf` (clean, v1.42.0). Read README, layout, `sync_engine.rs`, `scenario_service.rs`, `tool_adapters.rs`, `migrations.rs`; traced one path (`sync_skill_to_tool`). No tests or app run.
- Wrote `reports/skills-manager/overview.md`, `next.md`, archify diagrams `structure` and `deploy-flow` (automated gates passed, not visually reviewed); metadata in `artifacts/skills-manager/repo-metadata.txt`.
- Added [[skills-manager]]; updated `wiki/index.md` to 59 pages.

## [2026-10-15] update | skills-manager same-name conflict compared with cc-switch
- Read `sync_engine.rs`, `scenario_service.rs`, `scanner.rs`, `installer.rs`, `commands/{scan,projects,agent_workspace}.rs` at `e6dcedf`; wrote `reports/skills-manager/questions/q1-same-name-conflict-and-overwrite.md` (code reading only). Linked from overview/next; updated [[skills-manager]].
- Note: while writing, I overwrote `artifacts/skills-manager/repo-metadata.txt` (just created by another session with the same SHA); content rewritten with the same fields.

## [2026-10-15] ingest | teamai-cli initial setup
- Cloned `repos/teamai-cli` at `7ba8bcc` (clean, v0.22.0). Read README, product-overview, `package.json`, `src/index.ts` command list, `ResourceType`, `hook-dispatch`. No run/tests/diagrams.
- Wrote `reports/teamai-cli/overview.md` (feature map by 3 layers) and `next.md`; metadata in `artifacts/teamai-cli/repo-metadata.txt`. Wiki project page not yet written.

## [2026-10-15] ingest | codeburn re-baseline first pass
- Fast-forwarded `repos/codeburn` `f1bf7a1` → `9a40cc6` (v0.9.27; tracked files clean, untracked graphify outputs only). Metadata in `artifacts/codeburn/repo-metadata.txt`.
- Mapped entry/commands, provider registry (43), session cache v10 / daily cache v75, and the `codeburn report` path (code reading via subagent + spot-checks; no run/tests).
- Wrote `reports/codeburn/overview.md` (with old-vs-new baseline diff table), `next.md`, archify diagrams `structure` and `report-flow` (deliver + visual-check passed; screenshots glanced once).
- Added a re-baseline warning to [[codeburn]]; concept notes not yet re-verified.

## [2026-10-15] update | codeburn wiki rebuilt on 9a40cc6
- Rewrote [[codeburn]] and all 10 `codeburn-*` concept notes from scratch against `9a40cc6` (old `f1bf7a1`/DeepWiki-based content removed; code reading only, no run). Notable drift: providers 19+9 → 32+11; session cache → `session-cache.v10/` per-provider UTC-day pieces; daily cache v75; optimize 21 finding ids with `--apply`/`act undo`; 12 plan presets; cost repriced on read except `REPORTED_COST_PROVIDERS`/`costFromBilling`.
- Added a "주요 기능" (features by group, with evidence level) section to `reports/codeburn/overview.md`; corrected cache/cost wording in overview/next.


## [2026-10-16] schema | capability spec layer added
- Added `wiki/capabilities/` and `type: capability` to [[SCHEMA]] (directory layout, Layer 2 description with stealable-pattern/capability/comparison distinction, capability frontmatter fields `capability`/`status`/`source_revisions`/`verification`, page threshold, tag `capability`).
- New templates: `templates/capability-spec-template.md` (A 재구현 계약 / B 근거와 참조 구현, [필수]/[선택] 섹션; structure agreed after review with Codex GPT-6-Astra) and `templates/capability-request-template.md` (Agent A 스펙 작성, Agent B 재구현 검증 요청문).
- Added section 8 to `OSS_ANALYSIS_WORKFLOW.md`, a capability pointer to `AGENTS.md`, and an empty `## Capabilities` section to `wiki/index.md`. No capability page written yet.

## [2026-10-16] workflow | analysis flow: diagram explanation, Q&A loop, capability trigger
- `AGENTS.md` and `OSS_ANALYSIS_WORKFLOW.md` 2장: step 3 now requires a written explanation of the diagrams in `overview.md`; removed the old steps 4 (suggest follow-up questions) and 5; Q&A is now a user-driven loop; added a trigger section for moving to capability specs (explicit request → start; feature entry/core/failure confirmed in `questions/`, or same feature analyzed in another repo → one-line proposal; declined → `next.md` 기능 스펙 후보).
- Removed the CodeWiki section from `AGENTS.md` (details remain in [[codewiki]] and `reports/CodeWiki/`).
- Updated `templates/overview-template.md` (그림 해설 section), `templates/next-template.md` (기능 스펙 후보), `templates/request-template.md` and workflow 6장 request text.

## [2026-10-16] workflow | AGENTS.md reduced to a router
- `AGENTS.md` now holds only a situation → section routing table into `OSS_ANALYSIS_WORKFLOW.md` and the template table; rules live only in the workflow doc. Moved the two items that existed only in `AGENTS.md` (evidence-backed analysis statement; repos = 1차 근거, artifacts = 참고 후보) into workflow intro and 1장.
- Fixed references to removed `AGENTS.md` sections: `templates/next-template.md` (→ workflow 2장), [[codewiki]] and `reports/CodeWiki/overview.md` (CodeWiki usage now only in `git show c0051fa:AGENTS.md`); updated AGENTS.md role in workflow 1장 tree and [[SCHEMA]].

## [2026-10-16] capability | first spec: claude-code-session-log-reading (claude-devtools)
- Re-read session discovery / JSONL parsing / fingerprint cache at `1486f20` (code reading; repo tests not run, no `node_modules`). Wrote `reports/claude-devtools/questions/q1-session-discovery-and-jsonl-parsing.md`.
- Inspected the real Claude Code 2.1.301 logs on this PC with `artifacts/claude-devtools/log-format-demos/inspect_session_log.py` (format stats only): 16 line types, `cwd` first at line index 4, 80/116 multi-line `requestId`s each carrying one block with identical usage; project dir names turn `:` `\` `.` into `-`.
- Added [[claude-code-session-log-reading]] (draft, 14 requirements, 3 changes vs original) and linked it from [[claude-devtools]], `reports/claude-devtools/overview.md`, `next.md`; added a 2026-10-16 note to [[claude-devtools-session-discovery-and-jsonl-parsing]].
- Template fixes found by this pilot: A5 source column no longer holds test paths (moved to B1); Agent B extraction command now also strips frontmatter.

## [2026-10-16] workflow | wiki reduced to index/log; everything per repo lives in reports
- Deleted `wiki/projects/` (21), `wiki/concepts/` (41), `wiki/queries/`, `wiki/raw/`; originals stay at `git show b52364d:<path>` (full list: `git ls-tree -r --name-only b52364d wiki/`). `wiki/` now holds only `README.md`, `index.md` (repo table: baseline SHA, overview, capability spec), `log.md`, `SCHEMA.md` (index/log format, capability frontmatter).
- Capability specs are now per repo: moved the spec to `reports/claude-devtools/capabilities/claude-code-session-log-reading.md`.
- `OSS_ANALYSIS_WORKFLOW.md`: new 3장 "어디에 저장하나" (artifacts / reports / wiki), 5장 "레포가 업데이트됐을 때" (no script), 8.1·8.4 AI investigates directly without waiting for user questions; `AGENTS.md` routing and templates updated to the new paths.
- Replaced "축적된 위키 지식" links in 15 `reports/*/overview.md` with `git show b52364d:` pointers; older planning notes (`initial-capture.md`, `wiki-ingestion-plan.md`, past `next.md` checkboxes) left as historical text.

## [2026-10-16] workflow | reports frontmatter: sha, created, updated, sources (+status, reimplementation)
- [[SCHEMA]] now defines one frontmatter for every `reports/<repo>/` document: `sha`, `created`, `updated` (content changed or re-checked; not for link/typo fixes), `sources` (cited original files, used to find docs to re-check after upstream changes); capabilities add `status` and `reimplementation`. Dropped `title`, `type`, `repo`, `url`, `confidence`, doc-level `verification`, `tags`, `capability`, `source_revisions`.
- Added the frontmatter to the question/overview/next/capability-spec templates and removed their duplicate SHA/date body lines; applied it to claude-devtools `q1` and the capability spec. Older reports get it when their content is next edited.
- `OSS_ANALYSIS_WORKFLOW.md` 5장 update steps now match `git diff --name-only` against `sources`; 8.4/8.5 use `reimplementation`. Deleted `scripts/wiki-lint.py`.

## [2026-10-16] workflow | wiki/ folder removed; index, log, SCHEMA, README moved to root
- `git mv wiki/{README,SCHEMA,index,log}.md .`; `wiki/` no longer exists. `README.md` rewritten as the workspace guide; `SCHEMA.md` intro and `index.md` links (`../reports/` → `reports/`) adjusted.
- Updated paths in `AGENTS.md`, `OSS_ANALYSIS_WORKFLOW.md` (intro, 1장 tree, 2장, 3장 table, 5장, 6장, 7.4, 8장), `templates/request-template.md`, `templates/capability-request-template.md`.

## [2026-10-16] workflow | AGENTS.md and OSS_ANALYSIS_WORKFLOW.md rewritten with writing-for-agents
- `OSS_ANALYSIS_WORKFLOW.md` (306 → 157 lines): procedures first (1 저장 위치, 2 새 레포 분석, 3 질문과 답변 + 기능 스펙 트리거, 4 기능 스펙, 5 레포 업데이트, 6 세션 마무리), reference after (7 근거·검증 수준, 8 설명·문서화, 9 실행 실험). Every step ends with a checkable 완료 condition (e.g. capability A extraction greps 0 source paths). Removed duplicates (old 6장 request text, 4장 question checklist, 7.7 checklist, 8.2/8.3), the stale `Workspace:` path, and rephrased prohibitions as target behaviour.
- `AGENTS.md`: three always-on rules (evidence + 검증 수준, where to write, auto-documentation) plus a situation → chapter routing table; template table dropped (lives in workflow 1장).
- `templates/request-template.md` and the Agent A part of `templates/capability-request-template.md` reduced to inputs + "follow chapter N"; anchors in `next-template.md`, `capability-request-template.md` updated.

## [2026-10-16] update | overview 템플릿에 '주요 기능' 절 추가
- `templates/overview-template.md` 2절에 주요 기능 표, `OSS_ANALYSIS_WORKFLOW.md` 2장 3단계에 반영.

## [2026-10-16] update | claude-devtools 분석 목적 확정
- `reports/claude-devtools/overview.md` 1절: 분석 목적을 '.jsonl 세션 로그 분석 방식 학습'으로 기록.

## [2026-10-16] create | searxng clone, 기준 SHA 기록
- `repos/searxng`를 `0ce72dd`에서 clone, `artifacts/searxng/repo-metadata.txt` 작성 (worktree clean). overview·index 행은 분석 목적 확인 후 작성.

## [2026-10-16] create | searxng overview 1~2절 작성
- `reports/searxng/overview.md` 1절(목적: 학습+AI 검색 도구 설계 참고), 2절(소스 구성, 주요 기능, AI 연동), `index.md` 행 추가. 3절 구조도·실행 흐름은 미작성.

## [2026-10-16] update | searxng 주요 기능 정리로 마무리
- `reports/searxng/overview.md` 1절 목적을 '주요 기능 파악'으로 축소, 2절에 봇 제한·자동완성·프라이버시 행 추가, 3절은 그리지 않음으로 표시.

## [2026-10-16] update | searxng 분석 마무리
- `reports/searxng/overview.md` 2절에 '한 번의 검색이 처리되는 방식'(engine별 URL, 사전 수집 없음, 질의 확장 없음) 추가, 5절에 next 링크.
- `reports/searxng/next.md` 작성. 분석은 주요 기능 수준에서 종료.

## [2026-10-16] create | context-mode overview 1~2절
- `artifacts/context-mode/repo-metadata.txt`, `reports/context-mode/overview.md`(목적: hook 트리거·강제 학습), `index.md` 행 추가. 3절 이후 미작성.

## [2026-10-17] query | context-mode Q1 Claude Code hook 정의 방식
- `reports/context-mode/questions/q1-claude-code-hook-definition.md` 작성, overview 4절 링크.

## [2026-10-17] query | claude-devtools Q2 attachment·system prompt
- `reports/claude-devtools/questions/q2-attachment-and-system-prompt.md` 작성, `artifacts/claude-devtools/log-format-demos/attachment_types.py`·`2026-10-17-attachment-output.txt` 추가.
- `reports/claude-devtools/capabilities/claude-code-session-log-reading.md`에 R-15(`attachment` 보존, 변경)·T-07·A2 Attachment 행·B1 행 추가, 미결정에 `prompt_snapshot` 완전성 추가. overview 4절 링크.

## [2026-10-17] create | 세션 로그 HTML 뷰어
- `artifacts/claude-devtools/session-viewer/render_session.py` 작성(R-04·R-09·R-11·R-15 적용, `--check` 자체 검사). system prompt는 첫 `prompt_snapshot`의 `cliPrefix`+`systemPrompt`+`tools`로 표시.
- 스펙 R-15 미결정·Q2 미확인을 한 세션 관찰 결과로 갱신(스냅샷 5개 모두 `systemPrompt` 동일, `cliPrefix`·`tools`는 별도 필드).

## [2026-10-17] create | claude-devtools 기능 스펙 session-picker
- `reports/claude-devtools/capabilities/claude-code-session-picker.md` 작성(draft): 저장소·worktree 묶기, 세션 쪽 나누기, 날짜 그룹·고정·숨김·정렬. 근거는 `1486f20`의 GitIdentityResolver·WorktreeGrouper·ProjectScanner.listSessionsPaginated·DateGroupedSessions·ConfigManager.
- 미결정: 노이즈 세션 수 불일치(R-05), 삭제된 worktree 미병합(R-03), `most-context`의 `contextConsumption` 출처(R-11). `overview.md` 5절·`index.md` 링크 추가.

## [2026-10-17] update | session-picker worktree 제외, 세션 목록 서버
- `reports/claude-devtools/capabilities/claude-code-session-picker.md`: R-01~R-04 채택을 `제외`로, 적용 목적에 "worktree는 무시, 프로젝트 폴더 하나 = 선택지 하나" 결정 추가.
- `artifacts/claude-devtools/session-viewer/serve.py` 작성: `~/.claude/projects`를 훑어 프로젝트 → 세션(날짜 그룹, 최근순) 목록을 보여 주고 누른 세션을 `render_session`으로 렌더링(127.0.0.1만). curl로 목록·프로젝트·세션 200, 경로 조작·없는 세션 404 확인.

## [2026-10-17] update | 세션 뷰어 가독성 개선
- `artifacts/claude-devtools/session-viewer/render_session.py`: system prompt를 로그 조각(13~16개) 대신 한 덩어리로, 도구 정의는 이름별 접기, attachment·도구 입력은 JSON 대신 `key: 값` 텍스트(여러 줄 문자열은 실제 줄바꿈)로 표시. 같은 type이 1개면 번호 접기 없이 바로 표시.

## [2026-10-17] create | agent-skills clone, overview 1~2절
- `repos/agent-skills`(`aeac41d`, 0.6.13) clone, `artifacts/agent-skills/repo-metadata.txt`, `reports/agent-skills/overview.md`, `index.md` 행. hook 3종(session-start, simplify-ignore, sdd-cache) 확인, 플러그인이 hook을 등록하지 않음. 3절 이후 미작성.

## [2026-10-17] query | agent-skills Q1 hook 설정·트리거 동작
- `reports/agent-skills/questions/q1-claude-code-hook-setup-and-trigger.md` 작성, overview 4절 링크.

## [2026-10-18] create | Scrapling clone, overview 1~2절, Q1 정적/동적 판단·봇 차단 우회
- `repos/Scrapling`(`7a68493`, 0.4.15) clone, `artifacts/Scrapling/repo-metadata.txt`, `reports/Scrapling/overview.md`, `questions/q1-static-dynamic-and-bot-evasion.md`, `index.md` 행.
- 확인: 정적/동적 자동 판단 코드 없음(사용자가 fetcher 선택). 우회는 curl_cffi TLS 지문·실제 헤더 → patchright 스텔스 브라우저 → Turnstile 위젯 좌표 클릭(최대 3회) + 프록시 로테이션. 실행 확인 없음, archify 생략.

## [2026-10-18] query | Scrapling Q2 봇 차단 대응에서 배울 점
- `reports/Scrapling/questions/q2-bot-evasion-lessons.md` 작성, overview 4절 링크. 추가로 `_page.py`·`navigation.py`·`throttle.py`·`cache.py`·`spiders/engine.py`·`docs/spiders/proxy-blocking.md`를 읽음.
- 정정: Q1의 "정적→동적 승격 권장 흐름을 문서에서 확인 못 함"은 오류. proxy-blocking.md에 차단 시 `sid`를 stealth 세션으로 바꾸는 예제가 있어 Q1 수정. 기본값(robots 미준수, autothrottle 꺼짐, 지연 0) 확인.

## [2026-10-20] ingest | hyperframes clone, overview 1~2절
- `repos/hyperframes`(`b7fa007`, 0.8.181) clone, `artifacts/hyperframes/repo-metadata.txt`, `reports/hyperframes/overview.md`, `index.md` 행.
- 확인: README·determinism·frame-adapters 문서, 패키지 구성, 렌더 경로(`frameCapture.ts` beginFrame, `streamingEncoder.ts` ffmpeg spawn), 어댑터 파일 목록, 레지스트리 블록 210·컴포넌트 238, 스킬 21개. 실행·archify 없음.

## [2026-10-20] query | hyperframes 사용 방식(스킬 vs 앱 vs CLI)
- `README.md`, `skills/hyperframes-cli/SKILL.md`, `packages/cli/src/templates/blank/index.html`을 읽고 overview 2절에 "사용 방식" 소절 추가.

## [2026-10-20] ingest | hyperframes Prompt Guide 34페이지 수집
- `artifacts/hyperframes/crawl_prompt_guide.mjs`(fetch, Playwright 불필요)로 `https://hyperframes.heygen.com/<page>.md`를 받아 `artifacts/hyperframes/prompt-guide/`에 레벨별 폴더·순번 파일로 저장(744K, `manifest.json`). 목록·순서는 `repos/hyperframes/docs/docs.json` "Prompt Guide" 그룹. 내용 분석은 아직 안 함(후보 원재료).

## [2026-10-20] ingest | hyperframes Prompt Guide 한국어 번역 34페이지
- Haiku 서브에이전트 10개(파일 2~4개씩)가 `artifacts/hyperframes/prompt-guide/`를 번역해 `official-ko/hyperframes/`에 같은 디렉터리 구조로 저장. 26개 파일에 공통인 `DocsVideo` 컴포넌트 코드(약 250줄)는 번역 대상에서 빼고 플레이스홀더로 바꿨다가 번역 후 원본 그대로 복원.
- 검증: 원문 대비 제목·코드 펜스·표 행·목록 항목·JSX 태그 수, 코드 블록 내용, URL 집합이 34개 모두 일치. 예외 1건: 묶음 0이 2개 파일의 `llms.txt` URL을 `.com`→`.ai`로 바꿔서 직접 되돌림. 줄 수는 일부 파일에서 문단 줄바꿈을 합쳐 줄었음(내용 누락 아님).
- 번역 품질(용어 일관성, 어색한 문장)은 검수하지 않음.

## [2026-10-21] ingest | ai-job-search clone, overview, archify 2개
- `repos/ai-job-search`(`e16acee`, MIT) clone, `artifacts/ai-job-search/repo-metadata.txt`, `reports/ai-job-search/overview.md`·`next.md`, `index.md` 행.
- 읽음: README, `CLAUDE.md`, `AGENTS.md`, `.claude/commands/apply.md`·`rank.md`, `job-scraper/SKILL.md`, 에이전트 3개, `tools/` 주요 파일 docstring과 핵심 함수. 실행: `posting_guard`, `make_key`, `overall_score`(`artifacts/ai-job-search/tools-demos/`). `pytest` 없어 테스트는 안 돌림.
- archify: `diagrams/structure`(architecture), `flow`(workflow, `/apply`). 9개 산출물 검사와 4개 뷰포트 `visual-check` 통과, 시각 검토는 안 함. flow는 처음 세로 넘침으로 실패해 레인 3개로 줄여 통과.

## [2026-10-21] query | ai-job-search 평가·글쓰기·면접 (Q1~Q3)
- 사용자 요청: 검색·공고 가져오기는 제외하고, 평가 방식·지원서 글쓰기·면접 진행을 자신에게 적용할 관점으로. `reports/ai-job-search/questions/q1~q3` 작성, overview 4절 링크, `next.md` 갱신.
- 읽음: `04-job-evaluation.md`, `03-writing-style.md`, `05`·`06`·`07`·`08`, `interview.md`, `apply.md` Step 2~4, `setup.md` 추론 규칙, `cover_example.tex`. 실행 없음. 레포에 실제 산출 예시는 없고 `*_example.tex`는 뼈대뿐.

## [2026-10-21] query | ai-job-search Q4~Q6: /setup, /outcome, /upskill·/expand
- 사용자 요청으로 `reports/ai-job-search/questions/q4-profile-setup.md`, `q5-outcome-calibration.md`, `q6-upskill-expand.md` 작성(설명 스킬 `explain-clearly`의 순서: 결론 한 문장, 비유와 한계, 실제 사례, 흔한 오해). overview 4절 링크와 `next.md` 갱신.
- 읽음: `setup.md` 전체, `outcome.md` 전체, `upskill/SKILL.md` 전체, `expand.md` 전체, `rank_state.py`의 `gaps` 저장(:447, :486). 실행 없음.
- 정정: 앞 세션에서 overview 4절에 Q1~Q3 링크를 넣었다고 보고했으나 치환 실패로 빠져 있어 이번에 반영. q1에 "구간 안의 숫자를 고르는 규칙 없음" 추가.

## [2026-10-22] workflow | 기능 스펙 절차 개편: 기능 지도 → 범위 승인 → 원본 동작 스펙
- Codex(gpt-6.1-sol)와 11라운드 토론, defuddle(`9db7260`)로 지도·하위 스펙 시뮬레이션(scratch, reports 미작성). 지도 일부(추출기 등록 24개, `parseAsync` 분기)는 원본과 대조.
- 바꾼 것: `OSS_ANALYSIS_WORKFLOW.md` 서두·1~6장(읽기 기본값·제외 목록, 기능 지도, 부속 서비스 포함 여부를 묻는 범위 승인 단계, 원본 동작 스펙, C-ID 코드 참조, 통합 검토, 보고 2단), 7장 검증 수준 R-ID 단위. `SCHEMA.md` `depends`·`status`·`sources`. 템플릿 capability-spec(A/B·채택 열·클린룸 제거, 1부 동작/2부 근거/적용 메모), capability-request(지도 행 지시문, 재구현 제공 범위), overview(라이선스·범위·기능 지도), request(스펙 범위), next(다음 기능). `AGENTS.md` 라우팅.
- 기존 claude-devtools 스펙 2개는 이전 형식 그대로 두고, 다음 수정 때 옮긴다.
- 스킬 `oss-repo-spec` 추가(`.agents/skills/oss-repo-spec/SKILL.md`, `.claude/skills/`에 심볼릭 링크): 위 절차를 기준 고정 → 지도 → 구조도 → 범위 승인(멈춤) → 기능별 스펙 → 통합 검토 순서로 실행.

## [2026-10-22] delete | CodeWiki, e2e, folo, jev-ultrafast, knowledge-catalog, rsshub
- Removed `repos/`, `reports/`, `artifacts/`, `deepwiki-ko/` entries of these six repos at user request, and their rows from `index.md`. Earlier log entries are kept as history.

## [2026-10-22] ingest | gpt-researcher 기능 지도와 구조도 (범위 승인 대기)
- `oss-repo-spec`으로 새 레포 분석 시작. `repos/gpt-researcher`를 `--depth 50`으로 clone(SHA `3582a68`), 작업트리 clean, `artifacts/gpt-researcher/repo-metadata.txt` 작성. 라이선스는 LICENSE(Apache 2.0)와 pyproject·setup.py(MIT) 표기가 어긋나 overview에 그대로 기록.
- 읽음: README, pyproject, `agent.py`, `skills/researcher.py`·`writer.py`·`deep_research.py`·`context_manager.py`, `actions/retriever.py`, `scraper/scraper.py`, `context/select.py`·`jev_filter.py`, `config/variables/default.py`, `llm_provider/generic/base.py`, `backend/server/*`·`chat/chat.py`·`report_type/*`, `multi_agents/agents/orchestrator.py`, `deep_agents/agent.py`, cli.py. 실행 없음, 테스트·docs·frontend 컴포넌트·evals 코드는 열지 않음.
- 쓴 것: `reports/gpt-researcher/overview.md`(기능 지도 21행·공유 계약 3개·그림 해설), `diagrams/structure.json`·`.html`(archify finalize 4게이트 통과, 시각 검토 미실시), `next.md`. `index.md`에 행 추가. 스펙 범위는 사용자 승인 전이라 기능 스펙은 쓰지 않음.

## [2026-10-22] capability | gpt-researcher 기능 스펙 9개 작성 (ready 5 / draft 4)
- 사용자 범위 승인(연구 파이프라인·소스 모드·Retriever·스크래퍼·컨텍스트 선별·보고서 작성·상세 보고서·Deep Research·MCP 연동, 벡터스토어 경로·LLM 설정 등은 제외)에 따라 서브에이전트(sonnet, effort high)로 `reports/gpt-researcher/capabilities/` 스펙 9개를 병렬로 썼다. 선행 순서대로 3개 → 5개 → 1개 파도로 나눠 시작했고, 보고서 작성 스펙은 서브에이전트가 파일 쓰기를 거부당해 사용자 확인 뒤 메인 세션이 그대로 저장했다.
- 오프라인 실행(LLM·네트워크·설치 없이 소스 줄을 대체물과 함께 실행): `artifacts/gpt-researcher/{scrapers,context-selection,deep-research,report-writing,source-modes,mcp,detailed-report}-demos/`.
- 통합 검토: 스펙 9개의 frontmatter·depends·코드 줄 범위가 존재하는지 확인했고, 스펙 사이 어긋남을 고쳤다(research-pipeline에 MCP 사전 실행 포인터, report-writing의 `get_draft_section_titles` 설명, context-selection의 detailed-report 링크, deep-research `depends`에 research-pipeline 추가). overview 지도의 9행에 스펙 링크·상태·진입점 정정(`_search` 미사용, 초기 검색, `DEEP_RESEARCH_*` 설정 키 등)과 공유 계약 URL 안전성, 대표 흐름을 반영했다.
- 남은 미결정 4건은 `next.md`에 있다. 재구현 검증은 하지 않았다.

## [2026-10-22] ingest | herdr-plugin 폴더 신설, herdr 플러그인 4개 overview (지도만)
- `herdr-plugin/`(trading/과 같은 방식: `repos/`·`artifacts/`·`reports/`, `GUIDE.md`, `repos.lock.tsv`)을 만들고 herdr-bar(`261de9b`), herdr-projects(`8258d96`), herdr-nvim(`3ca8671`), herdr-auto-title(`69d7182`)를 `--depth 50`으로 clone. 모두 clean, 라이선스 MIT. `.gitignore`에 `/herdr-plugin/repos/` 추가.
- 사용자 지시로 archify 구조도와 기능 스펙은 만들지 않고, 레포마다 `reports/<repo>/overview.md`(기능 지도·공유 계약·글로 쓴 구조 해설)만 서브에이전트(sonnet)로 병렬 작성. 읽기만 했고 빌드·실행 없음, herdr 서버 쪽 동작은 미확인으로 표시.

## [2026-10-22] ingest | gpt-researcher Q1 서브쿼리 결과 합치기
- 사용자 질문("서브쿼리를 어떻게 합치게 되는가")을 서브에이전트(sonnet, effort high)에 탐색 범위를 정해 맡겼다. 합치기(`researcher.py:385-408`), 서브쿼리 하나의 처리, URL 중복, MCP 결합, 길이 제한, 실패 처리를 읽고 가짜 검색·스크래퍼로 원본 합치기 소스를 실행했다(`artifacts/gpt-researcher/context-merge-demos/`). 메인 세션이 `_get_new_urls`, 합치기 코드, 길이 제한 Grep을 다시 확인했다.
- 쓴 것: `reports/gpt-researcher/questions/q1-subquery-context-merge.md`, `overview.md` 4절 링크. 결론은 별도 병합 로직 없음, `" "`로 이어 붙임, 중복은 URL 단위로만 제거, 합친 뒤 길이 제한 없음.
- 같은 날 스펙 에이전트 3개(Deep Research, 보고서 작성, 상세 보고서)가 "백그라운드 작업이 남았다"며 멈추지 않아 중단했다. 그 사이 `detailed-report.md` R-31 행에서 줄바꿈 표기가 실제 줄바꿈으로 바뀌어 표 행이 쪼개져 있던 것을 되돌렸고, 스펙 9개의 표를 다시 검사해 열 개수 불일치가 없음을 확인했다.

## [2026-10-22] ingest | gpt-researcher Q2 합친 뒤 과정, 프롬프트·도구 위치
- 사용자 질문(합친 뒤 전처리 여부, 최종 개수, 보고서 전까지의 과정, LLM 프롬프트와 도구 정의 위치)에 대해 `researcher.py:212-240`, `agent.py:343-413`, `prompts.py`의 프롬프트 함수 전체, `curator.py`, `mcp/research.py`, `utils/tools.py`, `backend/chat/chat.py`, `deep_agents/tools.py`를 읽고, 기존 capabilities 스펙의 해당 줄 번호(R-ID, C-ID)를 찾아 대응시켰다. 실행 없음.
- 쓴 것: `reports/gpt-researcher/questions/q2-prompts-tools-and-pre-report-flow.md`, `overview.md` 4절 링크. 프롬프트 13종 중 스펙에 정리된 것은 9종, 도구 3곳 중 스펙에 정리된 것은 MCP 1곳이다.

## [2026-10-22] ingest | prompt-eval 폴더 신설, dspy·promptfoo·prompt-optimizer clone (초기 작업)
- `prompt-eval/`(herdr-plugin/과 같은 방식)을 만들고 dspy(`3fdb93f`, main), promptfoo(`dfe2d45`, main), prompt-optimizer(`a201f47`, develop)를 `--depth 50`으로 clone. 목적은 내 스킬·프롬프트의 평가, 모델 비교, 개선에 쓸 도구 파악. `.gitignore`에 `/prompt-eval/repos/` 추가.
- 3개 모두 작업트리 clean. LICENSE 파일 확인: dspy MIT, promptfoo MIT, prompt-optimizer AGPL-3.0-only.
- `GUIDE.md`, `repos.lock.tsv`, `artifacts/<repo>/repo-metadata.txt` 작성. overview와 기능 지도는 쓰지 않음. 먼저 볼 곳(`promptfoo`의 `claude-agent-sdk.ts`와 `optimizer/`, dspy `teleprompt/`)은 디렉터리·grep 수준의 후보다.

## [2026-10-22] ingest | prompt-eval 3개 레포 overview(기능 지도·구조도), 스펙 범위 승인 대기
- oss-repo-spec 1~3단계를 레포마다 서브에이전트(sonnet 계열)에 병렬로 맡겼다. 레포 코드는 읽기만 했고 설치·빌드·실행은 없다. 레포마다 `overview.md`(기능 지도, 공유 계약, 목적 질문 Q1~Q3 초기 답, 그림 해설)와 `diagrams/structure.{json,html}`(archify deliver 검증, 로컬 Chrome visual-check 통과, 시각 검토는 스크린샷 일부만)을 썼다.
- 기능 지도 행 수: dspy 27(핵심 24/부속 3), promptfoo 27(핵심 19/부속 8), prompt-optimizer 21(핵심 12/부속 9). 모두 스펙 미작성, 범위 승인 전.
- 메인 세션이 보고 중 3건(promptfoo `skill-used` 어서션, dspy GEPA `skills` 인자, prompt-optimizer MCP 도구 이름)을 grep으로 다시 확인했다. `visual-check` 부산물은 `artifacts/prompt-optimizer/structure-visual-check/`, `artifacts/promptfoo/structure-visual-check/`에 있다.
- `index.md`에 3행 추가(임시 "클론만 한 레포" 절은 삭제), `prompt-eval/GUIDE.md` 현재 단계 갱신.

## [2026-10-22] ingest | gbrain overview(기능 지도 44행·구조도), 스펙 범위 승인 대기
- `repos/gbrain`에 clone(`63f62b2c`, master, 0.60.371.0, 작업트리 clean)하고 `artifacts/gbrain/repo-metadata.txt`를 썼다. 라이선스: 루트 MIT(Garry Tan), 하위 LICENSE 4개(company-brain MIT, skillpack-reference 자리표시자, node 벤더, postgres UNLICENSE).
- 추적 파일이 12,864개라 영역 6개(저장·쓰기 / 검색·그래프 / 메모리 / 수집·소스 / 서빙·접근 / 잡·운영·스킬)를 서브에이전트가 읽기 전용으로 조사했다. 보고는 후보로 읽고 메인 세션이 코드에서 다시 확인한 것: 엔진 기본값, 쓰기 진입점, 스키마 버전 264, 소스 해석 7단계, `IngestionDaemon` 미연결, 사이클 30단계, `remote:false` 위치, 발행 게이트 위치, scope 6종, 검색 모드 번들, `facts` DDL 위치. 보고 원문은 파일로 보존하지 않았다(대화에만 있음). 나머지 행의 세부는 서브에이전트 보고 기준이다.
- 쓴 것: `reports/gbrain/overview.md`(기능 지도 44행 — 핵심 34/부속 10, 공유 계약 4, 대조 범위·문서와 구현 차이·미탐색), `reports/gbrain/diagrams/structure.{json,html}`(archify deliver 통과, visual-check 통과, 시각 검토는 1440×900 light 한 장). 부산물은 `artifacts/gbrain/structure-visual-check/`. 스펙은 쓰지 않았다.
- `index.md`에 gbrain 행 추가. 다음: 사용자가 스펙 범위를 승인하면 `next.md`를 쓰고 4장으로 간다.

## [2026-10-22] ingest | gbrain Q1(개요·Claude 기본 메모리와의 차이)
- 질문에 답하려고 `src/core/verbs.ts` `remember` 핸들러, `src/core/facts-fence.ts`·`facts/fence-write.ts` 머리 주석, `persistence/memory-mutations.ts`의 fence 사용, `docs/architecture/system-of-record.md`, `docs/guides/memory-boundaries.md`를 읽었다. 실행은 하지 않았다.
- 쓴 것: `reports/gbrain/questions/q1-what-it-is-vs-builtin-memory.md`, `overview.md` 4절 링크. Claude Code 기본 메모리 열은 이 세션 환경을 관찰한 것이고 claude.ai 앱 메모리는 미확인이다.

## [2026-10-22] update | gbrain Q1 후속("중앙 메모리 + .md" 범위)
- `persistence/memory-mutations.ts` `planRememberTarget`(70~135줄)와 `docs/architecture/system-of-record.md`(26~36, 79~100줄)를 읽었다. 실행은 하지 않았다.
- `reports/gbrain/questions/q1-what-it-is-vs-builtin-memory.md`에 4절 추가(.md가 원본이지만 엔티티 없이 저장한 사실·쓰기 설정 꺼짐·서브에이전트 샌드박스·이력/철회 장부는 DB에만 있음), `overview.md` 4절 한 줄 갱신.

## [2026-10-22] workflow | prompt-eval 방향 결정: dspy 제외, 두 레포에서 필요한 기능만 선별
- 사용자 결정: dspy는 스펙 범위에서 제외(overview 1절 "스펙 범위", `prompt-eval/GUIDE.md`, `index.md`에 이유 기록). promptfoo와 prompt-optimizer에서 필요한 기능만 골라 스킬 평가·개선·모델 적합도 기록 환경을 만든다.
- 4단계 범위 승인용 선별안을 사용자에게 제시했다. 승인 전이라 두 레포 overview 1절 "스펙 범위"는 아직 바꾸지 않았다.

## [2026-10-22] capability | prompt-eval 기능 스펙 21개 작성(promptfoo 15, prompt-optimizer 6)
- 사용자 승인 범위(2026-10-22)대로 스펙을 서브에이전트(레포·기능별, 4개 웨이브)에 맡겨 썼다. 선행 계약부터: 공유 계약 4+1개, 기능 14+5개. 작업자는 자기 스펙 파일만 썼고 지도·index·log는 메인 세션이 고쳤다. 원본은 읽기만 했고 설치·빌드·실행·모델 호출은 없다(`실행 확인` 없음).
- 선행 스펙이 서로 지적한 정정을 다시 맡겨 반영했다: config-loading(변수 파일 오류가 단계 목록 생성 중에 남), provider-contract(`PROMPTFOO_DELAY_MS` 분기 도달 경로), eval-run(`--suggest-prompts`는 n회 호출·동시 4·대화형 선택), template-rendering(기본 템플릿 선택 R-17 확정, 이미지 템플릿은 범위 밖). 미결정이 남았던 스펙(agent-providers, script-bridges, llm-evaluation, prompt-optimize, iterate-rewrite)은 읽을 수 있는 코드를 읽어 닫았고 외부 라이브러리 동작은 확인 한계로 옮겼다.
- 결과: promptfoo ready 15 / draft 0, prompt-optimizer ready 6 / draft 0. 두 overview의 지도 상태 칸을 링크와 `ready`로 바꾸고 틀린 서술(Skill 도구 추가 조건, 약 120개 factory, 어서션 핸들러 줄 번호, generate 호출 수, 정렬 규칙, 4개 스냅샷, 구조화 비교 조건)을 고쳤다. `next.md` 2개 추가. 빈 파일 `eb-ui.md`(오타로 생긴 0바이트)를 삭제했다.
- 남은 결정: `agent-workspace`(`copy_working_dir`·`workspaceDiff`)를 별도 스펙으로 뺄지, 웹 UI를 그대로 쓸지 새로 만들지는 사용자 결정 대기. 재구현 검증(4장 6번)은 요청이 없어 하지 않았다.
## [2026-10-23] update | defuddle 재clone 및 overview.md 최초 작성 (지도만)
- `repos/defuddle`가 삭제된 상태라 `https://github.com/kepano/defuddle.git`을 현재 HEAD(`556d74e8c8fd68c49912d4b11a4ae9ec04d7b2b5`, `0.19.5-2-g556d74e`)로 새로 clone. 이전 캡처(`9db7260`, `0.18.1`) 대비 `git diff --stat`로 343개 파일 변경 확인(`bilibili`/`gmail` 추출기 추가, `src/frontmatter.ts` 신설, `AGENTS.md` 보안 규칙 신설, CI 워크플로 추가, website에 Stripe 과금·API 키·Durable Objects 추가).
- README·package.json·`src/defuddle.ts`·`src/extractor-registry.ts`·`src/node.ts`·`src/cli.ts`·`src/frontmatter.ts`·`src/utils/dom.ts`·`website/src/index.ts`·`website/src/convert.ts`·`website/wrangler.toml`을 코드로 읽고 기능 지도 10행(핵심 8 + 부속 2) 작성, archify 전체 모듈 구조도(`reports/defuddle/diagrams/structure.{json,html}`, finalize validate/deliver/check/browser-check 통과, 교차선 시각 재검토는 안 함) 1개 작성. README Options 표에 없는 `removeContentPatterns` 옵션을 코드에서 발견해 문서-구현 차이로 기록.
- 쓴 것: `reports/defuddle/overview.md`(신규), `reports/defuddle/initial-capture.md`(overview 링크 한 줄 추가), `artifacts/defuddle/repo-metadata.txt`(새 SHA로 갱신), `index.md`(defuddle을 "첫 수집만" 표에서 "분석한 레포" 표로 이동), `reports/defuddle/next.md`(신규).
- 지도 요약을 보여주고 스펙 범위를 물은 결과, 사용자가 "지도만 유지(스펙 보류)"를 선택했고 website 부속 2행(변환 API, API 키·과금)은 제외로 확정했다. 기능 스펙(4장)은 시작하지 않음, 후보는 `next.md` 3절에 기록.

## [2026-10-23] ingest | defuddle Q1 지원 사이트·defuddle.md·Cloudflare Worker·fetch 방식
- 사용자 질문(지원 사이트 목록, defuddle.md/API 키의 정체, Cloudflare Worker가 왜 나오는지, Puppeteer/Playwright 헤드리스 브라우저 사용 여부)에 답했다. `src/extractor-registry.ts` 등록 순서 전체, `website/src/index.ts`의 과금·Stripe·Durable Object 로직, `website/wrangler.toml`, `src/fetch.ts`의 `fetchPage()`, `src/utils/linkedom-compat.ts`를 코드로 확인하고 저장소 전체에서 `puppeteer|playwright|headless|chromium`을 검색해 0건임을 확인했다.
- 쓴 것: `reports/defuddle/questions/q1-supported-sites-and-website-service.md`, `overview.md` 4절 링크. 결론: 등록 24개 중 실제 "사이트"는 21개(+패턴 매칭 2개 + 범용 폴백 1개), defuddle.md/API 키는 라이브러리와 별개인 Cloudflare Worker 상용 서비스, 헤드리스 브라우저는 쓰지 않고 평범한 `fetch()` + `linkedom`(JS 미실행) 조합이다. 사용자가 세션 초반에 기능 스펙을 보류하기로 해 스펙 트리거는 다시 묻지 않음.

## [2026-10-23] ingest | defuddle Q2 YouTube 자막 가져오는 방식
- 사용자 질문("fetch로 가져온 HTML 안에 자막이 숨어있는 거냐")에 답했다. `src/extractors/youtube.ts`의 `extractAsync()`(95~106행), `parseInlineJson()`(566~602행), `fetchPlayerData()`의 InnerTube iOS/Android/Web 3단 폴백(796~888행), `fetchCaptionXml()`의 SSRF 방지 호스트 검사(649~681행), `parseTranscriptXml()`(983행~), `fetchChapters()`(890~919행)를 코드로 읽었다. 실행(실제 네트워크 요청)은 하지 않음.
- 쓴 것: `reports/defuddle/questions/q2-youtube-transcript-fetch.md`, `overview.md` 4절 링크. 결론: 처음 fetch한 HTML에는 자막 트랙 URL 목록만 들어있고, 실제 자막 텍스트는 그 URL로 별도 요청해야 받는다. defuddle은 신뢰성을 위해 YouTube 비공식 InnerTube API에도 추가로 질의한다(최대 3회 네트워크 요청 체인). 브라우저 확장 환경에서는 "자막 보기" 버튼을 실제로 클릭하는 별도 DOM 경로가 있다는 점도 구분해 기록.

## [2026-10-23] ingest | defuddle Q3 YouTube 언어 지정 방법 및 "가끔 아랍어" 버그 원인
- 사용자 질문(언어 우선순위 지정 가능 여부, CLI로 받을 때 가끔 아랍어 자막이 나오는 이유)에 답했다. `src/cli.ts`→`src/node.ts`→`pickCaptionTrack()`(`src/extractors/youtube.ts:229-250`)의 `--lang` 처리 순서, `getDefaultCaptionTrack()`/`getOriginalLanguageTrack()`의 폴백 체인을 코드로 읽고, `git log`/`git show f6ca46d`로 이 증상과 정확히 일치하는 과거 버그(GitHub #410, 자동 더빙 영상에서 기본 자막 인덱스 부재 시 알파벳순 0번째 트랙 선택)와 그 수정 커밋을 찾았다. `git tag`로 마지막 릴리스(`0.19.5`)가 수정 커밋보다 먼저임을 확인해 npm 배포 여부는 추론으로 남기고 실제 레지스트리 확인은 하지 않았다(외부 접속, 사용자 동의 필요).
- 쓴 것: `reports/defuddle/questions/q3-youtube-language-priority-and-arabic-bug.md`, `overview.md` 4절 링크. 결론: `--lang`으로 지정 가능(최우선), 미지정 시 기본 추측 실패하면 알파벳순 0번째(종종 Arabic)로 빠지는 버그가 있었고 분석 SHA(`556d74e`)에는 수정이 포함돼 있으나 npm 정식 배포 여부는 미확인.

## [2026-10-23] ingest | defuddle Q3 후속 — npm 배포 여부 실행 확인
- 사용자 요청으로 `registry.npmjs.org/defuddle` 공개 API를 curl로 받아 확인했다(외부 접속, 사용자 동의 하에 실행). `dist-tags.latest=0.19.5`, 배포 시각 `2026-10-10T15:35:10.787Z` 확인. `git log --date=iso-strict`로 태그 커밋(`e87d416`, 15:32:07Z)·버그 수정 커밋(`f6ca46d`, 17:42:13Z)·분석 HEAD(`556d74e`, 17:59:08Z)를 UTC로 대조해 수정이 npm 배포 2시간 10분 뒤에 들어갔음을 확인. `.github/workflows/release.yml`로 "태그 push = CI가 npm publish" 구조도 확인.
- 쓴 것: `reports/defuddle/questions/q3-youtube-language-priority-and-arabic-bug.md`에 "npm 배포 여부" 절 추가(미확인 → 실행 확인으로 격상), `overview.md` 4절 요약 갱신. 결론: `npx defuddle`/`npm install defuddle`는 현재도 버그 있는 `0.19.5`를 받는다. 우회책은 `--lang` 명시.

## [2026-10-24] ingest | herdr-plugin에 herdr-mobile-relay, ovis, collie overview 추가 (지도만)
- `herdr-plugin/`에 herdr-mobile-relay(`278b8c2`, AGPL-3.0-or-later), ovis(`5e44913`, MIT), collie(`c6a690d`, MIT)를 `--depth 50`으로 clone. 모두 main, clean. `repos.lock.tsv`, `artifacts/<repo>/repo-metadata.txt`, `GUIDE.md` 분석 대상 표, `index.md` 행을 갱신.
- 사용자 지시로 graphify·archify 시각화와 기능 스펙은 만들지 않고, 레포마다 `reports/<repo>/overview.md`(기능 지도·공유 계약·글로 쓴 구조 해설)만 서브에이전트(sonnet) 3개로 병렬 작성. 기능 지도 행: herdr-mobile-relay 24, ovis 32, collie 37. 읽기만 했고 빌드·실행 없음(`실행 확인` 없음), herdr 서버 쪽 동작은 미확인으로 표시.
- 메인 세션 점검: 각 레포의 LICENSE, `herdr-plugin.toml`의 actions·panes·startup·events 개수를 직접 확인해 보고와 일치함을 봤다. 줄 번호는 서브에이전트가 자체 점검했고 메인 세션은 전수 재검증하지 않았다.

## [2026-10-24] capability | gbrain 기능 스펙 7개(질문 ①~④ 범위) + 통합 검토
- 사용자 질문(마크다운 저장 위치·방식, 메모리 호출 트리거, 필요한 것만 LLM에 건네는 방법, 자동 저장 판단)에 맞춰 스펙 범위를 8행(1, 2+3 합본, 6, 11, 12, 16, 37)으로 승인받고 서브에이전트로 선행 순서(37·1 → 2+3 → 6 → 11 → 12·16)대로 작성했다. 읽기만 했고 `bun`이 없어 DB·핸들러·외부 공급자는 실행하지 못했다. 순수 함수는 `deno`로 발췌 실행해 `artifacts/gbrain/*-demos/`에 두었다.
- 쓴 것: `reports/gbrain/capabilities/{ai-gateway,engine-and-schema,page-storage-and-import,hybrid-search,memory-verbs,fact-extraction,ambient-context}.md`(모두 ready), `reports/gbrain/next.md`, `overview.md`(1절 범위·목적, 지도 상태·선행 보정, 통합 흐름·통합 검토).
- 메인 세션이 코드로 재확인해 고친 것: write-through로 파일도 쓰는 경로(1행 R-26 추론→코드 확인, 분할 저장 기본 `'on'`), 의미 캐시 비활성(`query-cache.ts:35`), `classifyAgainstCandidates` 호출자 없음, `captureGateDecision`, HTTP MCP의 `metaHook`과 push 경로의 핫 사실(11행 R-39), 마이그레이션 259개, 지도 선행 `38`→`37`. C-ID 198개의 줄 범위를 스크립트로 확인하고 1건을 고쳤다. Q1 결론을 "소스에 폴더가 있을 때 파일이 원본"으로 보정했다.

## [2026-10-24] update | skills-manager, teamai-cli 최신화와 overview 재작성 (지도만, archify 생략)
- `repos/skills-manager`를 `e6dcedf`→`7a22192`, `repos/teamai-cli`를 `7ba8bcc`→`a44493f`로 pull(작업트리 clean). 사용자 지시로 archify 구조도와 기능 스펙은 만들지 않았다. 읽기만 했고 빌드·실행·테스트는 하지 않았다.
- 읽은 것: 두 레포의 명령 등록부(skills-manager `lib.rs` `generate_handler!` 124개와 CLI clap, teamai-cli `index.ts` 명령 표), 어댑터·에이전트 목록, 진입 파일 머리와 공개 함수, `git diff <이전 SHA>..HEAD` 파일 목록. skills-manager는 배포 경로(`sync_engine.rs`, `scenario_service.rs`)를 새 SHA에서 다시 읽었다.
- 쓴 것: `reports/skills-manager/overview.md`(지도 17행 + 공유 계약 2), `reports/teamai-cli/overview.md`(지도 29행 + 공유 계약 6), 각 `next.md`, `artifacts/<repo>/repo-metadata.txt`, `index.md` SHA. 두 overview에 frontmatter를 붙이고 1절에 이전 기준 대비 변경 표를 넣었다.
- 정정: skills-manager "에이전트 54개"는 틀렸다(이전 SHA 56, 지금 58). teamai-cli "리소스 타입 7종"은 이제 14종, "에이전트 20개"는 README 표 행 수이고 코드 `KNOWN_AGENTS`는 38개. 기존 질문 문서(skills-manager Q1·Q2, teamai-cli Q1)는 인용 파일이 바뀌어 재확인 대상으로 `next.md`에 적었고 고치지 않았다.

## [2026-10-24] capability | skills-manager 외부 스킬 설치·변경 확인·diff 스펙 4개 + 통합 검토
- 사용자 질문(`my-skills`가 남의 스킬을 래핑하므로 원본 변경 여부와 변경 내용을 확인하고 싶다)에 맞춰 범위를 승인받았다: 외부 스킬 설치, 출처 메타데이터(공유 계약에서 분리), 변경 확인, 원본 diff. 나머지 지도 행은 "제외: 사용자 범위". 메인 세션이 출처 메타데이터를 쓰고, 나머지 셋은 서브에이전트 3개가 병렬로 썼다. 앱·cargo·네트워크 실행 없이 코드를 읽었고, 순수 git CLI 실행 2건만 `artifacts/skills-manager/{skill-update-check,skill-source-diff}-demos/`에 두었다.
- 쓴 것: `reports/skills-manager/capabilities/{skill-source-metadata,skill-install-external,skill-update-check,skill-source-diff}.md`(모두 ready, 재구현 검증 미실행), `overview.md`(1절 범위, 지도 행 분할·상태, 공유 계약 분리, 문서와 구현의 차이, "스펙 통합 검토"), `next.md`, `index.md` 기능 스펙 칸.
- 통합 검토에서 고친 것: 출처 메타데이터가 "변경 확인은 상태 4열만 쓴다"고 쓴 서술(정규화·`source_revision` 이동도 씀), 설치 스펙의 미결정 U-01을 메타데이터 R-11·R-18로 해소, 원본 diff의 중복 R-02를 합침, well-known 직접 설치와 미리보기 확정 경로의 값 차이 반영. C-ID `경로:줄 범위` 83쌍의 시작·끝 줄을 `git show 7a22192`로 확인했다.
- 새로 확인한 것: well-known 출처는 변경 확인·diff 대상이 아니다. 새 기기에서 처음 만들어진 git 스킬은 메타데이터 파일에 리비전이 없어 확인이 `unknown`에 머문다(코드 읽기, 실행 미확인). `install_git`(앱)과 CLI `--git`은 스킬을 열거하지 않고 폴더 하나를 한 스킬로 복사한다. 문서·주석과 구현이 다른 곳 6건은 overview 2절 "문서와 구현의 차이".

## [2026-10-24] update | herdr-plugin 모바일 원격 제어 비교·추천 문서 작성
- 사용자 요청으로 herdr-mobile-relay·ovis·collie의 폰 연결 방식(Cloudflare 터널·게이트웨이·Tailscale), 설치 난이도, 모바일 UX를 비교하고 추천(ovis, 사용 목적: 자리 비운 동안 작업 지시·진행 확인·승인 응답)을 정리했다. 각 레포의 스크린샷 5장과 relay QUICKSTART, ovis INSTALL.md, collie README 설치 절을 읽었다. 실행 없음, UX 평가는 `추론`.
- 쓴 것: `herdr-plugin/reports/mobile-remote-comparison.md`, `herdr-plugin/GUIDE.md`에 링크 절 추가.

## [2026-10-24] capability | skills-manager 갱신 적용·출처 재연결 스펙 추가 (사용자 추가 승인)
- 사용자가 "1번도 조사해줘"(갱신 적용 조사)로 범위를 넓혀 `skill-update-apply`를 서브에이전트 하나로 썼다. 읽기 위주였고, 판단 규칙(해시, 사라질 파일 목록, 승인 토큰, swap, 갱신·set-source·재가져오기 결정부)을 파이썬으로 옮겨 `artifacts/skills-manager/skill-update-apply-demos/`에서 실행했다(소스 대체 범위는 스펙 2.3). 앱·cargo·네트워크는 실행하지 않았다.
- 쓴 것: `reports/skills-manager/capabilities/skill-update-apply.md`(ready, R-42·C-28·T-26), 선행 스펙 보정(`skill-source-metadata` R-08에 relink·detach와 `update_status` 표 보정, `skill-update-check` R-29 추가), `overview.md`(범위, 지도 행, 통합 검토 5개로 갱신), `next.md`, `index.md`.
- 메인 세션이 직접 확인한 것: 앱 시작 때 `reindex_or_rebuild_metadata`가 돌고 reindex가 `content_hash`를 디스크 해시로 다시 계산한다(`app_state.rs:175-179`, `sync_metadata.rs:232-261`). C-ID 30쌍 시작·끝 줄 확인. 새로 확인한 것: 갱신은 병합이 아니라 통째 교체이며 같은 경로 파일의 로컬 수정은 경고 없이 덮인다(사라질 파일만 경고). UI 결함 후보(보류 재응답 시 대화상자가 바로 닫힘)는 추론이고 앱 실행으로 확인하지 못했다.

## [2026-10-24] ingest | teamai-cli packages·mcp 조사(q2)와 cc-switch 기존 분석 재독
- 사용자가 `my-skills`에서 스킬뿐 아니라 플러그인·MCP도 다루고 싶다고 해서 두 조사를 했다. (1) teamai-cli `packages`·`mcp` 본문을 서브에이전트 하나가 읽어 `reports/teamai-cli/questions/q2-packages-and-mcp-sync.md`를 썼다. 읽기 위주, 순수 함수 복사본을 `node`로 실행(선언 해시·엔트리 해시, 소스 대체 범위는 문서에 명시)해 `artifacts/teamai-cli/packages-mcp-demos/`에 두었다. 앱·`claude` CLI·npm·네트워크는 실행하지 않았다. (2) cc-switch는 기존 `q5-skills-mcp-management.md`, `q6-mcp-per-app-conversion.md`만 읽었고 고치지 않았다. 두 문서의 SHA `d35726e`는 현재 `repos/cc-switch`에 없어(HEAD `bfaaba1`) 재확인하지 못했다.
- 메인 세션 점검: q2의 `파일:줄` 인용 32개가 모두 `a44493f`의 파일 길이 안에 있고 무작위 5개가 설명한 함수와 맞음. 나머지 동작 주장은 재검증하지 않았다.
- 쓴 것: q2, `reports/teamai-cli/overview.md` 4절 링크, `next.md`(기능 스펙 후보 2개, 답한 질문 표시).

## [2026-10-24] review | prompt-eval 스펙 21개 구현 준비 점검
- promptfoo 15개·prompt-optimizer 6개 스펙의 frontmatter, 1.4 미결정, 적용 메모 전부와 skill-calls-metadata 1부를 읽고 구현 가능성을 판단했다(`추론`, 재구현·실행 없음). 원본 재현은 문서상 준비됨(전부 `ready`, 미결정 없음)이나 재구현 검증은 아직 없다. 내 평가 환경 구현은 사용자 결정 7개, 실행으로 닫을 사실 3개, 적용 메모에 흩어진 공통 결정 8개가 남았다.
- 쓴 것: `prompt-eval/GUIDE.md` "구현 준비 점검" 절 추가, 목적과 범위 절에 링크 문장 한 줄.

## [2026-10-25] workflow | gbrain 분석을 agent-memory/ 폴더로 이동
- `reports/gbrain`, `artifacts/gbrain`, `repos/gbrain`을 `agent-memory/{reports,artifacts,repos}/gbrain`으로 옮겼다(herdr-plugin/ 방식의 주제 폴더). 이동한 문서·산출물 안의 `reports|artifacts|repos/gbrain` 경로 문자열은 `agent-memory/…`로 고쳤고(문서 본문 경로와 데모 스크립트의 절대 경로), 상대 링크는 같은 폴더 안이라 그대로다.
- `agent-memory/GUIDE.md`, `agent-memory/repos.lock.tsv`를 새로 썼고 `.gitignore`에 `/agent-memory/repos/`를 추가했다. `index.md`의 gbrain 행을 새 경로로 고쳤다. 이전 `log.md` 항목은 고치지 않았다(당시 경로 기준).

## [2026-10-25] ingest | agentmemory overview(기능 지도 38행·구조도), 스펙 범위 승인 대기
- `agent-memory/repos/agentmemory`에 clone(`70517d2b`, main, v0.9.30-52, 작업트리 clean)하고 `agent-memory/artifacts/agentmemory/repo-metadata.txt`를 썼다. 라이선스: 루트·`packages/mcp` Apache 2.0.
- 읽은 것: README(설치·파이프라인·검색·도구·설정 절), `package.json`, `tsdown.config.ts`, `iii-config.yaml`, `src/index.ts`·`config.ts`·`state/schema.ts`·`types.ts` 색인, `registerFunction` 전수 grep, `triggers/events.ts`, `hooks/session-start.ts`·`post-tool-use.ts`·`_capture.ts`, `functions/{observe,compress,context,search,remember,…}` 진입부, `mcp/tools-registry.ts`·`standalone.ts`, `cli/connect/index.ts`, `providers/index.ts`, `viewer/server.ts`, `plugin/`·`integrations/`·`deploy/` README. 서브에이전트는 쓰지 않았고 코드를 실행하지 않았다. 테스트는 열지 않았다.
- 쓴 것: `agent-memory/reports/agentmemory/overview.md`(기능 지도 38행 — 핵심 30/부속 8, 공유 계약 6, 대조 범위·문서와 구현 차이 3건·미탐색), `diagrams/structure.{json,html}`(archify deliver·visual-check 통과, 시각 검토는 1440×900 light 한 장), `next.md`. `index.md`에 agentmemory 행 추가. 다음: 사용자가 스펙 범위를 승인하면 4장으로 간다.

## [2026-10-25] update | ovis 설치·폰 접속 가이드 작성 (macOS·Windows)
- 사용자 요청으로 ovis 플러그인 설치, 텔레메트리 끄기(`OVIS_TELEMETRY=0`, `DO_NOT_TRACK=1`을 플러그인 `env` 파일에), Tailscale로 폰 접속하는 절차를 macOS와 Windows로 나눠 정리했다. `INSTALL.md`, `docs/guide.md`, `install.ps1`, `herdr-plugin.toml`, `scripts/plugin.{ts,ps1}`, `server/telemetry.ts`를 읽었다. 실행 없음.
- 쓴 것: `herdr-plugin/reports/ovis/install-and-mobile-access.md`, `GUIDE.md`와 `mobile-remote-comparison.md`에 링크 추가. 인용 줄 번호는 다시 열어 고쳤다(`install.ps1`, `plugin.ps1`).

## [2026-10-25] ingest | ai-learning/ 신설, DeepTutor·learnharness 기능 지도와 구조도, 스펙 범위 승인 대기
- 주제 폴더 `ai-learning/`(GUIDE.md, repos.lock.tsv, repos/·artifacts/·reports/)를 만들고 `.gitignore`에 `/ai-learning/repos/`를 추가했다. 두 레포를 clone했다: DeepTutor `a31d8262`(main, v1.6.15, clean, 루트 Apache-2.0), learnharness `b277ee3e`(main, v0.3.7, clean, AGPL-3.0).
- 레포별 서브에이전트 하나씩이 README·매니페스트·진입점·호출 경로를 읽고 overview(기능 지도 DeepTutor 53행 핵심 33/부속 20/공유 계약 8, learnharness 29행 핵심 19/부속 10/공유 계약 6)와 archify 구조도(deliver·visual-check 통과, 시각 검토는 각 한두 장)를 썼다. 코드 실행·의존성 설치 없음, 테스트·CI는 열지 않았다. 메인 세션은 LICENSE, 라우트 수, 문서에만 있는 `PracticeStore`, `USER_TOGGLEABLE_TOOL_NAMES` 존재를 직접 확인했고 나머지 주장은 재검증하지 않았다.
- 쓴 것: `ai-learning/reports/{DeepTutor,learnharness}/{overview,next}.md`, `diagrams/structure.{json,html}`, `ai-learning/artifacts/*/{repo-metadata.txt,structure-visual-check/}`. 기능 스펙은 아직 없다(사용자 범위 승인 전).

## [2026-10-25] ingest | claude-video(watch) 기능 지도와 구조도, 스펙 범위 승인 대기
- `repos/claude-video`에 clone(`03ceb42`, main, 스킬 v0.3.2, 작업트리 clean)하고 `artifacts/claude-video/repo-metadata.txt`를 썼다. 라이선스: 루트 MIT(하위 LICENSE 없음).
- 읽은 것: README, AGENTS.md, SKILL.md 전문, 매니페스트 4개·hooks·`.skillignore`·CHANGELOG, `watch.py`·`config.py` 전문, 나머지 스크립트는 심볼 목록과 `download_url`·`transcribe_video`·`upload_file`·`delete_file`·`setup.py` `_status`·`main`·fps 함수·상수. 테스트·CI(tests.yml)·`dev-sync.sh`는 열지 않았다. 서브에이전트 없음, 코드 실행 없음.
- 쓴 것: `reports/claude-video/overview.md`(기능 지도 11행 — 핵심 10/부속 1, 공유 계약 4, 대조 범위·미탐색), `diagrams/structure.{json,html}`(archify deliver 9/9·visual-check 통과, 시각 검토는 1440×900 light 한 장), `artifacts/claude-video/structure-visual-check/`, `next.md`. `index.md`에 행 추가. 기능 스펙은 사용자 범위 승인 후.

## [2026-10-26] workflow | 변경 파일 점검과 handoff.md 작성, 커밋·푸시
- 사용자 요청으로 `git status`(수정 23·미추적 17개 묶음)와 `index.md`·`log.md`를 대조했다. 모든 변경에 log 항목이 있었고 `claude-video`는 다른 세션의 작업이라 파일 존재와 index·log 행만 확인했다(내용 미검증). 루트 `gbrain` 삭제 11개는 `agent-memory/`로의 이동이다.
- 쓴 것: 루트 `handoff.md`(범위 승인 대기 5곳, 변경 묶음, 주의점). 커밋 대상은 원본 clone(`repos/`류)을 제외한 전부.

## [2026-10-26] ingest | roast-room 질문 q1: 좌석 간 대화와 mesh 통신
- `repos/roast-room`에 clone(`e40f406`, main, MIT, clean)하고 `artifacts/roast-room/repo-metadata.txt`를 썼다. 기능 지도는 만들지 않았다(질문 단위 분석).
- 읽은 것: `SKILL.md`, `round-prompts.md`, `council-musk.md`, `settings.json`, `app/lib/{council,anthropic}.mjs` 전문, `watch.mjs`·`server.mjs`·`seats.mjs` 일부. 코드 실행·서브에이전트 없음.
- 쓴 것: `reports/roast-room/overview.md`(간이), `questions/q1-seat-communication.md`. `index.md`에 행 추가. 결론: mesh 없음, 의장 중심 hub-and-spoke(파일/프롬프트로 카드 전달), SSE는 UI 표시용.

## [2026-10-26] update | roast-room q1 후속: 좌석 권한·스폰 주기·json 역할
- `live-room.md` 전문과 12개 좌석 frontmatter(`tools`, `maxTurns`)를 확인해 `reports/roast-room/questions/q1-seat-communication.md`에 2.4절을 추가하고, 확인된 미확인 항목 하나를 지웠다. 코드 실행 없음.

## [2026-10-27] update | DeepTutor·learnharness 목적 재정의: 스킬화 관점 지도 추가
- 사용자가 목적을 "Claude Code 같은 곳에서 쓰는 가벼운 학습 스킬(학습·추적·맞춤 자료 수집·수준별 설명·지속 관리)"로 정했다. 두 레포의 SHA 변동 없음(`a31d826`, `b277ee3`). 범위 승인은 아직 없다.
- 새로 읽은 것: learnharness `prompts/{prober,teacher,practice,shared}` 주요 파일 전문, `skills/learnharness/SKILL.md`·`references/data-format.md`, `researcher.ts` 머리, `plan.ts` 도구 설명. DeepTutor `learning/{policy,mastery}.py` 전문, `scheduler.py` 앞 120줄, `topic_generation.py`·`topic_materials.py`·`models.py` 머리, `prompts/en.yaml`, `services/memory/{store,recall}.py` 머리. 코드 실행 없음.
- 쓴 것: 두 `overview.md` 1절 분석 목적·스펙 범위 줄과 2절 끝 "스킬화 관점 지도"(기존 기능 지도는 유지). 기능 스펙은 쓰지 않았다.
- 결과: DeepTutor는 학습 추적·게이트·복습 일정(순수 로직 약 1,160줄)이, learnharness는 진단·계획·설명·연습(프롬프트 글)이 강하고 서로의 빈 곳을 채운다. 둘 다 학습자 맞춤 자료 추천은 못 찾았다. learnharness 복습 일정 없음은 grep 부정 확인.
- 발견한 차이: learnharness 계획 프롬프트는 "크기 상한 없음", `plan.ts` 도구 설명은 "5–15 노드"(강제 여부 미확인).

## [2026-10-27] capability | DeepTutor·learnharness 학습 스킬 재료 기능 스펙 7개
- 사용자가 스킬화 관점 지도에서 "1,2 진행"을 승인했다. 승인 범위는 overview 1절에 기록(learnharness 행 2·3·4·5 + 선행 계약 S2, DeepTutor 행 10 중 상태·게이트·복습 스케줄러). 부속 행은 별도 답이 없어 전부 제외로 기록.
- 서브에이전트 2개가 병렬로 작성(각자 자기 스펙 파일만 씀). learnharness `capabilities/` 5개(question-answer-contract, probe-measurement, plan-tree, teaching-cycle, practice-session) **ready 5**, DeepTutor `capabilities/` 2개(mastery-engine, review-scheduler) **draft 2**. 지도 행 10은 두 스펙으로 분리, 행 6은 S2에 일부 흡수.
- 메인 세션 확인: 7개 스펙의 C-ID 92건이 기준 SHA에 파일·줄 범위로 존재, `depends` 순환 없음(검사 스크립트 한 건은 파일 끝 줄바꿈 없음으로 인한 오탐이라 정상), 공유 필드명 일치. 대표 흐름과 통합 검토 결과를 두 overview 2절에 씀. 코드 실행 없음(DeepTutor 작업자의 원본 모듈 호출 시도는 거부되어 수락 사례는 손 계산).
- 정정: 같은 날 쓴 스킬화 관점 지도의 DeepTutor 7번 행("유형별 간격표를 쓴다")이 틀렸다. 다음 복습 간격은 `안정도 × (−ln 목표 기억률)`이고 표는 첫 간격·옛 상태 채우기·칸 번호에만 쓰인다(`scheduler.py:148-159, 249-250`). overview 7번 행과 이 기록의 앞선 요약(복습 "간격표")을 고쳤다.
- 확인 한계: `probe-measurement` R-10(핸드오프 발화 시점)은 코드 주석 기준 `추론`. DeepTutor `mastery-engine` R-07 미결정(`prerequisite_ids` 강제 코드 미발견). 모든 `[권고]` 규칙은 모델이 따르는지 미확인.

## [2026-10-27] capability | 학습 스킬 재료 스펙: draft→ready 승격과 재구현 검증 (DeepTutor 2, learnharness 5)
- 사용자 요청("draft를 ready로 올리기", "재구현 검증"). DeepTutor는 `prerequisite_ids`가 진행을 막는지 모든 사용처를 열거해 확인했다(막지 않음, 검증·문맥·지도 요약에만 쓰임 → mastery-engine R-21)하고 `register_question` 단일 문항 경로를 읽어 R-22로 썼다. 두 스펙 draft → ready.
- 실행: 원본 순수 모듈 7개를 기준 SHA에서 꺼내 임시 폴더에 복사해 호출했다(`artifacts/DeepTutor/mastery-demos/run_pure.py` 40건, `run_pure2.py` 33건, 허용오차 ±0.001, 모두 통과). `service.py`·SQLite 경로 사례는 실행하지 못했다.
- 재구현 검증(독립 에이전트 4명, 스펙 1부·선행·C-ID만 제공): DeepTutor 2스펙 51테스트 통과, learnharness 질문·프로브·계획·교사 4스펙 83테스트, 연습 36테스트 통과. 결과 문서는 `artifacts/{DeepTutor,learnharness}/reimplementation/**/RESULT.md`.
- 원본과 같은 입력 비교는 DeepTutor 순수 계산만 했다(`diff_test.py`, 8,075사례, 고정 시드, 불일치 0). 비교의 검출력을 확인하려고 재구현 복사본에 변이를 넣었다. 처음 비교는 "같은 세션 창" 변이를 못 잡아 시간 간격 후보를 늘렸다. learnharness는 원본이 TypeScript라 비교하지 않았다.
- 정정: 스펙 수치 `28.475`→`28.4737`, `60.902`→`60.8995`, `7.364`→`7.3633`. 처음 실행 때 허용오차를 0.01로 잡아 오차를 가렸고, 재구현자의 지적으로 ±0.001로 조여 확인했다.
- 스펙 보강(작업자 4명, 원본 코드로 지적 검증 후 반영): 코드와 달라 재구현자 주장을 채택하지 않은 것(`research` 등록 조건부, 서버 정수 검증, 추출 입력 "교사만" 등)과 옳아서 스펙을 고친 것(도구 토글 서술, `conclude` 공개 규칙, 수치, 누락 C-ID)을 두 overview 2절 "재구현 검증 결과"에 적었다. 새 문서-코드 차이는 각 스펙 2.1.
- 확인 한계: `[권고]` 규칙(프롬프트)이 모델에게 실제로 지켜지는지는 미확인. 보강 뒤 규칙으로 재구현을 다시 돌리지 않음. learnharness 시드 섞기의 JS 일치 미확인. pi-ai 스키마 검증 거절 문구는 repo 밖이라 경계로만 기록.
- 상태: ready 7 / draft 0 / 승인 범위 밖 `미작성`. 재구현 검증 완료.

## [2026-10-30] workflow | 주제 폴더 문서화, 점검 스크립트, 목적 기준 지도·권장 범위 승인, handoff 연결
- `OSS_ANALYSIS_WORKFLOW.md` 1장에 `handoff.md`·`<주제>/`·`scripts/check.py` 행과 "주제 폴더" 절을 추가했다. 2장 1·4·6번에 목적 기준 지도 세밀도(20행 점검 신호)와 권장 범위 기본안·부속 기본 제외·권장안 기록을 넣고, 2장 2번·4장 7번·5장·6장 완료 조건에 `scripts/check.py`를 넣었다. 6장에 handoff 갱신 단계를 추가했다.
- `scripts/check.py` 신설(overview sha↔repo-metadata/repos.lock, index 행·SHA, 스펙 status↔지도↔index, 상대 링크). 전체 실행 결과 ERROR 3(`reports/pi`의 삭제된 `wiki/`·gitignore된 `static-analysis/` 링크), NOTE 15(이전 문서의 sha·메타 누락, 지도에 상태 칸이 없는 스펙 3개).
- `AGENTS.md`(주제 폴더·handoff·check 한 줄씩), `SCHEMA.md` index 절(주제 폴더 이름·상태 표기), `README.md`, `templates/overview-template.md` 1절(목적·스펙 범위 권장안), `oss-repo-spec` 스킬 입력·1·2·4·5단계를 맞췄다.

## [2026-10-30] workflow | "기능 지도" 용어를 "feature map"으로 변경
- 사용자 요청: 직역보다 자연스러운 영어 명칭을 쓴다. `AGENTS.md`, `OSS_ANALYSIS_WORKFLOW.md`, `SCHEMA.md`, `README.md`, `templates/*`, `oss-repo-spec` 스킬, `scripts/check.py` 메시지, 주제 폴더 `GUIDE.md` 4개, `handoff.md`의 "기능 지도"·"지도"를 "feature map"으로 바꾸고 조사를 맞췄다.
- 기존 `reports/` 문서와 이 로그의 이전 항목은 그대로 둔다. 워크플로 2장 4번에 "이전 문서의 '기능 지도'와 같다"를 적었다.

## [2026-11-01] ingest | archify 초기 셋팅 (visualization/ 주제 폴더)
- `visualization/` 주제 폴더 신설: `GUIDE.md`, `repos.lock.tsv`, `artifacts/archify/repo-metadata.txt`, 빈 `reports/archify/`. `.gitignore`에 `/visualization/repos/` 추가.
- `https://github.com/tt-a1i/archify`를 `visualization/repos/archify/`에 clone(main, `a406594`, 2026-10-31, clean). 라이선스는 `LICENSE`(Apache-2.0)와 `LICENSE-MIT`를 열어 확인.
- 분석 목적 미정이라 overview·feature map·`index.md` 행은 아직 만들지 않았다.

## [2026-11-01] ingest | archify feature map(호출→전달 흐름)과 질문 3개
- 읽은 것: `archify/SKILL.md` 전체, `bin/archify.mjs`(명령 표·`commandFinalize`·`commandDeliver`·`commandCheck`), `bin/finalize.mjs`(`runFinalize`), `renderers/shared/{cli,utils,validator,repository-evidence,output-path}.mjs`, `render-architecture.mjs` 끝부분, `scripts/check-render-output.mjs` 항목 이름, `schemas/*`, `references/*`, `recipes/scenarios.mjs`. 로컬 설치본과 레포 `archify/`는 `diff -rq` 차이 없음.
- 썼다: `visualization/reports/archify/overview.md`(feature map 12행·공유 계약 3, 권장 범위 행 4~9 승인 전), `questions/q1~q3`, `next.md`, `diagrams/structure.json`, `index.md` 행, `handoff.md` 대기 행.
- 한계: 레포 코드 실행(`finalize`)이 자동 승인에서 거부돼 `structure.json`은 렌더·검증하지 못했다(overview 3절에 표시). 모든 질문 답은 코드 읽기 기준이고 실행 확인은 grep·diff·스키마 파싱뿐이다.

## [2026-11-01] workflow | archify 구조도 렌더와 동작 과정 explainer 추가
- 설치된 archify 스킬로 `finalize`를 실행했다. `diagrams/structure.json` → `structure.html`(4개 게이트 통과), 새 `diagrams/trigger-flow.archify.md` → `trigger-flow.html`(explainer, 7패널, `deliver`·`check` 통과, `browser-check` 미실행). 둘 다 `--repo-root visualization/repos/archify`로 근거 줄을 검증했다.
- `overview.md` 3절의 상태·표, `questions/q1`·`q2` 실행 관련 문장, `next.md`, `handoff.md`를 맞췄다. 시각 검토는 하지 않았다.

## [2026-11-02] capability | archify 기능 스펙 12개(feature map 전체)
- 사용자 요청으로 행 1~12 전체를 스펙으로 썼다(`visualization/reports/archify/capabilities/`): ready 3(artifact-choice, type-routing, input-validation) / draft 9. draft 사유는 선행 `rendering`의 미결정 M-01~M-06(architecture 자동 라우터 개선 스윕, workflow-compiler 제약 풀이, dataflow·lifecycle·erd·class 세부 배치)과 그 하위 의존 스펙, `auxiliary-commands`의 인터페이스 수준 항목, `authoring-contract` R-18이다.
- 설치본 CLI로 deliver·check·browser-check·finalize·validate·compare·migrate·guide를 scratch에서 실행했고 입력·출력은 `visualization/artifacts/archify/spec-demos/`에 있다(레포 clone 코드는 직접 실행하지 않음). viewer는 headless Chrome으로 딥 링크·내보내기를 확인했다.
- 실행으로 q1~q3와 overview를 정정했다: 관계 ID 중복만 `loadDiagram` 소관, `check`는 노드 겹침을 못 봄, 정적/브라우저 글자 하한 계산 차이, `check` 통과해도 `browser-check` 실패 가능, deliver 실패 시 provenance가 `failed`로 바뀜, `browser-check`는 in-process, `meta.views`는 화면에 반영되지 않음, 수리 한도는 코드가 세지 않음. 각 문서 끝 "기능 스펙 작성 후 정정" 절과 overview feature map 칸에 반영했다.
- `diagrams/trigger-flow.archify.md`의 확인 항목을 갱신해 `trigger-flow.html`을 다시 렌더했다(`deliver`·`check` 통과).

## [2026-11-02] capability | archify 스펙 하위 4개 추가, 정합 반영, 작업 중단
- `rendering`의 미결정(M-01~M-05)을 하위 스펙 4개로 풀었다: `rendering-architecture-routing`, `rendering-workflow`, `rendering-other-types`, `rendering-contracts`. 출력 쓰기가 하드링크 백업 방식임, `meta.animation: none` 무효, `--quality` 소비처의 타입별 차이 등을 실행으로 확인해 `rendering`·`delivery`·`viewer`·`verification-gates`를 정정했다.
- 상태: ready 13 / draft 3(`rendering-other-types` 정합 재검증, `authoring-contract` R-18, `auxiliary-commands` 인터페이스 수준 항목). 사용자 요청으로 여기서 중단했고 남은 일과 보정 제안은 `visualization/reports/archify/next.md`에 정리했다.
- 재구현 검증과 통합 검토 중 대표 흐름 작성은 하지 않았다.

## [2026-11-02] update | TradingAgents v0.7.1 갱신·feature map 재작성
- 원격 main을 fetch하고 clean 원본을 `1394a3f`에서 `c4544913a14ed3df5f1ed7b9e8483270ce20682a`(v0.7.1, 2026-10-27)로 detached 고정했다. `trading/repos.lock.tsv`, 메타데이터, 변경 파일 목록을 갱신했다.
- `trading/reports/TradingAgents/overview.md`에 기능 17행·공유 계약 2개, 이전 기준 대비 변경, 코드 근거·미탐색 범위, archify 구조도·해설을 작성했다. 기존 상세 문서는 이전 SHA를 유지하고 최신 입구 링크와 기준 주의문을 붙였다. `next.md`, 루트 `index.md` 갱신. feature map 요청이므로 기능 스펙·승인 대기는 생성하지 않았다.
- 구조도 finalize의 validate·deliver·check·browser-check 통과(육안 검토 없음). 원본은 설치·실행하지 않았다. 문서 검사 결과는 아래에 기록한다.
- 최종 확인: `python3 scripts/check.py TradingAgents` → ERROR 0 / NOTE 0. `ls-remote origin refs/heads/main`이 고정 SHA와 일치하고 원본 작업트리 clean 확인.

## [2026-11-02] capability | TradingAgents 핵심14개·공유계약2개 원본 스펙
- 사용자가 앞서 제안한 메인+서브3개 배분으로 진행 승인했다. 미장 분석도 고려해 원본 동작을 그대로 스펙화하고 국장 변경은 적용 메모 의견으로만 남겼다. SHA `c454491` 고정·원본 설치/실행 없이 코드 직접 열람.
- `trading/reports/TradingAgents/capabilities/`에 ready16개 작성: 메인 공통5개, 데이터2개, AI6개, 메모리3개. `overview.md` 1·2·5·6절의 승인범위/선행/상태/대표 흐름·단위·비용 근사를 정합화했고 `next.md`, 루트 `index.md`를 갱신했다. 부속15~17은 미작성3개로 유지.
- 검토에서 날짜 기준은 호스트 로컬 `date.today()`(정산 시계만 UTC), REVIEW도 기록·정산되나 집계 제외, 정상 보류문은 벤더 폴백하지 않음, Yahoo 직접 호출3경로, 같은 run_id의 설정 미구분 skip 등을 확인·반영했다. 공통5개는 메모리 담당이 원본과 교차검토했다.
- `python3 scripts/check.py TradingAgents` ERROR0 / NOTE0. `trading/artifacts/TradingAgents/spec-audit.json`에 16개 스펙·152개 원본 인용 범위·sources 존재·선행 비순환 검사 결과 기록. 구조도는 기존 자동 검사본 유지. 실제 모델/API·원본 코드 실행·육안 검토 없음. 승인 범위 문서 재현 준비 완료, 외부 연동 구동 확인과 구현은 별도.

## [2026-11-03] workflow | 미커밋 변경 통합 저장
- 사용자 요청으로 기존 절차·템플릿 정리(실행 확인/재구현 검증 절차 및 reimplementation 메타데이터 제거)와 TradingAgents 갱신·스펙·구조도 산출물을 함께 커밋·push한다. 이전 절차 정리는 이번 저장 과정에서 새로 변경한 내용이 아니라 작업 공간에 남아 있던 diff다.
- 변경 대상 레포 10개를 `python3 scripts/check.py`로 검사해 ERROR0 / NOTE8. 전체 검사는 ERROR2 / NOTE19이며 오류는 이번에 변경하지 않은 mitmproxy·pi의 기존 깨진 링크다. `git diff --check` 통과. 원본 클론·추적 제외 파일은 커밋 대상에서 제외한다.
- 신규 파일을 stage한 뒤 발견한 스펙2개의 행끝 공백을 제거했다. 생성 HTML의 기존 공백은 검증 영수증 해시를 보존하기 위해 유지했다. HTML 외 staged diff 공백 검사는 통과했다.

## [2026-11-03] trading/TradingAgents | 재구현 순서 합의
- Claude·Codex 토론(9턴)으로 기능별 재구현 순서·완료 기준·마일스톤을 합의하고 `next.md` 5절에 기록했다. 사용자 결정: 교체 가능한 구조로 미국 주식 먼저, LangGraph 미사용, 구현 위치 `~/Desktop/vps/trading`.
- 옛 보고서 6개(`00-overview.md`~`05`) 삭제는 사용자 의도로 확인했다. `overview.md` 4절의 끊긴 링크를 삭제 안내로 바꿨다.
- 같은 날 구현 레포 `~/Desktop/vps/trading-agents`를 초기화했다(AGENTS.md·README·`docs/progress.md`, 스펙 16개·overview·SEC/FRED API 문서 사본, 원본 LICENSE). 진행 방식 A, 동기·스레드, 별도 레포로 결정. `next.md` 5절 갱신.

## [2026-11-04] ingest | book-to-skill 초기 셋팅
- `repos/book-to-skill` clone(master, `e7bb659`, MIT, clean). `artifacts/book-to-skill/repo-metadata.txt`, `reports/book-to-skill/overview.md`(1절만), `index.md` 행 추가.
- feature map·구조도·범위 승인은 하지 않았다. 목적 미정.

## [2026-11-04] ingest | book-to-skill feature map·구조도
- 읽은 것: `utils.py`(`main`, `extract_single_file`, 구조 감지), `parsers/pdf.py`, `pdf_inspector_integration.py`, `sanitize.py`, `config.py`, `dependencies.py`(일부), `SKILL.md` 주요 단계, `docs/architecture.md`. 실행은 하지 않았다(권한 거부).
- `reports/book-to-skill/overview.md` 1~3절(feature map 15행·공유 계약 3), `diagrams/structure.{json,html}`(archify 자동 검사 통과), `next.md`. 목적을 "PDF 전처리 + AI 빠른 설명"으로 기록. 스펙 범위 승인은 받지 않음(feature map만 요청).

## [2026-11-04] capability | book-to-skill 기능 스펙 8개 (모두 ready)
- 범위 승인(권장안 + 8·9 병합으로 feature map 12행): 행 1~5, 8, 9와 공유 계약 S1. 메인 세션이 S1(`extract-artifacts`)을 쓰고, 서브에이전트 4개가 병렬로 입력·추출, 정리·정화, 구조 감지, 생성 준비·스킬 작성을 썼다. 코드는 실행하지 않았다(정적 읽기).
- 통합 검토: C-ID 188개가 파일 길이 안에 있음, depends 순환 없음, `chapter_ranges`·`pages`·`pdf_inspector` 정의를 스펙 사이에서 맞춤(S1에 EPUB `pages`, `sources[].pdf_inspector`, 작업 디렉터리 점검 실패의 트레이스백을 추가). overview 정정: 북마크 채택 조건, 줄 범위 계산 위치, 스캔본 차단 조건, 정화 거부 조건, 소수 표기 표시를 행 6으로 이동.
- 남은 미확인: Step 10 삭제와 `output_text` 경로의 의도, `chapter_ranges` 줄 번호 기준, Mode 3 소유 행 없음. `check.py book-to-skill` ERROR 0.

## [2026-11-04] move | gpt-researcher를 research/ 주제 폴더로 이동
- `reports/gpt-researcher` → `research/reports/gpt-researcher`, `artifacts/gpt-researcher` → `research/artifacts/gpt-researcher`(`git mv`). `research/GUIDE.md`·`repos.lock.tsv`를 만들고 `.gitignore`에 `/research/repos/`를 추가, `index.md` 행을 `gpt-researcher (research/)`로 바꿨다. 이전 log 항목의 옛 경로는 기록이라 그대로 둔다.
- reports 안 상대 링크(`../../../artifacts/...`)와 데모의 `repos/` 상대 경로는 한 단계 깊어진 구조에서도 그대로 맞는다. 데모의 `C:\Users\SSAFY\...` 절대 경로 6곳은 이동 전부터 이 머신에서 안 맞던 값이라 손대지 않았다. `repos/gpt-researcher` clone은 이 머신에 없다. `check.py gpt-researcher` ERROR 0.

## [2026-11-04] ingest | hyperresearch를 research/에 추가 (초기 셋팅만)
- `research/repos/hyperresearch`를 `--depth 50`으로 clone(SHA `aece65f`, main, 2026-10-28, 작업트리 clean). `research/artifacts/hyperresearch/repo-metadata.txt`, `research/repos.lock.tsv` 행, `research/GUIDE.md` 분석 대상 표를 갱신했다. 라이선스 MIT(LICENSE·pyproject.toml). feature map·overview는 아직 없고, 분석 범위는 사용자 지시 대기라 `index.md` 행도 overview를 쓸 때 추가한다.

## [2026-11-04] ingest | hyperresearch feature map과 구조도 (범위 승인 대기)
- `oss-repo-spec`으로 새 레포 분석 시작(`research/`, feature map까지만). README 전문, `pyproject.toml`, 진입 스킬 `skills/hyperresearch.md` 전문, 단계 스킬 18개의 설명·절 제목, `cli/__init__.py`, `core/runs.py`·`codex.py`·`hooks.py`·`fetcher.py`, `cli/fetch.py`, `web/base.py`, 학술·OA·검증 모듈의 진입 함수를 읽었다. 단계 스킬·서브에이전트 프롬프트 본문은 읽지 않았다. 코드는 실행하지 않았다.
- 확인한 구조: Python 패키지는 LLM SDK를 import하지 않는다(grep 0건). 순서·판단은 설치되는 스킬·에이전트 프롬프트에 있고, 호스트 에이전트가 CLI를 Bash로 부른다. 문서와 구현 차이 3건(Python 3.14 경고, dissertation 설정 미연결 표기 vs 로드맵 완료 표기, `hooks.py:3667` "as of v7")은 overview 2절에 기록.
- 쓴 것: `research/reports/hyperresearch/overview.md`(feature map 20행·공유 계약 3개·그림 해설), `diagrams/structure.json`·`.html`(archify finalize 4게이트 통과, 1차 교차 권고에 노드 위치만 바꿔 재실행, 시각 검토 미실시), `next.md`. `index.md` 행, `handoff.md` 대기 행, `research/GUIDE.md` 추가. 스펙 범위는 사용자 승인 전이라 기능 스펙은 쓰지 않음.

## [2026-11-05] update | hyperresearch 분석 목적 확인과 권장 범위 수정
- 사용자 답: gpt-researcher와 비교하지 않고 독립 분석하며, 알고 싶은 것은 "어떤 식으로 조사하는가"와 "결과를 어떻게 전처리해 결과물을 만드는가". overview 1절 목적과 권장 범위, `handoff.md` 행, `research/GUIDE.md`, `next.md` 질문을 이에 맞췄다.
- 권장 범위 변경: 볼트 저장(15)·소스 품질(16)을 새로 넣고 검증 배터리(10)를 뺐다. 행 3~9, 11~17. 범위 승인은 아직 받지 않아 기능 스펙은 쓰지 않았다.

## [2026-11-05] explainer | book-to-skill 기능 스펙 8개 읽기 가이드
- 쓴 것: `reports/book-to-skill/explainer/specs-guide.html`(archify explainer, 한국어. 다이어그램 4개: 전체 흐름·엔진 선택·구조 감지·스킬 폴더). 스펙 8개의 규칙을 사람이 읽기 쉽게 다시 정리한 것이고 새 사실은 더하지 않았다. 원고는 `reports/book-to-skill/explainer/specs-guide.archify.md`.
- 검증: finalize 자동 게이트(validate·deliver·check) 통과, 브라우저 검사·시각 검토 미실시.

## [2026-11-05] spec | hyperresearch 기능 스펙 15개 (행 3~17, ready 12 / draft 3)
- 사용자가 행 3~17 승인(권장안에 검증 배터리 10을 더함). 스펙 파일은 `research/reports/hyperresearch/capabilities/`. 서브에이전트(sonnet, effort high/medium) 8명이 2웨이브로 썼다: 웨이브 1은 9·4 / 12·14·11 / 13 / 15·17·16, 웨이브 2는 3 / 5·6 / 7·8 / 10. 작업자는 자기 스펙 파일만 썼고 feature map·index·log·next는 메인 세션이 고쳤다.
- ready: run-manifest-gate(S1), vault-store(S2), web-providers(S3), scholar-search, oa-recovery, fetch-engine, source-quality, claims-store, subagent-roster, verification-battery, draft-synthesis, critique-patch-polish. draft: entry-decompose(미결정 2), width-sweep(8), depth-analysis(8). draft 사유는 원본이 정하지 않은 형식과 4행 → 5행 → 6행 선행 사슬이다.
- 통합 검토: `depends`에 순환 없음(ready 스펙은 ready 스펙에만 의존하도록 맞췄다). C-ID 등 코드 참조 151건의 파일·줄 범위를 확인해 1건(`citecheck.py` 끝 범위)을 고쳤다. S1 JSON 파일 이름은 스펙끼리 일치한다.
- feature map 정정: 10행(필수 제목·길이·인용 밀도·스캐폴드 누출은 lint가 아니라 `verify_run`, 실질 lint 규칙 24개), 11행(정크 판정·에스컬레이션은 `fetch`와 MCP에만), 12행(SSRF 관문은 builtin 경로에만), 13행(검색 가능 소스 7개), 선행 관계 다수. 구조도 라벨 두 곳을 고쳐 finalize 재실행(4게이트 통과). 이전 overview의 "모든 외부 요청이 SSRF 관문을 지남"은 틀린 서술이었다.
- 새 기능 후보 `research/wrapper_contract.json`은 사용자 결정 대기(overview 4절). 재구현 검증은 하지 않았다.

## [2026-11-05] update | research 내부 로직 비교

gpt-researcher·hyperresearch 기존 스펙을 비교해 각 questions/q1-internal-logic-comparison.md와 overview 4절에 연결했다. 원본 clone 부재로 이번 세션 원본 재검증은 미확인으로 표시했다.

## [2026-11-10] ingest | stack-diagram (visualization/) feature map
- `visualization/repos/stack-diagram`에 clone(SHA `5af3b09`, MIT, clean). 스킬 `skills/stack-diagram/` 전체(SKILL.md, scripts 4개, references 2개, template)와 갤러리 `site/`의 제출 경로(intake·submit·moderation·files)를 읽었다. 스크립트·네트워크·Playwright는 실행하지 않았다.
- `visualization/reports/stack-diagram/overview.md`에 feature map 14행(핵심 7/부속 7)과 공유 계약 4개, archify 구조도(`diagrams/structure.*`, finalize 4 gate 통과, 시각 검토 미실시)를 썼다. 범위 승인 대기라 `handoff.md`에 행을 추가했다.

## [2026-11-10] explainer | stack-diagram 워크플로 설명 페이지
- 사용자 요청: 비교보다 "하나의 architecture 그림이 어떤 순서로 만들어지는지" 설명. archify `explainer` 타입으로 `visualization/reports/stack-diagram/explainer/workflow.archify.md`를 쓰고 `finalize explainer`로 `workflow.html`을 만들었다(validate·deliver·check 통과, writing 경고 없음, 브라우저 gate는 explainer에서 실행하지 않음).
- 근거는 `SKILL.md`, `fetch_icons.py`, `build.py`, `render_png.py`, `geometry.md`(SHA `5af3b09`)를 읽은 것이고 스크립트는 실행하지 않았다. overview 5절에 링크를 추가했다.

## [2026-11-06] update | DeepTutor 기준을 v1.6.15(`a31d826`)에서 v1.7.2(`60fb3bd`)로 갱신
- `ai-learning/repos/DeepTutor`를 `git pull --ff-only`(871커밋, 1,825파일)로 올리고 `git diff --name-status`와 지도가 인용한 파일 286개의 존재(9개 사라짐: 코스 6·플러그인 RFC·예제·`tools-surface.md`), 모듈 매니페스트 25개 집계(도구 103·턴 캡빌리티 11·루프 15), 어댑터 디렉터리 증감, 새 후보 7개의 진입점 독스트링을 확인했다. 새 SHA에서 스크립트·원본 테스트는 실행하지 않았다(순수 모듈 복사 실행은 자동 모드 분류기에 거부됨, 우회하지 않음).
- `overview.md`: frontmatter·1절 기준 SHA와 "이전 기준 대비 달라진 점" 표 추가, 지도 행 3·10·11·13(삭제)·16·38·41~45·47·49 갱신, I 그룹에 54~60행(모듈식 설치·영상 수업·캘린더·만들기·핸드오프·TS 채팅 엔진·데스크톱 앱, 전부 `미작성`) 추가, 집계 59행(핵심 35·부속 24), 스킬화 지도 6·7행·대표 흐름·재구현 검증 절에 새 SHA 주의 표시. 구조도는 이전 SHA 기준 그대로(미갱신 표시).
- `capabilities/mastery-engine.md`·`review-scheduler.md`: C-ID 56건을 `git diff` hunk 오프셋으로 새 줄 번호로 옮기고 파일·범위 존재를 확인, `learning/` 변경 20파일을 diff로 읽어 규칙을 추가·수정(복습 전략 R-19~R-21, 숙달 필터 R-15·R-07, 보충 설명 R-25, T-14·T-09 수정, T-27~T-31·T-47·T-48 손 계산 추가). `status: ready` 유지. 새 SHA 실행 확인·재구현 검증은 남음(`next.md`).
- `artifacts/DeepTutor/repo-metadata.txt`, `repos.lock.tsv`, `index.md`, `next.md`, `handoff.md`, `GUIDE.md`를 새 SHA에 맞췄다.

## [2026-11-06] ingest | herdr-plugin에 herdr-dagr, herdr-board overview 추가 (지도만)
- `herdr-plugin/`에 herdr-dagr(`52991f9`, MIT OR Apache-2.0, `LICENSE-MIT`·`LICENSE-APACHE`)와 herdr-board(`7a215a1`)를 `--depth 50`으로 clone. 둘 다 main, clean. herdr-board는 LICENSE 파일이 추적되지 않고 `Cargo.toml:14`에 `license = "MIT"` 선언만 있다(overview 1절에 그대로 기록). `repos.lock.tsv`, `artifacts/<repo>/repo-metadata.txt`, `GUIDE.md` 분석 대상 표, `index.md` 행을 갱신.
- GUIDE 규칙대로 기능 스펙·archify 구조도는 만들지 않고, 레포마다 `reports/<repo>/overview.md`(feature map, 공유 계약, 글로 쓴 구조 해설)만 서브에이전트(sonnet) 2개로 병렬 작성. feature map 행: herdr-dagr 10(핵심 9/부속 1), herdr-board 18(핵심 13/부속 5). 읽기만 했고 빌드·실행 없음, herdr 서버 쪽 동작은 미확인.
- 메인 세션 점검: 두 레포의 `herdr-plugin.toml` 항목(둘 다 `[[events]]`·`[[startup]]` 없음, 소켓 직접 구독)과 라이선스 파일을 직접 확인해 보고와 일치함을 봤다. 줄 번호는 서브에이전트 자체 점검이고 메인 세션은 전수 재검증하지 않았다. `python3 scripts/check.py herdr-dagr herdr-board` ERROR 0.

## [2026-11-06] ingest | ai-pentest/ 주제 폴더 신설, shannon·artex-global·strix 초기 수집
- 사용자 요청: shannon(`8c75a9b`, AGPL-3.0), artex-global(`fdfb7a1`, AGPL-3.0, `web/LICENSE`는 MIT, 상류 Autumn-27/ARTEX 포크), strix(`0601550`, Apache-2.0)를 한 디렉터리에 두고 초기 작업. 모두 `--depth 50` clone, main, clean.
- 만든 것: `ai-pentest/GUIDE.md`(잠정 목적·비교 축·분석 대상), `repos.lock.tsv`, 레포별 `artifacts/<repo>/repo-metadata.txt`, 빈 `reports/<repo>/`, `.gitignore`의 `/ai-pentest/repos/`, `index.md` 행 3개.
- 하지 않은 것: README·코드 읽기, overview·feature map, 실행. 목적이 사용자 확인 전이다. 라이선스는 LICENSE 파일 첫머리만 읽어 적었다.

## [2026-11-06] analysis | ai-pentest 세 레포 feature map
- 서브 에이전트 세 명이 기준 SHA의 원본을 읽고 shannon 16행, artex-global 15행, strix 17행의 feature map과 레포별 next·구조도를 작성했다. 기능 스펙은 요청 범위 밖으로 미작성이다.
- 구조도 자동 검증과 브라우저 점검을 수행했고 시각 검토는 하지 않았다. 각 도구 실행·대상 접속은 하지 않았다. 메인 세션은 에이전트의 코드 근거를 전수 재검증하지 않았다.

## [2026-11-07] question | shannon feature map 설명
- q1-feature-map에 읽는 순서와 분석 → 결과 조정 → 조건부 시도 흐름을 기록하고 overview 4절에 연결했다. workflows.ts의 해당 경로를 다시 확인했다.

## [2026-11-07] question | shannon source 접근 방식
- q1-feature-map에 source 입력과 worker 전달 경로를 추가했다.

## [2026-11-07] question | shannon 코드 규모
- q1-feature-map에 추적 소스 파일 물리적 줄 수(218파일·53,059줄)와 프롬프트(80파일·6,209줄), 집계 기준을 기록했다.

## [2026-11-07] capability | shannon 핵심 기능 14개 스펙
- 사용자 승인: 핵심 행 1~14, 부속 15·16 제외. GPT-6.1-terra 서브 에이전트 6개에 분담: 사용자 입구 medium, 나머지 5개 작업 high. 최대 3개 병렬 실행. 기준 SHA `8c75a9b` 유지, 원본 실행·빌드·대상 접속 없음.
- `ai-pentest/reports/shannon/capabilities/`에 14개 스펙을 작성했다(모두 ready, 미결정 없음). 상태·실패·취소·재개·collector·queue·SARIF·report manifest의 원본 코드와 helper를 추적했다.
- 메인 및 담당자의 통합 검토로 staging/commit 범위, session/resume identity 차이, misc admission과 producer/consumer ID를 교정했다. overview 1~2절·공유 계약, next 1~4절, GUIDE 승인 범위와 index를 갱신했다. 기존 분석 문서와 원본 도구·의존성의 실제 동작은 실행 검증하지 않았다.
- 최종 검사: `python3 scripts/check.py shannon` ERROR 0 / NOTE 0. 코드 참조 374개 범위·필수 절·SHA·source·선행 DAG·원본 clean 검사 오류 0. `ai-pentest/artifacts/shannon/spec-validation.txt`에 기록했다.

## [2026-11-10] ingest | auto-ontology
- `https://github.com/NVIDIA/auto-ontology`를 `repos/auto-ontology/`에 shallow clone(SHA `c447003`, Apache-2.0). 목적 미지정이라 기본 목적(기능 스펙화)으로 feature map까지만 진행했고 범위 승인은 받지 않았다. 실행·빌드·외부 호출 없음.
- README 전문, `AGENTS.md`, 서버·수집 서비스·질의 그래프·MCP·게이트웨이 진입점과 모듈 docstring을 읽어 `reports/auto-ontology/overview.md`에 feature map 22행(핵심 17/부속 5)·공유 계약 5·README와 코드의 차이(모델 기본값 폴백, 서비스 표)를 썼다. 구조도는 archify 자동 검사 통과(시각 검토 없음).
- `next.md`, `artifacts/auto-ontology/repo-metadata.txt`, `index.md` 행, `handoff.md` 대기 행(목적 확인·범위 승인)을 추가했다.

## [2026-11-10] question | auto-ontology 온톨로지 구현
- 사용자 목적 확인("온톨로지를 어떻게 구현하는지"). `dal/schema.py`(term·column_attribute·column__semantic_fk·sql_attribute·join_path_edge), `semantic/`(compile·pipeline·visit_enter·term_extractor·deterministic·semantic_fk·sql_attribute_suggester·bridge_tables·embed), `dal/attributes.py` 조인 경로 BFS, 질의 쪽 candidates_retrieval·candidates_preparation·sql_from_semantic을 읽었다. 실행 없음.
- `reports/auto-ontology/questions/q1-ontology-implementation.md` 작성, overview 1절 목적·스펙 범위 권장안·4절 링크, next.md, handoff.md 갱신. 확인한 결과: 테이블당 Term 1개의 평평한 시맨틱 레이어(관계형 저장), `_usage_score`가 항상 0.0, certify 플래그는 검색·SQL 생성 경로에서 읽히지 않음.

## [2026-11-10] ingest | K-Humanizer
- `https://github.com/evergreentree97/K-Humanizer`를 `repos/K-Humanizer/`에 clone(SHA `916a0e1`, MIT, v0.5.0). 목적 미지정이라 기본 목적(기능 스펙화)으로 feature map까지만 진행했고 범위 승인은 받지 않았다. 지침 문서가 본체인 레포라 스펙은 "에이전트가 따르는 판단 규칙" 단위가 된다.
- 두 `SKILL.md` 전문과 references 9개 전문, 매니페스트 4개, 검증 스크립트 4개, CI, `docs/validation-plan.md`를 읽어 `reports/K-Humanizer/overview.md`에 feature map 16행(핵심 13/부속 3)·공유 계약 4를 썼다. 문서와 구현의 차이 4건을 적었다(`evaluation.md`의 fixture 30건 표기가 실제 32건, `CHANGELOG`의 옛 파일명 `use-cases.md`, 영어 요청에 영어 노트가 안 나오는 기지의 한계, 플러그인의 스킬 자동 탐색은 추론). 구조도는 archify `finalize` 통과(교차 권고 1회 반영, 시각 검토 없음).
- 검증 스크립트·unittest 실행은 권한 설정으로 거부돼 우회하지 않았고(정적 읽기만), LLM 호출도 없다. `next.md`, `artifacts/K-Humanizer/repo-metadata.txt`, `index.md` 행, `handoff.md` 대기 행(목적 확인·범위 승인)을 추가했다.

## [2026-11-10] update | auto-ontology feature map 재분할
- 사용자 요청("feature map 작성", `/oss-repo-spec`)에 따라 기존 22행 초안을 목적(온톨로지 구현 이해)에 맞춰 20행으로 다시 잘랐다. 구 4행(term 컴파일)을 프로파일링·FK 탐지 / Term 생성 / 오케스트레이션으로, 구 5행을 FK 해석 / SQL attribute 제안 / bridge table로 나누고 벡터 저장을 공유 계약에서 행 8로 올렸다. 목적 밖 영역(소스·수집·PII, 거버넌스, 서빙, 인터페이스)은 패밀리 행으로 묶었다. 공유 계약은 5개에서 4개(S1~S4).
- 추가 확인: hub-sibling 확장은 환경변수 기본값이 `false`(`candidates_preparation.py:117`). Q1에 반영. overview 1절 스펙 범위 권장안(행 1~10, S1 별도 스펙), 2절 권장 범위 표, 3절 행 번호 참조, next.md, handoff.md 갱신. 구조도는 그대로(재분할은 표만 바꿈).

## [2026-11-10] capability | K-Humanizer 스펙 8개 (행 1~7, 9)
- 사용자 승인("진행", 권장 범위): 행 1~7, 9. 제외: 8·10~13(사용자 제외), 14~16(부속). 서브에이전트 없이 메인 세션이 직접 썼다(레포가 작고 이미 전문을 읽은 뒤라 위임 비용이 더 컸다). 원본 실행 없음.
- `reports/K-Humanizer/capabilities/`에 8개 스펙을 썼다(모두 ready): input-mode-and-authority(S1), fact-protection(S2), pattern-diagnosis, situation-defaults-and-questions, edit-and-stop-rule, response-format(S4), business-channel-rules, evaluation-rubric(S3). 이 레포의 "코드"는 지침 문장이라 C-ID는 줄 범위이고 R-ID는 에이전트가 해야 할 행동이다. 모든 검증 수준은 "지침 문장을 읽음"이며 LLM 실제 출력은 확인하지 못했다.
- feature map 보정: 행 9에서 이력서 확장 루브릭을 행 10으로 옮기고 선행을 `1, 5`로, 행 3 선행을 `1, 4, 5`로, 행 6 선행을 `1, 5`로 고쳤다. 발견한 문서 차이: `SKILL.md`는 충돌 시 질문 또는 미해결 표시라고만 쓰지만 `docs/validation-plan.md`·fixture는 "영어가 기본 원문, 질문 하나 + 두 값 병기"를 기대한다(입력 모드 스펙 R-10, 2.1).
- 통합 검토 4항목을 overview 2절에 적었다. `python3 scripts/check.py K-Humanizer` ERROR 0 / NOTE 0, 줄 범위 C-ID는 파일 길이 안에 있음을 스크립트로 확인했다. `handoff.md`의 K-Humanizer 대기 행은 삭제했고(범위 승인 완료) 분석 목적 확인은 `next.md` 2절에 남겼다.

## [2026-11-10] capability | K-Humanizer 스펙 7개 추가 (행 8, 10~13, 15, 16)
- 사용자가 다음 작업으로 "이력서 스킬 10~13, 일반 글쓰기 8, 평가 도구 15·16"을 선택해 범위를 확장했다(행 14는 부속이라 제외 유지). 서브에이전트 없이 메인 세션이 썼다. 원본 실행·빌드 없음, 검증 스크립트와 unittest도 실행하지 않았다(권한 거부 유지).
- 추가로 읽은 것: `scripts/test_validate_golden_set.py`·`test_validate_model_baseline.py` 전문, `test_validate_business_set.py` 1-60·137-210줄, `docs/validation-plan.md` 전체, `business-review.md`·`model-baseline.md` 전문, 이력서 references 전문.
- `reports/K-Humanizer/capabilities/`에 7개 스펙을 썼다(모두 ready): native-writing-genres, resume-evidence-rewrite, resume-workflow, resume-role-context, application-motivation, eval-fixtures-and-validators, eval-procedure-and-records. 행 10에 이력서 확장 루브릭(하드 페일·전용 채점)을 넣고 행 12에 직무별 채점 점검을 넣었다. 1차 스펙의 "business-review.md 일부만 읽음" 문구 3곳을 전문 확인 후 고쳤다.
- overview의 feature map 상태·링크, 스펙 범위, 2차 통합 검토(경계, 문서 차이, 선행, 이력서 대표 흐름), `next.md`, `index.md`를 갱신했다. 수치(점수·충족 건수)는 보고서 값을 옮긴 것이며 원자료로 재계산하지 않았다.

## [2026-11-10] capability | K-Humanizer 스펙 1개 추가 (행 14)
- 사용자 "14만 진행"으로 행 14(스킬 메타데이터·플러그인 배포, 부속)를 승인받아 `reports/K-Humanizer/capabilities/plugin-packaging.md`를 썼다(ready). 매니페스트 4개, `openai.yaml` 2개, `SKILL.md` frontmatter, README 설치 절, CI의 YAML 검사 범위를 근거로 했다. 설치 동작은 외부 시스템이라 확인하지 못했고(스킬 자동 탐색은 추론) 실행도 없다.
- 발견한 차이 3건을 2.1에 적었다: 매니페스트마다 `description`이 다르다, 버전은 루트 `plugin.json`(`0.5.0`)에만 있고 패키징은 `CHANGELOG`의 Unreleased인데 버전이 마지막 릴리스 태그와 같다, CI가 JSON 매니페스트를 검사하지 않는다.
- feature map 16행이 모두 ready가 됐고 overview·next·index를 갱신했다.

## [2026-11-11] update | daily_stock_analysis 초기 feature map 보완
기존 trading 분석과 clean checkout ce364e4를 유지했다. pipeline 호출부·LICENSE·앱 manifest를 확인하고 overview(feature map·공유 계약·구조도 해설), next, metadata, index, handoff를 갱신했다. 기능 스펙은 행 1~7 승인 대기이며 원본 설치·실행은 하지 않았다.

## [2026-11-11] update | daily_stock_analysis 기능 용어·규모 Q1
시장 복기·스크리닝·백테스트·포트폴리오 위험 구현을 확인하고 Q1 문서, overview, next를 갱신했다. 런타임 소스 537파일 241,169물리 줄 집계 원자료를 artifacts에 저장했다. screening 하위 Apache-2.0 라이선스를 추가 확인했다.

## [2026-11-11] capability | daily_stock_analysis 핵심 1~7 스펙
- 사용자 승인 범위 행1~7, 부속8~11 제외. subagent3개 모두 `gpt-6.1-terra` / effort `medium`으로 작성했고 메인이 수집·공통 후처리·통합을 담당했다. 스케줄 담당은 후속으로 수집 provider 패밀리를 보강했다. 기준 SHA ce364e4 유지, 원본 설치·빌드·실행 및 외부 API 호출 없음.
- `trading/reports/daily_stock_analysis/capabilities/`에 spec7개(모두 ready)를 작성했다. 수집·컨텍스트·뉴스·기본 LLM·Agent·결과 보정/저장/신호·스케줄 계약과 R-ID/C-ID·수락 사례를 원본 코드로 대조했다. 검토 중 수급 부재 강등, report score와 calibration score 우선순위, confidence 한국어 추출 누락, Agent 검색/사후 검색 구분을 반영했다.
- overview1~2·5절의 승인·상태·공유 계약·선행·종단 흐름, next 전절, index와 handoff 대기 행을 갱신했다. 행3/7의 수집 선행 제거와 행4 생성/행6 후처리 소유 분리로 순환을 피했다. 기존 사용자 변경은 보존했다.
- `python3 scripts/check.py daily_stock_analysis` ERROR0/NOTE0, 추가 감사에서 spec7개·코드범위462개·sources·필수절·선행DAG·동일SHA·원본clean ERROR0. 결과와 감사 스크립트는 `trading/artifacts/daily_stock_analysis/`에 저장. 수락 사례는 실행하지 않은 구현 도출 사례다.

## [2026-11-13] update | strix 기능 스펙 범위 제안

- 기존 overview·next·구조도 산출물과 GUIDE를 확인하고, 고정 SHA `0601550` 및 clean 작업트리를 확인했다. upstream 갱신과 도구 실행은 하지 않았다.
- runner·factory의 연결과 등록 import를 재확인하고 overview 1·2절에 핵심 1~13 권장, 핵심 14·부속 15~17 기본 제외 제안을 기록했다. 상세 규칙은 미검증이며 공유 계약 소유자는 스펙 단계에서 확정한다.
- next·handoff·index에 승인 대기를 반영했다. `python` 실행 파일이 없어 같은 검사 스크립트를 `python3 scripts/check.py strix`로 실행한다.

## [2026-11-13] update | strix 실행 흐름 질문

- CLI·runner·execution·factory·finish 도구의 호출 흐름을 코드로 확인하고 questions/q1-runtime-flow.md에 기록했다. 실제 스캔은 실행하지 않았다.
- overview 4절과 next 확인 범위에 연결했다. 기존 스펙 범위 승인 대기를 유지한다.

## [2026-11-13] update | strix 조사 목적 구체화

- 사용자 관심을 취약점 발견 방법·실제 도구·스킬로 기록하고 기존 1~13 일괄 권장안을 대체했다. 구체적인 스펙 분할은 미승인이다.
- MCP loader·연결 계약, 이미지 설치 구성, 스킬 로딩과 대표 스킬을 확인했다. Q2·overview·next·handoff·index에 반영했다. 도구·대상은 실행하지 않았다.

## [2026-11-13] update | strix 도구·스킬 기반 발견 과정

- 설치 구성·도구별 playbook·root/standard/counterevidence/SAST/의존성 CVE 지침·스킬 로더·프록시와 보고 등록 경로를 조사했다.
- Q3에 도구 대응표, 자동/동적 스킬 로딩, IDOR 설명용 흐름, 지침 간 PoC 요구 차이와 보고 필드 검사의 한계를 기록하고 overview 4절·next에 연결했다. 실제 스캔은 실행하지 않았다.

## [2026-11-13] update | strix 최종 조사 feature map 재선정

- 사용자 요청에 따라 기존 제품 전체 17행을 목적 중심 15행으로 재구성했다. 새 1~12행은 도구·스킬·후보 탐지·검증·역할 인계·MCP 보충·기록·보고이며 13~15는 기본 제외 제안이다.
- overview 1·2절에 진입점·선행·상태·검증 수준·기존 행 대응·공유 계약 소유·패밀리 경계를 기록했다. source-aware discovery 본문과 각 도구 진입점도 확인했다.
- next의 낡은 권장안을 교체하고 handoff·index를 동기화했다. 기능 스펙 승인 전이며 도구·대상은 실행하지 않았다.

## [2026-11-13] capability | strix 1차 기능 스펙 1~4

- 사용자 진행 요청을 새 행 1~12 승인으로 기록하고 범위 대기 행을 handoff에서 제거했다. GUIDE의 승인 현황도 갱신했다. 이번 차수는 1~4이며 5~12는 후속 작업이다.
- 메인이 skill-selection을 작성하고 gpt-6.1-terra/high subagent 3개가 surface-discovery·browser-http-investigation·scanner-triage를 작성했다. 메인은 파일을 읽고 원본 주요 경로와 코드 참조를 재검토해 4개 ready로 통합했다.
- overview 2절에 경계·선행·대표 흐름과 PoC/증거 검증 한계를 기록하고 index·next를 동기화했다. 실제 도구·대상·컨테이너는 실행하지 않았다. 문서 검사와 C-ID 파일/줄 범위 점검을 수행했다.

## [2026-11-13] capability | strix 승인 범위 1~12 최종 완료

- 사용자 요청에 따라 남은 5~12를 순차 작성하고 메인이 12개 전체를 검토·통합했다. subagent 3개를 재사용했으며 모두 gpt-6.1-terra/high였다. 전문 스킬 50개 본문과 코드/지침을 대조했다.
- 신규 스펙 8개는 소스 탐지·dependency CVE·전문 playbook·검증/반증·역할 인계·MCP·coverage·최종 보고다. 모두 ready, 미결정 없음. 12행 선행에 HTTP ID 계약인 3행을 추가하고 S1/S2 소유자를 확정했다.
- overview 2절의 대조 범위·최종 통합 검토·IDOR 전체 흐름·지침/코드 차이와 next·index·GUIDE를 최종 상태로 갱신했다. 코드 참조 sources 누락과 표의 shell OR 표기를 보정했다. handoff에 Strix 결정 대기는 없다.
- python3 scripts/check.py strix와 source/C-ID 줄 범위·표·선행 정적 검사를 수행하고 artifacts/strix/spec-validation.json에 남겼다. 원본·스캔·CLI·MCP·대상·컨테이너·SDK는 실행하지 않았다. 승인 범위 ready 12 / draft 0 / 미작성 0, 제외 행 13~15는 미작성이다.

## [2026-11-13] update | artex-global 조사 내용 설명

기존 overview·next·metadata를 읽고 questions/q1-investigation-summary.md에 구조, 조사 범위, 미확인을 정리했다. 원본 clone 부재로 이번 코드 재검증은 하지 않았다.
overview 4절과 next 6절에 연결했다. 기능 스펙은 시작하지 않았다.

## [2026-11-13] update | artex-global 고정 SHA clone·feature map 재검증

전체 이력 clone 후 fdfb7a17b7da5e2de716c0e98475ec77a41c64c6에 detached HEAD로 고정했다. 파일 791개·중첩 매니페스트·등록부와 주요 호출을 읽고 feature map을 20행(핵심 18/부속 2), 공유 계약 4개로 갱신했다.
Q2에 Strix 기존 스펙과의 비교 및 지침/코드 강제 경계를 기록하고 Q1의 시점 한계를 명시했다. overview·next·index·metadata와 source-inventory를 갱신했다. 기능 스펙은 사용자 요청 범위 밖이라 시작하지 않았다.
기존 구조도를 --repo-root로 다시 archify finalize하여 validate/deliver/check/browser-check pass. 시각 검토·도구/대상 실행은 하지 않았다.

## [2026-11-13] update | artex-global 취약점 탐색 중심 feature map 재구성

사용자 목적을 도구·skill/지침·판별·증거·보고/출력으로 정정했다. 고정 SHA에서 Dockerfile, API 정적/런타임 skill/script 입출력, worker/solo pentest/reporter 지침, 관찰/발견/증거/출력 경계를 다시 읽었다.
overview 2절을 16행(조사 중심 1~13, 실행 기반 14, UI 15, 부속 16)·공유 계약 4개로 재구성하고 도구 목록·기존 행 대응·대표 흐름을 적었다. Q3·next·GUIDE·index를 갱신했다. 기능 스펙·실제 도구 실행은 하지 않았다.

## [2026-11-13] capability | artex-global 조사 중심 스펙 13개 완료

사용자 진행 요청에 따라 feature map 1~13행을 승인 범위로 확정했다. gpt-6.1-terra / high subagent 3개를 재사용해 도구·정적/런타임 탐색·외부연결·판별·관찰·coverage·traffic·발견/증거·재검증·보고/출력 스펙 13개를 작성하고 모두 ready로 확정했다. 실제 도구·DB·모델·대상은 실행하지 않았다.
메인은 전체 spec과 주요 원본 경계를 읽고 선행·ID/status·증거 version·대표 흐름을 통합 검토했다. 내부 helper 참조 누락·줄 범위 초과, export staging 오류 status/검사 순서, Markdown TrimSpace와 JSON 보존 차이를 보완했다.
overview·next·GUIDE·index·Q3와 artifacts/spec-agents.json·spec-validation.json을 갱신했다. 정적 검사 13개·193 source 범위 그룹 오류 0, python scripts/check.py artex-global ERROR 0 / NOTE 0. 승인 밖 14~16행은 미작성이다.

## [2026-11-14] ingest | craft-anything 초기 분석 (feature map까지)

`https://github.com/storytold/craft-anything.git`을 `repos/craft-anything`에 clone하고 `8374ad71544f2cc44698ea74ef990aa31600bac6`로 기준을 고정했다. 라이선스는 MIT OR Apache-2.0(LICENSE-MIT, LICENSE-APACHE), 로고는 별도 상표.
README, AGENTS.md, 워크스페이스 Cargo.toml, docs/tools.md 툴셋 제목, crate별 파일 목록과 머리 주석, CLI Command를 읽고 feature map 25행(핵심 17/부속 8), 공유 계약 3개를 썼다. 구조도·스펙·빌드·실행은 하지 않았다. 목적 미정.

## [2026-11-14] update | craft-anything feature map을 "우리 절차 보완" 목적으로 재구성

사용자가 목적을 "AI 분석→스펙 문서화 절차의 보완·개선점 찾기"로 정했다. 증거 레코드(`evidence/lib.rs`), `unknown.rs`, `investigation_tools.rs`, `skill.md`, `mcp/prompts.rs`, `rebuild/brief.rs`, `js_ledger.rs` 머리와 `compare_tools.rs`·`kinds/mod.rs`·`clean_room.rs` 등을 읽었다.
overview 2절을 20행(우리 절차 대응 1~11 세분, 15~20 묶음)으로 바꾸고 "우리 절차와 맞대어 볼 후보" 표(가설, 미확정)를 추가했다. next·index·handoff를 갱신했다. 구조도·스펙·실행은 하지 않았다.

## [2026-11-15] capability | craft-anything 우리 절차 대응 스펙 11개 완료

사용자 승인 범위(행 1~11)를 서브에이전트 6개(Opus high 4, Sonnet medium 2)로 나눠 3단계로 작성했다. 코드만 읽었고 빌드·테스트·실행은 하지 않았다. 9→8, 1→2→3→4, 6, 10을 병렬로 쓰고, 7(선행 8·9·10)과 5·11(선행 3·1)을 이어서 썼다. person-inbox·rebuild-ledger의 미결정은 같은 에이전트에 후속을 보내 닫았다(U-2는 메인이 clean_room.rs로 확인).
overview 2절을 스펙 결과로 보정(1·2·3·4·5·6·7·8·9·10·11행)하고 "우리 절차와 맞대어 본 결과" 표 A~M을 확정본으로 바꿨다. 대표 흐름과 통합 검토를 추가했다. 원본 버그(game-self-test 판정 반대 등)와 문서-구현 차이는 각 스펙 2.1에 있다. `python3 scripts/check.py craft-anything` ERROR 0.

## [2026-11-15] update | 분석 절차 개선 반영 (craft-anything 비교 + Codex 검토)

craft-anything 비교(A~M)와 Codex 의견을 합쳐 `OSS_ANALYSIS_WORKFLOW.md`(1장 check.py 행, 4장 3·4번 완료 조건, 4장 5번 원본 대조 점검 신설과 통합 검토·연결 보고 번호 이동, 선택 재구현 검증, 5장 3번 sources, 7장 부재 주장), `.claude/skills/oss-repo-spec/SKILL.md`(5·6단계, 낡은 4장 번호 참조 수정), `templates/capability-spec-template.md`(미결정 U-ID 표, 2.1 부재 주장, 2.4 검토 기록, frontmatter 주석), `templates/capability-request-template.md`, `SCHEMA.md`(status 정의), `scripts/check.py`(`cite` 점검: 인용 줄 범위)를 고쳤다. 재구현 검증은 기본 미수행(사용자 승인 시). 기존 스펙은 소급하지 않았다. `check.py cite`는 다른 레포의 기존 스펙에서 줄 범위 밖 인용 34건을 새로 보고한다(이번 변경 이전부터 있던 문제, 수정하지 않음).

## [2026-11-15] update | P2 중 E 반영, craft-anything 범위 확정

사용자 결정: P2 중 E만 반영(`templates/next-template.md` 4절에 "막힌 경로" 표, 워크플로 6장 1번, 스킬 "세션이 끊길 때"). J·M은 보류. craft-anything 행 12~14와 승인 정책 분리는 범위 제외로 확정해 `handoff.md`의 craft-anything 행을 지웠다. `reports/craft-anything/next.md`·overview 갱신.

## [2026-11-16] ingest | codex-security (security/ 신설)

`security/` 주제 폴더를 만들고(`GUIDE.md`, `repos.lock.tsv`, `.gitignore`에 `/security/repos/`) `openai/codex-security`를 전체 이력으로 clone했다. 기준 SHA `173483d`(main, 2026-11-13), 작업트리 clean.
루트·`sdk/typescript/` 두 `LICENSE` 첫머리로 Apache-2.0 확인. README 전문, 두 `package.json`·`plugin.json`, `git ls-files` 상위 경로 집계를 읽었고 코드 본문은 열지 않았다. 실행(`cs`, SDK, Docker)은 하지 않았다.
`artifacts/codex-security/repo-metadata.txt`, `reports/codex-security/overview.md`·`next.md`, `index.md` 행, `handoff.md` 대기 행(분석 목적 결정)을 추가했다. feature map·구조도·스펙은 시작하지 않았다.

## [2026-11-16] update | codex-security feature map

CLI 명령 등록부(`cli.ts`), `CodexSecurity` 공개 메서드, `scanPrompt`·`skillNameFor`, `runDeepScan`, `scan-executor.ts`, 플러그인 skill 20개와 `core-scan.md`, MCP 도구 이름(`server.ts`), `action.yml`·`docker/`를 읽고 `overview.md` 2절에 feature map 21행(핵심 17/부속 4)과 공유 계약 S1~S4를 썼다. 분석 목적은 잠정으로 가정했다.
권장 범위(행 1~9, S1·S2)를 `승인 전`으로 overview 1절과 `handoff.md`에 올렸다. `next.md`, `index.md`, `GUIDE.md`를 갱신했다. 구조도·질문·기능 스펙은 하지 않았고, 코드 본문 대부분은 열지 않았다. 실행은 하지 않았다.

## [2026-11-16] update | codex-security feature map 재구성 (skill → 호출 코드 기준)

사용자가 목적을 "보안 검증 skill과 그 skill이 호출하는 코드의 소스 이해"로 정정해 feature map을 SDK 기능 기준 21행에서 skill → MCP 도구·helper·Python 기준 17행(핵심 14/부속 3)으로 다시 나눴다. `finding-discovery`·`validation`·`attack-path-analysis` SKILL.md 전문, `compact-artifact-tools.ts` 110~215행, `artifact-candidate-ledger.ts` 앞부분, helper 목록을 추가로 읽었다. 정적 분석 코드가 없고 판단 기준이 skill 문서에 있음을 확인했다. Standard·Deep worker는 phase skill을 호출하지 않는다는 점과 호출자별 완료 책임(`final-report.md` 표)을 읽는 법에 적었다.
`overview.md`(1·2절, 권장 범위 행 1~10·S1~S3), `next.md`, `GUIDE.md`, `index.md`, `handoff.md`를 갱신했다. 구조도·질문·기능 스펙은 하지 않았고 실행도 하지 않았다.

## [2026-11-16] update | archify 기준 SHA 갱신 (a406594 → a7ed6fd)

`visualization/repos/archify`를 새로 clone(blobless)하고 기준 SHA와 비교했다. 11개 commit, 61개 파일이 바뀌었고 스킬 본체(`archify/`)는 `scripts/check-render-output.mjs` 1개(explainer 검사 영수증을 stdout에 다 쓴 뒤 종료, +6/-2줄)뿐이다. 나머지는 `website/`·GEO 문서·README·CI 등 제외한 부속 영역이다.
동작 규칙은 그대로라서 이 파일을 `sources`로 가진 스펙 4개(`explainer`, `rendering-contracts`, `rendering-other-types`, `verification-gates`)와 `q2-verification`은 `sha`·`updated`를 올리고 `check-render-output.mjs` 줄 번호 인용 28곳을 49행부터 +4로 옮겼다. `verification-gates` R-06에는 종료 시점 차이를 한 줄 적었다. 나머지 스펙은 `a406594` 기준으로 뒀다. `overview.md` 1절에 변경 표를 쓰고 `overview`·`next`의 `sha`, `repo-metadata.txt`, `repos.lock.tsv`, `index.md` SHA를 새 값으로 바꿨다.
새 SHA의 스크립트는 실행하지 않았다(권한 거부). 영향 판단은 diff를 읽은 `코드 확인`이다. 구조도·설명 페이지는 다시 만들지 않았다.

## [2026-11-16] update | archify SKILL.md 한국어 번역

`archify/SKILL.md`(137줄, `a7ed6fd`. `a406594`와 동일함을 `git diff`로 확인)를 요약 없이 한국어로 옮겨 `visualization/reports/archify/translations/SKILL.ko.md`에 썼다. 명령·경로·필드는 원문 그대로 두고 상대 링크는 `archify/` 기준 경로 표기로 바꿨다.
`overview.md` 5절과 `index.md` archify 행에 링크를 추가했다. 번역 문서이며 지시문대로 코드가 동작하는지는 확인하지 않았다.

## [2026-11-16] update | archify 커스텀을 위한 읽기 계획

대화에서 정리한 `archify/` 구조(디렉터리별 역할, `viewer/`·`scripts/`·`archify/scripts/`의 차이, `template.html` 생성 방식, `package.json` 명령 분류)를 바탕으로 `visualization/reports/archify/next.md`에 5절(읽기 순서 9단계, 미확인 질문 8개, 결정 대기, 보지 않아도 되는 곳)을 추가하고 3절 시작 순서에 연결했다.
`handoff.md`에 archify 행(분석 목적·방식·링크 범위·뷰어 유지 여부)을 올렸다. 새로 코드를 읽지는 않았고, 5.2의 질문은 모두 `미확인`으로 남겼다.

## [2026-11-16] update | archify 지원 시각화 타입 정리 (Q4)

`repos/archify`를 기준 SHA `a7ed6fd`로 맞추고(이 PC clone은 `a406594`였음), `schemas/*.schema.json` 11개를 파싱해 `visualization/reports/archify/questions/q4-supported-diagram-types.md`를 썼다. native 10종과 페이지형 explainer의 필수 키·enum·배치 방식, `guide` 레시피 미보유 타입 4종, delta의 architecture 한정(`delta/architecture-delta.mjs:114`)을 적었다.
`overview.md` 4절과 `index.md` archify 행에 링크를 추가했고, `next.md` 5.4의 예정 문서 이름을 `q5-drill-down-links.md`로 바꿨다. 화면 모양은 렌더링하지 않아 `미확인`.

## [2026-11-16] update | archify 타입별 AI 작성물 정리 (Q5)

`visualization/reports/archify/questions/q5-what-ai-writes-per-type.md`를 썼다. `SKILL.md:32-49` 절차와 10종 스키마의 `required`를 근거로, AI가 만드는 것(타입별 JSON, explainer는 `.archify.md` 초안)과 스크립트가 계산하는 것(기하·라우팅·viewBox)을 타입별로 나눴다. `finalize` 한 줄이 렌더·검사를 돌린다는 점과 `browser-check` 때문에 "빠르다"는 이해에는 단서가 붙는다는 점을 적었다.
`overview.md` 4절, `index.md`에 링크를 추가했고 `next.md`의 예정 문서 이름을 `q6-drill-down-links.md`로 바꿨다. 실행은 하지 않았다.

## [2026-11-16] update | archify candidate.json 구조와 전체 key·value (Q6)

`visualization/reports/archify/questions/q6-json-schema-reference.md`를 썼다. `schemas/*.schema.json` 11개를 스크립트로 파싱해(`$ref`를 풀어) 최상위 구조 비교, 공통 `$defs`, 공통 `meta`(타입별 존재 표), `legend.entries` 키, `cards`, 10종 본문 키, explainer 정규 모델과 블록 13종의 필수·enum·길이 제약을 표로 만들었다. 표는 손으로 쓰지 않았다.
발견: `meta.views`는 폐기된 키로 스키마만 받고 렌더러는 읽지 않는다(`schemas/README.md`, 소스 grep). 이를 근거로 Q4·Q5에서 `views`를 선택 기능으로 적은 부분을 고쳤다. `meta.output`은 5종만 필수라 `schemas/README.md`의 "모두 필수"와 다르다. `next.md`의 예정 문서 이름은 `q7-drill-down-links.md`로 바꿨다.

## [2026-11-16] update | archify Q6에 키·값 의미와 사용 시점 추가

`visualization/reports/archify/questions/q6-json-schema-reference.md`에 모든 키 행의 "의미·언제 쓰나" 열을 추가하고 맨 위(0절)에 읽은 곳 표를 넣었다. 읽은 것: `schemas/README.md`, `references/{authoring-defaults,authoring-contract,explainer-authoring}.md` 전문, 타입별 `renderers/*/README.md` 9개 전문, `brand-marks.md`·`repository-authoring.md` 앞부분, architecture `grid.mjs`·`render-architecture.mjs`, workflow·dataflow 컴파일러, `shared/geometry.mjs`·`utils.mjs`의 해당 줄, `locales/en.json` 범례 이름. `delivery-contract.md`·`viewer-runtime.md` 등은 읽지 않았다.
enum 값 의미 사전(3절)을 추가했다. 새로 확인한 사실: architecture는 `layout`을 생략하면 모든 컴포넌트에 `pos`가 필수(`render-architecture.mjs:496-504`)라서 Q5의 "row/col/pos는 필수 아님" 표를 고쳤다. 같은 type 값이 workflow에서는 User UI·Agent logic·Policy·Tool action 등 다른 범례 이름을 갖는다. 문서에 설명이 없는 항목은 `미확인`/`추론`으로 표시했다.

## [2026-11-16] update | archify Q5에 explainer의 다이어그램 입력 방식 추가

`questions/q5-what-ai-writes-per-type.md` 4절에 explainer 본문 다이어그램 10종의 입력 방식을 표로 추가했다. 약식 행 6종(architecture·workflow·sequence·tree·timeline·erd), 별도 spec 파일 4종(dataflow·lifecycle·class·waterfall), JSON 초안은 `diagram` 블록의 `diagramType`+`spec`으로 10종 전부. `explainer-authoring.md`를 읽은 내용이며 실행은 하지 않았다.

## [2026-11-16] update | archify Q5에 finalize 후속 과정 추가

`questions/q5-what-ai-writes-per-type.md`에 5.1절을 추가했다. AI가 파일을 만든 뒤 `finalize`가 내부에서 `deliver`→`check`→`browser-check`→최종 확인을 호출하는 순서와 각 단계 산출물(HTML, `.delivery.json`, `.finalize.json`, `.finalize-summary.json`)을 표로 정리했다. 기존 finalize-orchestration·delivery·Q2 스펙을 읽어 옮긴 것이며 새로 실행하지 않았다. `deliver` 실패 시 HTML 바이트 유지와 provenance 실패 표지는 delivery 스펙(T-04)을 따랐고 Q2의 표현이 덜 정확함을 적었다.

## [2026-11-16] archify Q5 5.2·5.3 추가
- visualization/reports/archify/questions/q5-what-ai-writes-per-type.md: 5.2 브라우저 검증 판정 방식(스크립트 측정, AI는 진단만 읽고 수정), 5.3 candidate.json 역할

## [2026-11-17] archify Q5 5.4 추가
- visualization/reports/archify/questions/q5-what-ai-writes-per-type.md: 5.4 explainer steps용 다이어그램 입력 방식, 이미지 경로 규칙, 좌우 guided 배치

## [2026-11-17] archify next.md 5.6 추가
- visualization/reports/archify/next.md: 5.6 커스텀 수정 지점 탐색 결과(스키마·focusNodeAttrs·Passport·viewer 재생성·explainer inline)

## [2026-11-17] update | hyperframes 재clone, 기준 SHA 갱신 (b7fa007 → 5979991)
- `repos/hyperframes` clone(0.9.59, 1,634 commit 진행). `artifacts/hyperframes/repo-metadata.txt`, `reports/hyperframes/overview.md` 1절·스킬 행(21→9개)·registry 컴포넌트(238→239)·패키지 구성, `index.md` SHA 갱신. 나머지 2절 행은 재검증 전.

## [2026-11-17] ingest | hyperframes feature map 작성 (18행)
- `reports/hyperframes/overview.md` 1절(분석 대상·스펙 범위 승인 전)과 2절 "주요 기능" 표를 feature map 18행(핵심 16/부속 2)과 공유 계약 3으로 교체. `cli.ts` 등록부·`package.json`·`skills/`·`registry/` 대조, 본문 흐름은 미열람. `handoff.md`에 범위 승인 행 추가. 구조도(3절)는 미작성.

## [2026-11-17] update | hyperframes feature map 수정
- `reports/hyperframes/overview.md` 2절: 행 3을 FrameAdapter 패밀리에서 런타임 어댑터 패밀리로 정정(`RuntimeDeterministicAdapter`와 `FrameAdapter`는 별개 타입, `runtime/types.ts` 412행 확인), 행 8 이름 변경(`cli-entry-init`), 행 1·2·9·10·11 설명 보강, 행 13 참고용·스펙 제외(사용자 결정). 행 10의 "Studio·에이전트 공유"는 근거 없어 미확인으로 정정.

## [2026-11-17] update | hyperframes frame.md 참고용 표시
- `reports/hyperframes/overview.md` 행 14에 `frame.md`(디자인 입력 형식, 프리셋 13개)를 참고용으로 한 줄 추가. 스펙 제외.

## [2026-11-17] approve | hyperframes 스펙 범위 승인 (행 1~8)
- 사용자 승인: 행 1~8. 13·`frame.md` 참고용, 9~12·14~16 범위 밖, 17·18 부속 제외. `overview.md` 1절 갱신, `handoff.md` hyperframes 대기 행 삭제. wave 1(행 1) 시작.

## [2026-11-17] approve | archify 분석 목적·커스텀 방향 결정
- 사용자 결정: 목적=내부 흐름 이해+fork 후 커스텀, fork는 GitHub에 생성(이 PC clone 전), 링크 범위는 explainer만. 뷰어 유지 여부는 미정. `visualization/reports/archify/next.md` 5.3에 결정과 "뷰어가 무엇인가"(코드 확인: 렌더된 HTML에 인라인된 런타임, explainer 페이지는 `reader.js`, native 다이어그램 dialog에서만 뷰어 사용) 추가, `visualization/GUIDE.md` 목적 갱신, `handoff.md` archify 행 갱신.

## [2026-11-17] capability | hyperframes 행 1 컴포지션 계약·컴파일 스펙 draft
- `reports/hyperframes/capabilities/composition-contract.md` 작성(R-01~R-26, T-01~T-14). 독립 검토자 1명이 전 R-ID를 대조해 R-04·R-13·R-18·T-04 불일치와 누락을 찾았고, 작성자가 반영한 뒤 메인이 R-04·R-18·R-22를 코드로 재확인. `overview.md` 행 1 진입점을 producer `compileForRender` 중심으로 보정하고 `timingResolver.ts`(미연결)를 제외. 미결정 U-01(SVG id 이름 규칙·script wrapper 뒷부분)·U-02(인라인 템플릿 마운트, 행 2에서 닫을 후보)가 남아 status는 draft.

## [2026-11-17] ingest | sure feature map 작성 (20행)
- `repos/sure` clone(`1cd94e6`, AGPL-3.0), `artifacts/sure/repo-metadata.txt`, `reports/sure/overview.md` 1·2절(feature map 20행: 핵심 16/부속 4, 공유 계약 4), `index.md` 행 추가. `routes.rb`·모델/컨트롤러 디렉터리·`Provider::Registry`·`Import::TYPES`·docs 대조, 본문 흐름은 미열람. 분석 목적 미정(기능 파악이 먼저), 위치는 루트 `reports/sure/` 임시. 구조도 미작성.

## [2026-11-17] capability | hyperframes wave 2 스펙 draft (행 2·6·7)
- `reports/hyperframes/capabilities/{runtime-seek,audio-mix-fx,lint-check}.md` 작성(모두 draft). 행 7·6은 독립 검토 후 불일치(표 칸 어긋남, R-13 data-volume 적용 순서, audio_lowered 경고 소유자, 그룹 경로 재시도 검사 범위, 렌더 밖 린트 호출처 등)를 작성자에게 돌려 반영했고 메인이 R-04·R-13·R-16·R-17·R-19·R-22·R-29·R-30 등을 코드로 재확인. 행 2는 독립 검토 중.
- 행 1의 미결정 U-02(인라인 템플릿 마운트)를 행 2 R-10으로 닫음(`init.ts:1204-1222`, `compositionLoader.ts`). `overview.md` 행 2·6·7 상태 draft, 행 5 선행에 6 추가, 행 7 경계 보정(렌더 차단은 CLI `runRenderLint`), 행 6 설명 보정(렌더 true-peak·LUFS 없음). 표 구조 점검 스크립트에 섹션 키 버그가 있었고 고쳐서 네 스펙을 다시 점검.

## [2026-11-17] update | sure 한국 사용 가정 feature map 추가
- `reports/sure/overview.md` 2절에 "한국 사용 가정의 feature map" 추가(A 그대로/B CSV/C 업비트·키움·한국 시세 신규/D 제외). 코드 확인: 업비트·키움·KB 코드 없음, `ko.yml` 없음, `COMMON_ENCODINGS`에 CP949 없음, 금액 컬럼 전략 2종, API v1에 trades·transactions·valuations·security_prices create 있음. KB 파일 실물과 한국 종목 시세 동작은 미확인.

## [2026-11-17] capability | hyperframes 행 2 검토 반영, wave 3 시작
- 행 2 독립 검토(불일치 12건: discover 호출 시점, keepPlaying 분기, 렌더 replay 조건 등)를 작성자가 반영해 draft 확정, 메인이 R-08·R-20·R-22 코드 재확인. 남은 미결정 U-02·U-03. wave 3 시작: 행 3(runtime-adapters.md)·행 4(capture-encode-engine.md) 작성 중. 페이지 주입 스크립트(`buildRenderModeScript`, `HF_BRIDGE_SCRIPT`)는 행 4가 소유. init.ts:4572(재바인딩 시 discover)가 행 2 스펙에 없어 행 3 작성자가 확인.

## [2026-11-17] capability | hyperframes wave 3 스펙 draft (행 3·4), wave 4 시작
- `reports/hyperframes/capabilities/{runtime-adapters,capture-encode-engine}.md` 작성(draft). 행 4 독립 검토에서 CLI 로컬 기본 `browserGpuMode`가 `auto`라 BeginFrame을 쓰는 점(R-03·R-04), `onSubTimelineScriptFailure` hook 누락(R-12·R-50) 등 불일치를 작성자가 반영했고 메인이 `plan.ts:706-716`, `render.ts:1172-1183`, `frameCapture.ts:2747`을 코드로 재확인. 행 3은 행 2의 R-09(gsap 어댑터 건너뛰기 범위)·R-08(discover 호출 4곳)·R-22(seek 대기 timeout) 오류를 찾아 행 2가 정정.
- `overview.md` 행 3·4 상태 draft, 행 4 진입점에 페이지 주입 스크립트(producer `fileServer.ts`) 소유 반영. wave 4: 행 5(render-orchestration.md) 작성 시작.

## [2026-11-17] capability | hyperframes 행 5 렌더 오케스트레이션 스펙 draft, wave 5 시작
- `reports/hyperframes/capabilities/render-orchestration.md` 작성(R-01~R-46, draft, 미결정 0). 독립 검토에서 R-22 디스크 사전 거부 서술 오류(실제는 첫 10프레임 측정 뒤 투영), R-17 segment 디렉터리 위치(`renders/.hf-segments`), R-15 mov 오기, layered 판정, studio·benchmark 직접 호출자 누락, audio-mix-fx R-19/R-31 링크 오류 등을 작성자가 반영했고 메인이 `captureStage.ts:298`, `segmentManifest.ts:88`, `studioServer.ts:689-734` 재확인. 지시문의 "알려진 사실" 일부(5405-5420은 로그 문구, 20초는 CLI auto 한정, parallelCoordinator는 producer 14줄 re-export)가 틀렸음을 작성자가 바로잡음.
- `overview.md` 행 5 draft, 행 8 진입점 보정(오케스트레이터 호출은 `render.ts:1012-1260 executeLocalRender`). wave 5: 행 8(cli-entry-init.md) 작성 시작.

## [2026-11-17] fix | sure feature map에서 소스에 없는 행 제거
- `reports/sure/overview.md` 2절: "한국 사용 가정" 절의 C행(업비트·키움·한국 시세 신규)과 D행을 삭제하고 "가져올 범위"로 교체. 사용자 결정: 연동 구현은 직접 하고 기존 구조·연동 밖 기능만 가져온다. 소스에 없는 것은 feature map에 넣지 않는다. 1절 분석 목적 갱신.

## [2026-11-17] update | sure 코드 양 집계
- `reports/sure/overview.md` 2절 "가져올 범위"에 코드 양 표 추가(제외 후 앱 코드 358,500 → 188,769줄, 행별 모델·컨트롤러·job 합계 약 92,900줄). 파일 이름 규칙으로 센 값.

## [2026-11-17] capability | hyperframes 행 8 스펙 draft, 통합 검토, 세션 마무리
- `reports/hyperframes/capabilities/cli-entry-init.md` 작성(R-01~R-56, draft, 미결정 2). 첫 작성자가 읽기 단계에서 멈춰 파일을 못 남겨 스켈레톤 우선 방식으로 재시도해 완성. 메인이 등록 명령 56개, `execute.ts:148` 선택, R-12 종료 코드, R-45 init 덮어쓰기를 코드로 확인. 소유 행이 없는 명령 14개는 overview에 새 행 후보로 기록.
- 통합 검토(워크플로 4장 6번): 8개 스펙 `sha` 일치·선행 순환 없음·R-ID 교차 링크 점검·대표 흐름(`overview.md`)을 글로 이음. 공유 정의는 부분 대조.
- `reports/hyperframes/next.md` 작성, `index.md` 기능 스펙 칸 연결, `handoff.md` 대기 행 추가.

## [2026-11-17] decide | sure 분석 목적 재구현(Ruby 아님), 권장 범위 제안
- 사용자 결정: 다른 언어로 재구현, 스펙 문서로 동작을 남김. `reports/sure/overview.md` 1절 목적·스펙 범위(승인 전 권장안: 행 1·2·3·4·8·10·11·13 + 공유 계약 2) 갱신, `handoff.md` sure 대기 행 추가.

## [2026-11-17] capability | hyperframes 미결정 9개 읽어서 닫기
- 사용자 요청: "더 읽기만 하면 닫히는" 미결정만 확인하고 실행·범위 결정 항목은 제외. 스펙 파일당 작성자 1명씩 5명이 병렬로 처리. composition-contract U-01(R-27~R-29, C-17~C-19), runtime-seek U-02·U-03(R-40~R-46, C-23~C-26), capture-encode-engine U-01·U-02·U-04·U-05(R-55~R-58, C-22~C-24), audio-mix-fx U-02(R-35, C-18, T-14), lint-check U-02(부록 A 규칙 카탈로그 136행).
- 기존 서술 정정: audio-mix-fx R-06(길이 미정 트랙의 `end`), lint-check `distributed` 옵션·structure severity 예외, runtime-seek R-22 `styleClipsDueVisibleOnce`·1.3.4 `previewSeek` 분기·불변식 예외, capture-encode-engine R-08(병렬 워커는 브라우저 풀 비공유). 메인이 표 구조(R-ID 집합 일치, 칸 수)와 교차 링크를 재점검하고 `distributed`·SVG keeper·`placeAudio`·`previewSeek.commit`·병렬 워커 풀 비활성화를 코드로 확인. 남은 미결정 6개는 `next.md`.

## [2026-11-17] capability | hyperframes 스펙 3개 ready 승격 (독립 검토 후)
- 사용자 결정: 독립 검토 후 ready. 미결정 0건이고 선행이 ready인 composition-contract, runtime-seek, audio-mix-fx를 대상으로 읽기 전용 검토자가 1차 이후 바뀐 부분(미결정을 닫으며 추가한 R-27~R-29, R-35, R-40~R-49 등)을 코드와 대조. composition-contract 2차 검토에서 서술 오류 4건(R-27 namespace, R-29 `<`, R-04 fallback, R-13 producer `mediaStart` 이상), audio-mix-fx 2차에서 R-06 루트 호스트 예외·R-07 `<img>` 거부 규칙, runtime-seek 2·3차에서 R-45·R-46·R-40·R-42·R-02·R-49 등을 찾아 작성자가 반영. 메인이 R-27 keeper·R-29·R-04·R-06·R-45·R-46·R-42·R-48 등을 코드로 재확인.
- 각 스펙 frontmatter `status: ready`, 2.4 검토 기록 작성(대조한 R-ID, 대조하지 않은 부분, 재구현 미수행), `overview.md` feature map 상태 칸과 `index.md` 상태 표시 갱신. 낡은 문장 3건 정정(runtime-adapters R-02 4572·`5906`→`5907`, capture-encode-engine R-18 보충). render-orchestration은 선행 capture-encode-engine이 draft라 승격하지 못함.

## [2026-11-17] approve | sure 스펙 범위 승인
- 사용자 승인: 행 1·2·3·4·8·10·11·12·13·14·15 + 공유 계약 3(금액·통화 규칙, Sync 파이프라인, Provider 어댑터 계약), 14개. 제외 5~7·9·16~20. `overview.md` 1절·feature map 스펙 경로 갱신, `handoff.md` sure 대기 행 삭제. wave 0(공유 계약 3개) 시작.

## [2026-11-17] query | archify explainer 페이지 구조 Q&A
- `visualization/reports/archify/questions/q7-explainer-page-structure.md` 추가: explainer와 `template.html`의 관계(바깥 `render.mjs`+`reader.js`, 안쪽 native 다이어그램만 일반 렌더 HTML을 gzip+iframe으로 로드, `diagrams.mjs:482`), `@facts`(범위·일반 표와의 차이), 제목 `{#id span=N}`, 노드 이름 점선 밑줄(`linkTerms`), `@steps` guided 좌우 배치와 id 세 가지. `overview.md` 4절에 링크, `next.md` 5.4의 예정 문서명을 q8로 변경. 바깥 `reader.js`의 `node:`·`route:` 처리는 끝까지 읽지 않아 미확인으로 남김.

## [2026-11-17] capability | sure wave 0 공유 계약 3개 draft
- `reports/sure/capabilities/money-currency-rules.md`(R-01~R-42), `sync-pipeline.md`(R-01~R-34), `provider-import-adapter.md`(R-01~R-74) 작성. 독립 검토자 3명이 전 R-ID를 대조해 구현을 막는 불일치를 찾았고(`stale` 덮어쓰기, 삭제된 syncable 분기, 3단 취소, "뉴욕 오늘" 미구현, `CreditCard` 분기 없음 등) 작성자가 반영했다. 메인이 표본을 원본에서 확인하고 2.4 기록을 채웠다. 미결정이 남아(U-01~U-03 / U-01~U-06 / U-01) 모두 `draft`. `reports/sure/next.md` 작성, `index.md` 갱신.

## [2026-11-18] update | archify 커스텀 후보 기록
- `visualization/reports/archify/next.md` 5.7 추가: 후보 A(explainer 본문 링크 확장), B(`@steps` 칸 구조화: 입력·참조·출력·처리·다음), C(지시문 재작성)와 손볼 곳·미확인. 사용자는 B를 후보로 두기로 했고 구현은 fork clone 이후.

## [2026-11-18] capability | sure wave 1 draft 3개
- `reports/sure/capabilities/account-balances.md`(R-01~R-52), `transactions.md`(R-01~R-75), `investments-securities.md`(R-01~R-69) 작성. 독립 검토자 3명이 전 R-ID를 대조해 불일치·누락을 찾았고(reverse opening anchor 날짜의 `end_balance` 어긋남, API `update`·`destroy` 쓰기 권한 부재, Yahoo 접미사·EODHD XKOS의 USD 오염 등) 작성자가 반영했다. 메인이 표본을 원본에서 확인하고 2.4 기록을 채웠다. provider-import-adapter U-01을 account-balances R-22·R-23·R-27로 해소. 미결정이 남아 모두 `draft`. `next.md`·`index.md` 갱신.

## [2026-11-18] query | explainer 페이지 간 링크 현황 확인
- 설치본 `archify validate explainer`로 상대 `.html` 링크는 `explainer/inline-target` 오류, `https://` 절대 URL은 통과함을 확인(실행). `next.md` 5.7 후보 A에 사용처(`skills-analize/.../security-audit`의 상세 9페이지)와 확인 결과 추가.

## [2026-11-18] update | archify fork clone 확인
- `C:\Users\SSAFY\Desktop\archify`(origin=fork)를 확인: HEAD `44781293`, 분석 기준 `a7ed6fd`보다 4 commit 앞서며 변경은 docs·journal·website·llms.txt뿐이라 스킬 본체·explainer·viewer·schemas는 동일. `upstream` remote와 `custom` branch는 아직 없음, `node_modules` 미설치. `next.md` 5.3에 기록.

## [2026-11-18] update | archify fork 개발 환경 준비와 후보 A 읽기
- `C:\Users\SSAFY\Desktop\archify`: `custom` branch 생성, `upstream`(tt-a1i/archify) remote 추가·fetch(upstream/main과 `44781293` 동일), `npm ci --ignore-scripts`(devDependencies 17개), `npm run test:core` 19개 통과(90초, 기준선).
- 후보 A 읽기: `check.mjs`는 상대 href를 막지 않고 `inline.mjs`의 `referenceFor`가 유일한 관문. `next.md` 5.7에 기록. 구현은 하지 않음.

## [2026-11-18] update | archify 후보 A 구현 (fork custom branch)
- `C:\Users\SSAFY\Desktop\archify`의 `custom` branch에 `[라벨](page:파일명.html)` 링크 종류 추가(`inline.mjs`, `explainer-authoring.md`, `test/explainer-inline.test.mjs`). 단위 6개·explainer 관련 63개 통과, 샘플로 `validate`·`finalize` 통과(`check:pass`). browser-check·전체 테스트는 미실행, fork에 commit 전. `next.md` 5.7 기록.

## [2026-11-18] update | archify 후보 A를 security-audit 원고 10개에 적용해 확인
- fork clone `work/security-audit/`에서 `page:` 링크 67곳으로 바꿔 10개 페이지 finalize 통과, 개요 browser-check 통과, 링크 대상 모두 존재. 클릭 이동은 사람 확인 대기. `next.md` 5.7 기록.

## [2026-11-18] update | archify 후보 B 구현 (@steps 라벨 행)
- fork `custom` branch: `**입력** … · **참조** …` 형태의 step detail을 라벨 행으로 렌더(`step-fields.mjs` 신규, `render.mjs`, `reader.css`, `explainer-authoring.md`, 테스트 신규). 테스트 71개 통과, `work/security-audit/candidate.archify.md` 원고 수정 없이 렌더·browser-check 통과. `next.md` 5.7 기록.

## [2026-11-18] update | archify fork 정리와 운영 지침
- fork `custom` branch에서 `journal/`·`integrations/`·`.agents/`·`community/`와 의존 테스트·스크립트 3개(추적 파일 127개)를 `git rm`으로 삭제(commit 전). `fork/prune.list`·`fork/prune.mjs`·`fork/FORK.md`(upstream 병합과 conflict 처리 지침) 추가. `.github/`는 CI 테스트 6개가 의존해 남김. 테스트 통과(`test:generated`, explainer 71, `test:core` 19), `test:full`은 중단. `next.md` 5.7 기록.

## [2026-11-18] update | archify fork 변경 기록과 AI 반영 경로 확인
- fork `fork/CHANGES.md` 추가(C1 `page:` 링크, C2 `@steps` 라벨 행, P1 삭제 목록, 쓰는 법·파일·확인·한계), `fork/FORK.md`에서 링크. 확인: `SKILL.md` 24행은 explainer 문법을 `references/explainer-authoring.md`로 위임하므로 SKILL.md는 고치지 않음. `skills-analize/EXPLAINER-PROMPT.md`는 설치본(`~/.agents/skills/archify`)의 문서(5행)와 CLI(230행)를 쓰고, 설치본에는 변경이 없어 `page:`를 거부함. 설치본 갱신 또는 프롬프트 경로 변경은 사용자 결정 대기.

## [2026-11-18] update | sure wave 2 스펙 5개 작성과 독립 검토
- `reports/sure/capabilities/`에 `transfer-matching`(R-36), `imports`(R-64), `transaction-classification`(약 70), `budgets`(R-38), `recurring-transactions`(R-65) 추가, 모두 `draft`. 작성자 5명 병렬 → 독립 검토자 5명 → 작성자 반영 → 메인 표본 점검(원본 직접 확인) → 2.4 검토 기록. `check.py` ERROR 0.
- 검토에서 나온 중요 오류: 부재·전칭 주장(rake task·`FinancialDataReset` 호출처 누락), 실패 시 claim 범위, `publish` 재게시 방지 오류, 가격 변동 감지 귀결 범위, 시간대 주장(U-ID로 격하). `transactions` R-10의 "확정된 이체" 문구를 `pending` 포함으로 정정.
- overview feature map 행 3·8·10·11·13을 `draft`로 바꾸고 진입점 보강. 사용자 결정: `Loan` 상환·이자 엔진은 별도 스펙 없이 참고용.


## [2026-11-18] update | archify fork push·설치와 my-skills 추적 해제
- fork `custom`에 commit 2개(`bf29d3d6`, `1e3721b0`) push. 설치 방법 1(GitHub branch `--list`로 인식 확인)과 3(`fork/link-install.ps1`)을 마련하고 3을 적용해 `~/.agents/skills/archify`를 fork로 연결(백업 없음). `my-skills` `bc8df82` push(`upstream-review`에서 archify 제거와 이유 기록). `EXPLAINER-PROMPT.md` 수정은 사용자 결정 대기. `next.md` 5.7 기록.

## [2026-11-18] update | skills-analize EXPLAINER-PROMPT.md를 fork 기능에 맞춤
- `skills-analize/EXPLAINER-PROMPT.md`(commit 안 함): 5행에 fork 설치본 설명과 `inline-target` 오류 시 확인법, `@steps` 라벨 행 규칙, 상세·개요 사이 `page:` 링크(같은 폴더만), 렌더 후 링크 확인 one-liner(통과·`MISSING` 두 경우 실행 확인), 색인은 다른 폴더 페이지의 입구로 역할 축소. 참조 문서 `explainer-authoring.md`에는 fork가 두 기능을 이미 반영(82행, 241행)했고 `SKILL.md`는 그 문서를 읽으라고만 안내해 그대로 둠.

## [2026-11-18] update | sure wave 3 스펙 3개 작성과 독립 검토
- `reports/sure/capabilities/`에 `goals`(R-40), `reports-insights`(R-64), `ai-assistant-tools`(R-113, 도구 49개) 추가, 모두 `draft`. 작성자 3명 병렬 → 독립 검토자 3명 → 작성자 반영 → 메인 표본 점검 → 2.4 기록. `check.py` ERROR 0.
- 검토에서 나온 중요 오류: Plan 읽기 전용 주장, pledge 대조 우회 경로(Kraken), 숨김 위젯 복원 순서, 빈 응답 오류 조건, 도메인 R-ID 링크 오류(`account-balances` R-15). 이 스펙들이 `budgets` U-01(`IncomeStatement` 계약)과 U-02(`Goal.backing_within`)를 닫아 `budgets.md`를 정정(기타 투자 합이 항상 0).
- overview feature map 행 12·14·15를 `draft`로. 사용자 결정: 가족 데이터 export·import(Sure NDJSON)는 제외. 승인 범위 14개 전부 작성 완료, 통합 검토가 남음.

## [2026-11-18] update | sure 구조도(archify) 작성
- `reports/sure/diagrams/structure.json`·`structure.html` 추가(아키텍처 1장, 컴포넌트 16개). `finalize`(validate·deliver·check·browser-check) 통과, 1440×900 light 캡처 직접 확인. 영수증·캡처는 `artifacts/sure/diagrams/`. overview 3절에 링크와 그림 해설 작성.

## [2026-11-18] update | sure 기술 구성도(archify) 작성
- `reports/sure/diagrams/architecture.json`·`architecture.html` 추가(컴포넌트 10개, Docker Compose 경계 1개). 근거는 `compose.example.yml`·`compose.example.ai.yml`·`config/sidekiq.yml`·`config/schedule.yml`. `finalize` 통과, 레이아웃 보정 1회 후 교차 1곳 남음(시각 검토 확인). 사용자 요청으로 MCP·모바일·macOS 앱 제외. overview 3절에 해설 추가.


## [2026-11-18] update | video/ 주제 폴더 신설, claude-video·hyperframes 이동
- `video/`(GUIDE.md, repos.lock.tsv)를 만들고 `claude-video`, `hyperframes`의 `reports/`·`artifacts/`·`repos/`를 `video/` 아래로 옮겼다(`git mv`, clone은 `mv`). `.gitignore`에 `/video/repos/` 추가.
- `index.md` 두 행과 `handoff.md`의 경로를 `video/...`로 고치고 행 이름을 `<repo> (video/)`로 바꿨다. 이 파일의 이전 항목에 적힌 옛 경로(`reports/hyperframes/` 등)는 기록이라 그대로 둔다.
- 후보로 `rea-video`, `capsule-cinema`를 GUIDE에 올렸다. 둘 다 README만 읽었고 clone·분석은 하지 않았다.

## [2026-11-18] ingest | CLI-Anything feature map
- `repos/CLI-Anything`(HKUDS, `34f5195`, Apache-2.0)를 clone하고 `cli-anything-plugin/HARNESS.md`, `skill_generator.py`, `sync_root_skills.py`, `skills/README.md`, `registry.json` 3종, `cli-hub` 명령 등록부, gimp 하니스를 읽었다. 목적은 공통 형식·하니스 패밀리·skill 패키징 이해(개별 구현은 제외).
- `reports/CLI-Anything/overview.md`(feature map 12행, 핵심 8/부속 4, 공유 계약 2), `next.md`, `artifacts/CLI-Anything/repo-metadata.txt`, `harness-catalog.tsv`(69개 하니스 분류, 백엔드 방식은 문자열 휴리스틱) 추가. 구조도와 범위 승인은 아직.
- 문서와 구현 차이 3건을 overview 2절에 기록: `cli_anything/__init__.py` 금지 규칙 위반 8개, gimp의 Pillow 경로, `--json`·REPL 규칙 일부 미준수.

## [2026-11-18] ingest | rea-video, capsule-cinema clone
- `video/repos/`에 `rea-video`(`538eb3a`), `capsule-cinema`(`7dc9161`)를 clone했다(둘 다 main, 2026-11-17, worktree clean, Apache-2.0 `LICENSE` 파일 확인).
- `video/artifacts/<repo>/repo-metadata.txt`, `video/repos.lock.tsv` 행, `video/GUIDE.md` 상태를 갱신했다. overview·feature map은 아직 쓰지 않았다(분석 목적 미정).

## [2026-11-18] capability | CLI-Anything 기능 스펙 5개(draft)
- 사용자가 feature map 핵심 8행을 5행으로 합쳐 승인(행 1~5). 제외: 부속 6~9. 서브에이전트 5명이 병렬로 `harness-sop`, `harness-contract`, `harness-families`, `skill-packaging`, `registry-schema`를 작성했다(모두 `draft`).
- 메인 세션이 표본 6건을 원본 줄과 대조해 일치를 확인했다. 독립 검토와 재구현은 하지 않았다. 서브에이전트가 scratchpad에서 gimp·firefly-iii·jumpserver 복사본을 실행하고 wheel 2개를 빌드했으며, `repos/CLI-Anything`은 변경 없음.
- overview를 9행(핵심 5/부속 4)으로 고치고 처음 쓴 주장 4건을 정정했다: undo/redo는 세션 파일이 아니라 메모리, 오류 JSON 형식은 하니스마다 다름, 문자열 점검 수치의 의미, `generate_meta_skill.py`의 출력은 비추적 `cli-hub-skill/SKILL.md`. 패밀리 분류는 AST 기준 7종으로 바뀌었다. 차이 목록과 U-ID는 `next.md`.

## [2026-11-19] workflow | 지시 파일 prompt audit 반영
- `/claude-api prompt-audit`로 AGENTS.md·workflow·스킬·주제 폴더 GUIDE를 점검했다. 모델용 문구 문제는 없었고, 저장소와 어긋난 내용 3건을 고쳤다.
- `.agents/skills/oss-repo-spec/SKILL.md`를 `.claude/` 사본(a004b49)과 같게 맞췄다(원본 대조 점검 단계, 4장 번호, 보고 문구, 막힌 경로).
- `trading/GUIDE.md`·`code-review/GUIDE.md`에서 삭제된 `wiki/` 언급을 뺐고, `visualization/GUIDE.md`의 삭제된 `.agents/skills/archify` 경로를 `~/.claude/skills/archify`로 바꿨다.
- 사용자 확인: 규칙 원본은 `OSS_ANALYSIS_WORKFLOW.md`다. 8장 용어 정의 규칙이 전역 설정보다 우선한다고 160행에 적었다.
## [2026-11-17] ingest | ppt-master
- `repos/ppt-master`를 clone(SHA `3af3e8e`, v6.9.0, MIT). README·SKILL.md·routing.md·generate-pptx.md·edit-native-pptx.md와 scripts 패키지 구조를 읽고 `reports/ppt-master/overview.md`에 feature map 17행(핵심 15/부속 2)·공유 계약 5건을 썼다. 구현 본문은 열지 않아 대부분 추론 수준이다.
- `artifacts/ppt-master/repo-metadata.txt`, `reports/ppt-master/next.md`, `index.md` 행 추가. 구조도와 범위 승인은 아직이다. 기존 `artifacts/ppt-master/deepwiki/`는 후보 자료로 남겼다.

## [2026-11-17] update | ppt-master 목적 확정과 구조도
- 분석 목적을 "구조 파악·이해"로 확정했다. `svg_to_pptx/pptx_package/cli.py` `main`·`builder.py` 패키징 흐름, `attribution_guard.py`를 읽고 archify 구조도 1장(`reports/ppt-master/diagrams/structure.json`·`.html`)과 그림 해설을 overview 3절에 썼다. finalize 4개 gate 통과(자동 검사), 시각 검토는 하지 않았다.
- 스펙 범위 승인은 아직이다.

## [2026-11-17] update | ppt-master 구조도를 전체 과정·주체 구분으로 재작성
- 사용자 질문(AI가 하는 일, Step 2·3, 편집기, 애니메이션)에 맞춰 `generate-pptx.md` Step 3~7, `live-preview.md`, `svg_editor.md`, `references/animations.md`, `scripts/docs/pptx-animations.md`를 읽고 `reports/ppt-master/diagrams/structure.json`·`.html`을 17노드(AI/스크립트/사용자/파일/외부 API 구분)로 다시 그렸다. overview 3절 해설을 교체했다. finalize 통과, visual-check 캡처 1장을 눈으로 확인.

## [2026-11-17] update | ppt-master 코드 규모 정정
- overview 2절 미탐색 항목의 "약 60,000줄"(scripts 직속 파일만 센 값)을 테스트 제외 전체 188,288줄(255개 파일)로 고쳤다.

## [2026-11-17] update | pi 최신화 (3874b3e98 → 4afe78de, v1.5.2)
- `repos/pi`를 fast-forward(1364 커밋, 4100개 파일). `git diff --name-status`로 패키지 구성 변화(protocol·client·server·session-backends 삭제, schema·env·apps 추가)와 `packages/agent/src` 4파일 diff 전체, `packages/ai` CHANGELOG·삭제·이름 변경 목록을 확인했다.
- `reports/pi/agent/` 02(§7.5 중단 처리 재작성, §7.3 abort 확인)·00(의존 `pi-schema`)·01(`AgentToolParams`)·04(`partialJson` 제거 반영)와 03·05·06 머리 메모, `ai/` 05·01·02·03-1·03-4·04·06 머리 메모, `overview.md` §1.1 변경 표, `next.md` 재개 지점을 고쳤다. `artifacts/pi/repo-metadata.txt`, `index.md` SHA 갱신.
- 다시 읽지 않은 것: coding-agent, chord, durable 등 변경, ai 구현 본문(CHANGELOG 기준 메모만). 구조도와 Q1~Q8, learning-guide는 이전 SHA 기준 그대로다.

## [2026-11-17] update | pi ai/05-utils 코드 대조 (실행 없음)
- `3874b3e98..4afe78de`의 `packages/ai/src/utils/` diff 18파일과 현재 `validation.ts`, `streaming-json.ts`, `json-parse.ts`, `retry.ts`, `provider-retry.ts`, `overflow.ts`, `estimate.ts`, `error-body.ts`, `string-enum.ts`를 읽고 `reports/pi/ai/05-utils.md` §1~§4, §5.1, §7, §9를 고쳤다. `pi-schema`는 README의 Coercion 절만 읽었다.
- 확인된 변경: 검증이 `pi-schema`로 이동(350→69줄), `streaming-json.ts`·`parseToolCallArguments` 추가, 재시도·초과 패턴 확대, `CHARS_PER_TOKEN` 4→3.5, `pi-user-agent.ts`·`assistant-message-frame.ts` 삭제. §8 실험은 재실행하지 않아 이전 SHA 기준으로 표시했다.

## [2026-11-17] update | pi ai/03-0-event-stream 코드 대조 (실행 없음)
- `utils/event-stream.ts`, `api/lazy.ts`, `models.ts`의 `lazyStream` 호출부 diff를 읽고 `reports/pi/ai/03-0-event-stream.md`에 §2.2(응답 `durationMs` 측정), §8.3(`lazyStream` observer·signal·aborted 구분)을 추가하고 줄 번호를 새 SHA로 고쳤다. `push`·`end`·큐 동작은 diff가 없어 §3~§7 유지.

## [2026-11-17] capability | ppt-master 기능 스펙 5개
- 승인 범위(행 4·6·8·9·14, 공유 계약 C1~C4)의 스펙을 `reports/ppt-master/capabilities/`에 썼다: generate-default-pipeline(C1·C2), svg-authoring-and-quality(C3·C4), svg-to-pptx-cli(호출 규약과 코드 위치 안내), image-file-contract(파일 규약만), confirm-and-preview-ui. 작성은 서브에이전트 5개가 나눠 하고, 메인 세션이 고위험 R-ID를 원본 코드와 대조했다.
- 독립 검토(읽기 전용 서브에이전트)를 6행과 4행에 돌려 불일치를 반영했다(6행: R-04·R-05·R-06·R-10·R-12·R-14와 누락 4건, 4행: R-24 workflow.log append, report.json 이름, backup 내용, `NotesFileReadError`). 8·9·14행은 메인 점검만. 스펙 사이 U-ID는 코드로 닫았다. 재구현은 하지 않았다.
- 새로 확인한 것: `result.json`은 서버가 작성자를 구분하지 않음, `svg_to_pptx`가 `pptx_to_svg` 모듈을 import함, 노트가 없어도 내보내기는 성공함, 미리보기는 2초 폴링. 상태: 5개 모두 ready, `check.py` ERROR 0.

## [2026-11-17] update | pi ai/02-models-registry 코드 대조 (실행 없음)
- `models.ts` diff 전체와 `catalog/`(`generate.ts`, `build.ts`, `define.ts`, `reasoning.ts`, `sources/index.ts`, `providers/anthropic.ts`, `README.md` 등), `telemetry.ts`의 `observeModelRequest`, `scripts/model-data.ts` 함수 목록을 읽었다.
- `reports/pi/ai/02-models-registry.md` §6을 `catalog/` 구조(소스 먼저 전부 수집 → provider 정의 → 공용 규칙 → finalize → 저장)로 다시 쓰고, §2.1·§4.3~§4.6·§5·§7에 `refreshModelsAuth`, `identity`, 텔레메트리 관찰자, 분류기 입력 검사, OAuth 갱신 취소 내성, `totalFromProvider`를 반영했다. §6.6·§6.8의 실행 결과는 이전 생성기 기준임을 표시했다. 나머지 provider 정의 42개와 `scripts/model-data.ts` 본문은 읽지 않았다.
- `03-0-event-stream.md` §8.3의 `observeModelRequest` 설명을 보강했다.

## [2026-11-17] update | pi ai/03-1-api-anthropic 코드 대조 (실행 없음)
- `api/anthropic-messages.ts`(1646→1967줄) 전체 diff, `transform-messages.ts`, `simple-options.ts`, `strict-tool-limits.ts`, `utils/identity.ts` 앞부분을 읽고 `reports/pi/ai/03-1-api-anthropic.md`를 고쳤다: 머리에 현재 함수 위치, §3(출력 여유 15%), §4.2(client identity), §4.4(다른 모델 추론 블록 폐기, 오류 도구 결과 이미지 분리), §4.7(thinking 분기 재작성, effort "low"), §4.8, §5.2(`openBlocks`·`ToolCallArgumentsStream`), §6, §7을 고치고 §12(message threads, strict 한도 폴백, OpenRouter 비용 등)를 추가했다.
- 실행하지 않았고 서버 동작은 코드 주석 기준이다. `getIdentityHeaders`, `openrouter-cost.ts`, `session-resources.ts`, `convertMessages`·`convertTools` 본문 전체는 읽지 않았다.

## [2026-11-17] update | pi 소스 줄 수 집계
- 기준 `4afe78de`에서 tracked `src` 파일을 집계하고 테스트·평가·표시된 생성 파일을 제외했다. `reports/pi/questions/q9-source-line-count.md`와 재현 스크립트 `artifacts/pi/line-count/count.py`를 추가했다.
- `reports/pi/overview.md` 질문 목록과 `next.md`에 결과를 연결했다. 기능 동작 조사는 수행하지 않았다.

## [2026-11-17] update | pi ai/04-auth 코드 대조 (실행 없음)
- `auth/` 변경 13파일과 `env-api-keys.ts`, `lazy-oauth.ts`, `compat/extension-oauth-types.ts` diff를 읽고 `reports/pi/ai/04-auth.md`를 고쳤다. §4~§5.1(해석 순서, OAuth 갱신, 줄 번호)은 현재 코드와 일치함을 확인했다. §3.5(device_code 힌트 필드, `LoginOptions.agentName`), §5.3(환경변수 다중 지정, Qwen), §6.1(lazy-oauth, `trusted-url`, `load.ts` URL 해석), §6.2(콜백 포트 폴백), §6.3(ChatGPT 포트 충돌 시 실패)를 갱신했다. `04-01`에는 머리 메모만 추가했다.
- 읽지 않은 것: `oauth/openrouter.ts`, `xai.ts`. 실제 로그인·토큰 교환은 실행하지 않았다.

## [2026-11-17] update | pi ai/03-2-api-openai-responses 코드 대조 (실행 없음)
- `api/openai-responses.ts`(415→455줄), `openai-responses-shared.ts`(809→891줄) 전체 diff와 `utils/transcript.ts`의 `resolveTranscriptTools`를 읽고 `reports/pi/ai/03-2-api-openai-responses.md`를 고쳤다: 머리에 새 줄 번호, §4.1(client identity, `session-id` 헤더), §4.2(compat 2개 추가), §4.3, §4.5, §4.6.1(`getResponsesToolSupport`), §4.7(`promptCacheKeyMode`), §4.8(`configuration_update` 경로), §5.1(`ToolCallArgumentsStream`), §6(Business 한도 안내).
- 서버 동작 주장(OpenAI가 `additional_tools`·`configuration_update`를 어떻게 처리하는지)은 코드 주석 기준이며 확인하지 않았다. `transcript.ts` 본문 대부분은 읽지 않았다.

## [2026-11-17] update | pi ai/03-3-api-openai-compare 코드 대조 (실행 없음)
- `api/openai-completions.ts`(1726→1741줄) 전체 diff를 읽고 `reports/pi/ai/03-3-api-openai-compare.md`에 머리 메모(현재 함수 위치), §3.1(`promptCacheKeyMode`), §3.3(빈 `tools: []` 기본 생략, `requiresNonNullAssistantContent`, 공백 도구 결과), §4.2(`ToolCallArgumentsStream`, 추론 우선 처리), §4.4(OpenRouter 비용), §6.1(compat 2개)을 반영했다. §6.3 실행 결과와 `catalog/`의 compat 값은 재확인하지 않았다.

## [2026-11-17] update | pi ai/03-4-api-openai-codex-legacy 코드 대조 (실행 없음)
- `api/openai-codex-responses.ts`(1697→1725줄) diff 전체와 커밋 `bb1a2b354`(60분 연결 제한 복구) 등을 읽고 `reports/pi/ai/03-4-api-openai-codex-legacy.md`를 고쳤다: 머리(현재 함수 위치), §4.1(헤더 우선순위, identity), §4.4(`getResponsesToolSupport`), §5.2(WebSocket 재사용 55→45분, 연결 제한 재시도), §6.1·§6.2(zstd 타입, `sleep` 리스너), §7.3.
- 연결 제한 복구는 커밋 메시지와 `retry.ts` 패턴이 근거이며 실행으로 확인하지 않았다.

## [2026-11-17] pi | ai/01-types 코드 대조 (실행 없음)
- `reports/pi/ai/01-types.md`: `types.ts`(925줄)·`index.ts` diff를 읽고 헤더, §2.1~2.10, §2.11 줄 번호, §3(9~10 신설) 갱신. 정의가 `providers/compat-schema.ts`·`model-schema.ts`로 이동한 점, TypeBox 제거, 새 필드(`identity`, `disableContinuation`, `argumentsError`, `totalFromProvider`, `durationMs` 등), `lazyStream`의 `aborted` 구분 반영.
- 미확인: compat 필드별 의미 전체, `NestedToolCalls`를 채우는 곳, deferred 구현 provider.

## [2026-11-18] ingest | rea-video feature map
- `video/repos/rea-video`가 이 환경에 없어 `538eb3a`로 다시 clone했다(`repos.lock.tsv`·`repo-metadata.txt`와 같은 SHA). README, AGENTS.md, pyproject, docs 일부, SKILL.md 앞부분, CLI 서브커맨드 등록부 26개, `pipeline.decompose` 앞부분, 모든 모듈의 docstring·함수 이름을 읽었다. 함수 본문은 열지 않았다.
- `video/reports/rea-video/overview.md`(feature map 20행: 핵심 19/부속 1, 공유 계약 5), `next.md` 추가. 분석 목적은 미정, 구조도와 범위 승인은 아직이다.

## [2026-11-18] question | rea-video Q1~Q5
- feature map 3·4·6·8번과 코드 양에 관한 질문 5건을 `video/reports/rea-video/questions/q1~q5`에 답했다(`vlm.py`, `review.py`/`survey.py`, `assets.py` 전체, `speech.py`/`speakers.py`/`stems.py` 관련부, `wc -l`). 결론: agent 리뷰 루프는 API 없이 동작, 음성 인식·화자 분리는 CPU 로컬(GPU 경로 없음), Python 약 22,000줄. 실행은 하지 않았다.
- Q6 추가: `questions/q6-remake-stages.md`(10~16번 과정 설명, 진입 함수 본문까지 읽음, 실행 없음). 세션 종료, 목적 결정과 범위 승인이 남음.

## [2026-11-18] ingest | gcalcli feature map
- `repos/gcalcli`(insanum, `405639c`, v4.5.1 이후 8커밋, MIT)를 clone하고 README 앞부분, ChangeLog, pyproject, `docs/api-auth.md` 앞부분, `cli.py`·`argparsers.py` 서브커맨드 등록부, `gcal.py` 메서드 목록과 `_select_cals`·`_get_cached`·`_GetAllEvents`·`Remind`·`ImportICS` 앞부분·`AgendaUpdate`, 모든 모듈의 최상위 정의를 읽었다. 목적은 미정.
- `reports/gcalcli/overview.md`(feature map 11행: 핵심 11, 공유 계약 3), `next.md`, `artifacts/gcalcli/repo-metadata.txt`, `index.md` 행 추가. 구조도·범위 승인·실행(OAuth 필요)은 하지 않았다. README에 없는 서브커맨드 6종(delete, search, conflicts, agendaupdate, config, util)을 코드에서 확인해 overview에 기록했다.
- Q1 추가: `reports/gcalcli/questions/q1-tsv-ics-remind.md`(TSV·ICS 가져오기·remind 설명, `_tsv`·`ImportICS`·`Remind` 본문 읽음, 실행 없음).

## [2026-11-18] capability | gcalcli 기능 스펙 9개(draft)
- 사용자가 feature map 행 10(ICS 가져오기)·11(리마인드)을 제외하고 1~9를 승인했다. 서브에이전트 8회(W1: 설정·입력 파싱, W2: 인증→캘린더 선택, W3: 조회·추가, W4: 출력·수정삭제, W5: TSV 왕복)로 `config-resolution`, `oauth-auth`, `calendar-selection`, `event-query`, `input-parsing`, `event-create`, `output-rendering`, `event-modify`, `agenda-tsv-roundtrip`을 작성했다(모두 `draft`).
- 독립 검토(읽기 전용 서브에이전트)는 `input-parsing`, `calendar-selection`, `event-query`에 했다. 반증된 R-ID 없음, 누락·인용 줄 오차는 스펙에 반영했다. 나머지 6개는 메인 점검만(각 스펙 2.4). 재구현은 하지 않았다.
- 스펙 작업 중 feature map 정정: camelCase 옵션은 변환이 아니라 무시, `--noauth_local_server`(밑줄), 인증은 캐시 미스 시에만, 행 5의 `_tsv`·`_json`을 행 9로 이동, edit에는 `allday`·`default_reminders` 옵션이 없음 등. 원본 이상 동작 목록은 `reports/gcalcli/next.md` 2.1절.
- 일부 서브에이전트가 `/tmp` 임시 venv에서 스텁 API로 원본을 실행해 확인했다(`repos/gcalcli`는 변경 없음). 남은 미결정은 대부분 Google API·외부 라이브러리 동작이라 설치·실행 허용이 필요하다.

## [2026-11-19] capability | ppt-master template-candidate-selection (ready)
- 사용자 질문("Step 3에서 AI가 Stage 1 후보를 골라 담는가")을 `generate-pptx.md` Step 3·4, `routing.md` §7, `confirm-surface.md`, `confirm_ui.md`, `confirm_ui/server.py`(`_read_template_options_input`·`_build_template_library`·`_build_template_options`·`_resolve_template_confirmation`·`confirm`), `app.js` 템플릿 선택부, `apply_template.py`, `register_template.py`, index 4개로 조사해 `reports/ppt-master/capabilities/template-candidate-selection.md`를 썼다. 결론: agent는 `template_options`(`default_mode`, 지정 root)만 넣고, 후보 목록은 서버가 index 4개를 읽어 전부 만든다. 추천·정렬·필터는 없다.
- 임시 프로젝트(scratchpad)에서 server 모듈을 Flask test client로 호출하고 `apply_template.py`, `register_template.py --dry-run`, `server.py --wait-only`를 실행해 확인했다. 확정 서버 프로세스는 띄우지 않았고 `repos/ppt-master`는 변경 없음. 독립 검토 없이 메인 점검만 했다.
- `overview.md` 행 10(템플릿 시스템)의 상태를 일부 작성으로 갱신하고 `index.md` ppt-master 기능 스펙 칸에 추가했다.

## [2026-11-19] capability | artex-global 도구·skill 전체 목록(Q4)
- 사용자 요청("artex-global에서 사용하는 도구·skill 전부 정리")으로 `Dockerfile`, `agent/toolcatalog.go`, `agent/tools*.go`, `traffic/traffic.go`, `server/orchestration.go`·`platform_tools.go`·`finding_retests.go`·`customtool.go`, `db/db.go`·`schema.sql`, `skills/` 3개와 보조 script 머리말을 읽었다. 실행 없음.
- 새 문서 `ai-pentest/reports/artex-global/questions/q4-tool-skill-catalog.md`: 이미지 CLI, SDK 기본 도구, 도메인 도구, host 도구(트래픽·작업 관리 14·재검증 2·플랫폼 7·custom), skill 3개(`api-recon`만 기본 노출), MCP 2개(기본 비활성)를 종류별로 정리했다. `overview.md` 4절에 링크를 추가했다.

## [2026-11-19] ingest | CLI-Anything cli-hub와 지원 CLI 103개 목록(Q1·Q2)
- 사용자 질문("cli-anything-hub가 뭔가, 지원 CLI 103개 정리")으로 `cli-hub/cli_hub/`의 `registry.py`, `installer.py`, `cli.py`, `analytics.py`, `registry.json`, `public_registry.json`을 읽었다. scratchpad venv에 `cli-anything-hub 0.4.1`을 설치하고 `cli-hub list`·`info`·`install mermaid`와 `cli-anything-mermaid --json project new`를 실행했다. 원격 registry 캐시와 로컬 두 JSON은 차이 0이었다. `repos/CLI-Anything`은 변경 없음(`34f5195`).
- 새 문서 `reports/CLI-Anything/questions/q1-cli-hub.md`(hub 동작, install은 `install_cmd`로 pip이 GitHub 하위 폴더를 설치, 기본 활성 통계 전송), `q2-hub-catalog.md`(103개를 7분류, 필요한 것·유형 표). `artifacts/CLI-Anything/hub-catalog.tsv` 추가. `overview.md` 4절과 `next.md` 갱신.
- 정정: README 표(약 40개)는 현재 목록(103개)보다 오래됐다. registry `meta.updated`는 2026-06-19/2026-08-20으로 HEAD(2026-09-22)보다 오래됨. 첫 실행에서 `CLI_HUB_NO_ANALYTICS`를 설정하지 않아 통계가 전송됐을 수 있다.
- 같은 날 추가: 사용자 질문("SVG는 AI가 직접 만들 수 있는데 inkscape가 왜 필요한가")으로 `inkscape` harness의 `core/`와 `utils/inkscape_backend.py`를 읽고 `q2-hub-catalog.md` 5.1절에 반영했다. SVG 편집은 Python이 XML을 직접 고치고 Inkscape 프로그램은 export에만 호출한다. blender·freecad 데모는 README 주장으로 미확인.

## [2026-11-19] ingest | ppt-master default 파이프라인 실행 trace (포트폴리오 샘플, Step 1~7)
- 사용자 요청("동작을 처음부터 끝까지 순차 검증")으로 `repos/ppt-master`(`3af3e8e`, venv `.venv`)에서 Generate Default 경로를 실제로 한 번 끝까지 실행했다. 소스는 가상 포트폴리오 `artifacts/ppt-master/trace/input/portfolio.md`(5개 절, 7슬라이드). 실행 주체는 분석 세션의 agent라서 "스펙만으로 재현되는가"는 검증하지 않았다.
- 새 trace 문서(`artifacts/ppt-master/trace/`): `01-03-intake-and-init.md`, `04a-stage1.md`, `04b-stage2.md`, `04c-design-spec-and-lock.md`, `06-07-executor-and-export.md`. 산출물 사본은 `trace/snapshots/`(design_spec, spec_lock, result.final.json, svg_output 7개, notes, `.pptx`, 보고서).
- 결과: `exports/portfolio_demo_20261119_170127.pptx` 7장(`[POSTFLIGHT] status=passed`). `python-pptx`로 열어 슬라이드 7개, notes 7개, 네이티브 텍스트 shape 확인. 렌더링 육안 확인과 PowerPoint 실제 열기는 하지 않았다.
- 정정과 발견: Stage 1·2 확인 서버(`--daemon`)가 세 번 사라졌다(원인 미확인, 기본 idle 900초 포함). `--wait-only`가 같은 포트로 복구하고, 마지막은 PowerShell `Start-Process`로 분리해 정상 확정했다. `--timeout 0` 사용. agent가 서버에 HTTP를 보내지 않고 `recommendations.stage2.json`을 쓰면 서버가 요청 때 읽는 구조임을 로그로 확인했다(`04b`).
- 이 run에서 하지 않은 것: Step 5(이미지 출처 `none`), 템플릿 모드(`free_design`), `--native-charts-and-tables`(표는 shape로 변환됨), `preset-shape-vocabulary.md` 읽기(필수 core였는데 누락), 페이지별 `modules:` 한 줄(P01, P06만), 5장 뒤 lock 재읽기. 자세한 목록은 `06-07-executor-and-export.md` 2절·4절.

## [2026-11-19] workflow | 레포 explainer 지침과 템플릿 추가
- `EXPLAINER-PROMPT.md`: reports를 archify explainer로 보여 주는 절차. 개요 1장(결론 → 대표 동작의 코드 경로 → 모듈 구조 → feature map → 더 보기)을 먼저 만들고, 상세는 사용자가 고른 노드·모듈·기능·질문만 추가해 `page:` 링크로 잇는다.
- `templates/explainer-overview.archify.md`, `templates/explainer-detail.archify.md`: 패널 순서·id·제목을 고정. steps는 입력·코드·출력·처리·검증 라벨 행.
- `scripts/render-explainer.py`: 원본 clone(`repos/<repo>`)을 `--repo-root`로 넘겨 기준 SHA의 원본 줄을 인용하고, `page:` 링크 대상을 확인한다. book-to-skill 값으로 채운 견본 개요·상세가 통과했다.
- `AGENTS.md` 상황별 표에 explainer 행 추가.

## [2026-11-19] update | video/hyperframes cli-entry-init, trace 코드 추적
- `video/reports/hyperframes/capabilities/cli-entry-init.md`: U-01 닫음(인자 없는 실행 `No command specified.`, 종료 코드 2, R-08 실행 확인), R-45에 `--skill`·폴더 부재 보강, R-57(`usage` 명령)·R-58(템플릿 GSAP CDN과 render 인라인) 추가, `usage`를 행 18에서 이 스펙으로 옮김(표·R-50 개수 49). `overview.md` 행 18, `next.md` 2절 동기화.
- `video/artifacts/hyperframes/trace/00-02-entry-init-story.md`에 "코드 추적 결과" 절, `00-noargs.out` 추가.

## [2026-11-19] update | video/hyperframes lint-check R-20 정정·R-26~R-30, trace Step 3~6 코드 추적
- 사용자 요청으로 `video/artifacts/hyperframes/trace/03-06-build-check-review.md`의 check·snapshot·media-use 관찰을 `5979991` 코드로 추적했다. `check --json`을 3회 복사본에 돌리고 lint 2회·check 3회 probe를 실행했다(`/tmp` 복사본, `_scratch` 원본과 `repos/hyperframes`는 변경 없음).
- `capabilities/lint-check.md`: R-20에 `hdr`·`snapshots`·`saved`·`_meta`와 strict 제외 대상(`outside_safe_zone` 하나, info는 항상 제외) 보정. R-26(섹션별 실행 주체), R-27(`line_unread` 측정 방식), R-28(리터럴 selector `fromTo`는 `gsap_repeated_fromto_without_baseline` 발동), R-29(helper 인자 selector·위치는 침묵, 원인 줄은 추론), R-30(`gsap_timeline_set_initial_hide` 매칭 범위) 추가. 2.1 근거와 부록 A 한 줄, 확인 한계 문구 갱신, `sources`에 3개 추가.
- `trace/03-06-build-check-review.md`: 말미에 "코드 추적 결과"(Q1~Q4) 추가. 정정: ① `line_unread`는 장면별로 재지 않고 전 timeline에서 텍스트 일치·상자 겹침 90%로 이으며, 앞 장면 제목이 span 구조라 텍스트가 달라 끊긴 것이다(span 구조로 바꾸면 2건 모두 사라짐). `#fixes-t0`가 두 번째 warning이다. ② "1 similar cached asset"은 자동 재사용(`resolve.md` 3번)이 아니라 받기 직전 단어 겹침 힌트다. ③ `.media/` 경로는 lint가 존재만 확인한다. 새 probe 출력 `07-lint-probe-{helper-fn,literal}.json`, `07-check-probe-{control,span-markup}.json`.
- `next.md` 3절: check 브라우저 섹션·`snapshot --review`, `media-use resolve`를 스펙 후보로 추가(증거 포함).
- 알림: `trace/snapshots/project/REVIEW.md`의 "checker measures only the time inside the new scene" 문장은 같은 오류이나 원본 `_scratch` 사본이라 고치지 않았다.


## [2026-11-19] ingest | video/hyperframes 실제 render(--quality delivery --debug) trace Step 7 코드 추적
- 사용자 요청으로 portfolio-film(28.5 s, 1920x1080, 30 fps)을 `render --quality delivery --debug`로 한 번 돌려(21.6 s, 855프레임, h264 yuv420p + aac 48 kHz) 로그·`perf-summary.json`·`ffprobe`·`audio --json`·`.debug` compiled HTML을 `5979991` 코드로 추적했다. `repos/hyperframes`와 `_scratch`는 변경 없음.
- 새 문서 `video/artifacts/hyperframes/trace/07-render.md`(증거: `07-render.out`, `07-ffprobe.out`, `07-audio.json`, `render/`). 주요 발견: ① calibration trace 줄의 `captureMode: drawelement`는 browser probe 세션의 라벨이고 calibration은 `calibrationCaptureConfig`로 drawElement를 끈 screenshot 세션이다. 워커 5가 정해지면 `shouldClampDefaultDrawElement`가 `PRODUCER_EXPERIMENTAL_FAST_CAPTURE` 없이 drawElement를 끈다(`clampReason: parallel`). ② 워커 5는 Apple GPU disk 변형(힙 128 MB/워커, 상한 8)에서 `memory` 기준(floor(16384×0.5/1536))으로 정해졌다. ③ `delivery`→`high`→`libx264 fast crf 15 -bf 0`(x264 SEI로 확인). ④ chime의 0.4초는 `sfx_003.mp3` 앞 무음 0.403 s가 보존된 것이다. ⑤ 폰트는 `embedLocalFontFaces`(5 MiB 상한)로 data URI가 되고 중복 `@font-face`는 한 번만 남는다. ⑥ `--debug` 폴더는 producer 설치 위치 기준이라 npx 실행에서는 `~/.npm/_npx/<해시>/node_modules/.debug/<jobId>`다. ⑦ SPEC QA frame 300/360/420은 카운터 tween(컷 +0.1 s부터 0.4 s) 중간이라 SPEC 타이밍 오류이고 렌더 결함이 아니다.
- 스펙 갱신: `cli-entry-init.md` R-17·R-24·R-34·R-58 실행 확인 추가(R-58의 "렌더 결과 미확인" 해소, 번들 vs 내려받기는 `추론`). `render-orchestration.md` R-04·R-05·R-06·R-15·R-16·R-18·R-19·R-28·R-31·R-40에 실행 확인, R-04에 `.debug` 위치식 보강, R-19에 calibration 설정 보강, 새 R-47(로컬 폰트 data URI 인라인)·R-48(관측 라벨과 실제 모드). `capture-encode-engine.md` R-21·R-24·R-42·R-43·R-56 실행 확인, R-24에 producer clamp 참조. `audio-mix-fx.md` R-10·R-12·R-15·R-18·R-19 실행 확인, 새 R-36(소스 앞 무음 보존). 미결정 U-03은 이 run이 증명하지 못해 닫지 않았다.
- `lint-check.md` R-29 근거 칸: 앞서 추가한 `video/artifacts/.../fixes.html:97-114` 인용은 경로가 맞고(파일 123줄) `scripts/check.py`가 repo clone 안의 경로만 풀어서 NOTE가 났다. artifacts 사본이라 markdown 링크로 바꿔 NOTE를 없앴다. 남은 NOTE 5건(capture-encode-engine, cli-entry-init, composition-contract, render-orchestration, runtime-seek)은 이전부터 있던 생략·축약 표기 인용이다.
- `next.md` 3절에 렌더 trace 후속 실행 후보 한 줄 추가.

## [2026-11-19] question | hyperframes Q1 (실행 trace 후속 질문)
- 사용자 질문 5개(AI 몫과 스크립트 몫, GSAP 직접 작성과의 차이, runtime adapter·Remotion·음성, 소리 싱크, 작성 지침)를 `video/reports/hyperframes/questions/q1-run-roles-sync-guidance.md`에 묶었다. 근거는 trace 원 출력, adapter 파일 목록, `skills/` 문서 목록·줄 수, `media-use` 문서. 새 실행 없음.
- 발견: chime이 파일 앞 무음(0.403초) 때문에 화면보다 약 0.45초 늦다. `check`는 잡지 않았다. `REVIEW.md`(작업 폴더와 사본)에 P1로, trace `00-overview.md` 4절에 기록. 다시 렌더하지 않았다.
- 발견: clone(`5979991`) `skills/`에는 `hyperframes-core`·`-animation`·`-creative`·`-keyframes`가 없는데 이 PC `~/.claude/skills/`에는 남아 있다(Q1 6절).
- `overview.md` 4절에 Q1 링크. 트리거는 next.md 3절 후보로 이미 있어 묻지 않았다.
- 같은 날 후속: skills-analize `video/` 12개 스킬을 hyperframes 축으로 비교한 문서를 skills-analize `skill-explainers/video/hyperframes-axis-comparison.md`에 썼다(Sonnet 2개가 원본 읽기, 실행 없음). Q1 8절에 경로를 적었다.

## [2026-11-19] question | hyperframes Q2 (브라우저 편집기에서 편집 가능한 것)
- 사용자 질문 "`npx hyperframes preview`의 브라우저 편집기에서 사람이 정확히 무엇을 편집할 수 있나(코드로 확인)"를 `video/reports/hyperframes/questions/q2-studio-editing.md`에 답했다. `5979991` 코드만 읽었고 Studio·preview 실행, 설치, 빌드는 하지 않았다. `repos/hyperframes`는 변경 없음.
- 스택 확인: React 19·Vite 6·Tailwind 4·dockview 8.3.1·CodeMirror 6·Hono 4 맞음. 정정 3건: `.tsx` 574개는 테스트 포함(테스트 제외 292), Zustand는 devDependency+peer, 기본 `npx preview`는 Vite가 아니라 cli의 Hono가 미리 빌드된 SPA를 서빙(Vite는 local/dev 모드).
- 발견: ① 편집 저장 경로가 둘(브라우저 SDK 세션 기본 ON → PUT `/files` + `/history/claim`, REST `file-mutations`·`gsap-mutations`). GSAP script는 magic-string으로 편집 구간만 splice, 요소 patch·SDK 직렬화는 문서 전체를 linkedom으로 다시 쓰고 `data-hf-id`를 심는다. ② project history는 `hyperframes history --since mine`과 같은 저장소(`~/.cache/hyperframes/history`), Studio는 `who=You`. ③ helper 펼침은 Program 최상위만 대상이라 IIFE 안 helper·`steps.forEach`(구조분해)·`onUpdate` proxy tween은 `source-uneditable`/`unroll-required`로 거부될 것으로 보인다(우리 `fixes.html`·`causes.html`, 추론). ④ Auto-record는 docs보다 좁다(이미 position tween이 있는 요소만 keyframe, 정적 요소는 `tl.set`/CSS). ⑤ "Describe a change to the agent"는 클립보드 복사뿐이고 ⌘K handler는 찾지 못했다. `catch-up`은 desktop app 기록용.
- `overview.md` 4절에 Q2 링크, 5절 미확인 문구 갱신. `next.md` 3절 행 9~12에 Q2를 Studio·편집 엔진 스펙 후보의 근거로 기록(스펙은 쓰지 않음).

## [2026-11-20] ingest | paperclip feature map (feature map만)
- `paperclipai/paperclip`을 `repos/paperclip`에 clone(`46dde54`, clean)하고 `scripts/analyze-repo.sh`로 `artifacts/paperclip/`(metadata·tokei·gh repo view)를 만들었다. LICENSE는 MIT, 하위 LICENSE 6개도 MIT.
- 사용자가 목적 대신 "feature map만"을 골랐다. subagent 4개(실행 엔진 / 작업 도메인 / 통합·권한 / 배포 단위)가 진입점을 열었고, 메인 세션이 대표 심볼 40개를 grep으로 재확인했다. 실행·설치·빌드 없음.
- `reports/paperclip/overview.md`(feature map 30행: 핵심 27 / 부속 3, 공유 계약 7, 문서-코드 차이 9건), `next.md`, `diagrams/structure.{json,html}`(archify 자동 검사 4개 통과, 시각 검토 안 함). `index.md`에 행 추가.

## [2026-11-20] update | paperclip 목적·스펙 범위 지정
- 사용자가 목적(사람과 에이전트의 상호작용, 여러 에이전트 관리)과 범위(행 2·3·4·5·7·10·11·12·13·15·16·17(에이전트 신원)·18)를 정했다. `overview.md` 1절 목적·스펙 범위, `index.md` 행을 고쳤다. 스펙은 아직 쓰지 않았다.

## [2026-11-20] spec | paperclip 기능 스펙 18개 (draft)
- 사용자가 21행을 범위에 넣고 Sonnet subagent로 작성하라고 했다. 공유 계약 C2·C4·C5·C6을 먼저 쓰고, 이어서 14행(2·3·4·5·7·10·11·12·13·15·16·17(에이전트 신원·권한)·18·21)을 병렬로 썼다.
- 메인 점검: 스펙마다 고위험 R-ID 1~3개를 원본과 대조해 2.4에 남겼다. 고친 것은 C4 승인 reject wake 대상과 앞단 게이트 순서, C5 `onCancellationReady` 호출 adapter 목록과 세션 우선순위, C6 runtime-tools token scope, budgets-costs 조기 반환이다. 순환하던 `approvals` → `agents` depends를 뺐다.
- 18개 모두 미결정이 남아 `draft`다. 독립 검토와 재구현 검증은 하지 않았다. `overview.md` 2절에 링크, feature map 정정(5·10·12·13·16·18·21행), "스펙 통합 검토"(대표 흐름, 새 행 후보 9개)를 반영했다. 3절 미확인 1건(서버가 쓰는 완료 댓글)을 닫았다.

## [2026-11-20] ingest | tinyauth 초기화
- `tinyauthapp/tinyauth`를 `repos/tinyauth`에 clone(`6dfdcf0`, clean)하고 `scripts/analyze-repo.sh`로 `artifacts/tinyauth/`(metadata·tokei)를 만들었다. LICENSE는 AGPL-3.0, 하위 LICENSE 없음. `git ls-files`·README·AGENTS.md만 훑었고 코드 본문·실행·설치 없음.
- `reports/tinyauth/overview.md` 1절·2절 개요, `next.md`를 채웠다. 목적·스펙 범위는 미정이라 feature map은 쓰지 않았다. `index.md` 행, `handoff.md` 대기 행 추가.

## [2026-11-20] ingest | tinyauth feature map (백엔드만)
- 사용자 요청으로 프론트엔드를 뺀 백엔드 feature map을 `reports/tinyauth/overview.md` 2절에 썼다(14행: 핵심 12 / 부속 2, 공유 계약 4). 라우트·함수 시그니처 전체와 `proxyHandler`·`loginHandler`·context middleware·`getACLs`·`CreateSession` 본문을 읽었고 oidc·ldap·docker·kubernetes·tailscale 서비스 본문은 시그니처만 봤다. 실행 없음.

## [2026-11-20] capability | tinyauth 백엔드 스펙 초안
- 승인된 1~12행을 draft로 작성(4행 Docker만, Kubernetes·13·14 제외). GPT-6.1 Terra medium 작업자와 교차 검토로 실패·동시성 경계를 보완했다. 외부 paerser 고정 버전 소스도 확인했다.
- 12개 모두 draft. 통합 검토·선행 관계 확정과 미결정 해소가 남았으며 재구현·실행 검증은 하지 않았다. overview·next·index·handoff 갱신.

## [2026-11-22] update | roast-room 복구
- `5f86fb9`(불필요 opensource 제거)에서 지웠던 `reports/roast-room/`(overview, questions/q1-seat-communication.md)과 `artifacts/roast-room/repo-metadata.txt`를 `5f86fb9^`에서 복구했다. 내용 변경 없음.
- `repos/roast-room`를 다시 clone(--depth 50)하고 분석 기준 `e40f406`으로 checkout했다(detached, clean). `index.md` 행 복원. 사유: herdr-discuss 다인 확장 설계의 참고(동시 round, 비발언 의장).
- `scripts/check.py roast-room`: ERROR 0, NOTE 1(메타 sha 비교 불가: 옛 metadata 파일 이름이 `repo-metadata.txt`라 check가 읽지 못함, 추론).

## [2026-11-22] ingest | claude-trading-skills (trading/, overview만)
- `tradermonty/claude-trading-skills`를 `trading/repos/`에 clone(`917a9a6`, main, clean)하고 `trading/repos.lock.tsv`에 행을 추가했다. LICENSE는 MIT. README·`skills-index.yaml` 집계·workflow 2개·exposure-coach/breadth/crypto/vcp scorer 상수와 일부 헤더만 읽었고 실행·설치 없음.
- `trading/reports/claude-trading-skills/overview.md`만 썼다(feature map 12행, 핵심 발견 7개, 적용 의견). 01~05·구조도·스펙·next.md는 요청 범위 밖이라 쓰지 않았다. `index.md` 행 추가. trading/은 `scripts/check.py` 대상이 아니라 돌리지 않았다.

## [2026-11-24] ingest | Ghost-Downloader-3 (feature map)
- `XiaoYouChR/Ghost-Downloader-3`를 `repos/`에 clone(`83aaefb`, main, clean). LICENSE는 GPL-3.0. `scripts/analyze-repo.sh`로 `artifacts/Ghost-Downloader-3/`(repo-metadata, tokei, pygount) 생성.
- `engine.py`·`loader.py`·`feature_service.py` 전문, `models/pack.py`·`task.py` 일부, `task_service.py` 큐 로직, 13개 pack parser 진입점, 확장 manifest를 읽고 `reports/Ghost-Downloader-3/overview.md`에 feature map 24행·공유 계약 4·parser 우선순위 표를 썼다. 실행·설치 없음.
- archify로 구조도(`reports/Ghost-Downloader-3/diagrams/structure.{json,html}`)를 그렸다. finalize 4 gate 통과, 시각 검토 없음. 3절 그림 해설과 6행 검증 수준을 갱신했다.
- 분석 목적 미정, 범위 승인 전이라 스펙은 쓰지 않았다. `index.md` 행, `handoff.md` 대기 행, `next.md` 추가.

## [2026-11-24] update | stack-diagram (visualization/)
- `caru-ini/stack-diagram`을 `visualization/repos/stack-diagram`에 최신 `main`(`1b37594`, 2026-11-23, clean)으로 clone하고 `repos.lock.tsv`·`repo-metadata.txt`·`GUIDE.md`·`index.md`를 갱신했다.
- `5af3b09..1b37594` diff를 확인해 `overview.md` 1절(달라진 점 표)·2절(feature map 행 2~5, 7~10: Databricks/k8s/CNCF 공식 아이콘 소스, built HTML 읽기 경고, PoW 상한 26비트 및 `ICON_PREFIXES` 확장)·`next.md`를 업데이트했다.
- `EXPLAINER-PROMPT.md` 지침에 따라 `visualization/reports/stack-diagram/explainer/overview.archify.md`를 작성하고 `scripts/render-explainer.py`로 `overview.html`을 렌더했다(`overview.md` 3절 연결).

## [2026-11-24] capability | stack-diagram (visualization/)
- 승인 범위(핵심 행 1~5 + 공유 계약 C1·C2) 7개 스펙 작성 및 메인 세션 원본 대조 점검 완료(`ready` 7, 재구현 미수행, 독립 검토 미실행 — 사용자 요청).
- `overview.md` 1·2절, `index.md`, `handoff.md` 대기 행 제거, `scripts/check.py stack-diagram` 통과 확인.

## [2026-11-24] q1 | stack-diagram (visualization/)
- [q1-how-drawing-and-icons-work.md](visualization/reports/stack-diagram/questions/q1-how-drawing-and-icons-work.md) 작성: 다이어그램 수동 좌표 배치 방식, 로고 수집 출처(공식 세트 6종 + 브랜드 체인 3단 + Lucide), `build.py`의 base64 data URI 치환 구조 정리 및 `overview.md` 4절 연결.

## [2026-11-24] q2 | stack-diagram (visualization/)
- [q2-ai-vs-script-responsibilities.md](visualization/reports/stack-diagram/questions/q2-ai-vs-script-responsibilities.md) 작성: `geometry.md` 배치·화살표 규칙 요약 및 7단계 워크플로우 내 AI vs 스크립트 책임 경계 정리, `overview.md` 4절 연결.

## [2026-11-25] update | Ghost-Downloader-3 Q1 (aria2 여부와 차별점)
- `pyproject.toml`, `README.md`, `app/services/aria2_rpc.py`, `app/client.py`, `features/http_pack/task.py`, `features/zip_pack/pack.py`를 읽고 aria2 사용 여부와 기술적·제품적 차별점을 확인했다.
- [q1-aria2-and-differentiators.md](reports/Ghost-Downloader-3/questions/q1-aria2-and-differentiators.md) 작성 및 `overview.md` 4절 연결. `python scripts/check.py Ghost-Downloader-3` 실행 예정.

## [2026-11-23] create | last30days-skill (research/)
- 2026-11-23: `last30days-skill (research/)` 초기 등록 (`331025e`, MIT). `research/repos/last30days-skill` clone 및 `research/reports/last30days-skill/overview.md` 작성.
- 2026-11-23: `last30days-skill (research/)` feature map 8행 및 질문 문서 Q1~Q4 작성 (`overview.md`, `next.md`, `questions/q1~q4`).

## [2026-11-26] update | ppt-master Q1: template·layout 역할
- `docs/templates-architecture.md`, `apply-template-workspace.md`, `strategist-template.md`, `executor-structured.md`, `presentation_core` 레이아웃 예시, `anthropic` 브랜드 예시, `builder.py`를 읽고 4종 템플릿의 역할 분담과 `layout`의 `structured` 컴파일 경로를 확인했다.
- [q1-template-and-layout-role.md](reports/ppt-master/questions/q1-template-and-layout-role.md) 작성 및 `overview.md` 4절 연결.

## [2026-11-26] update | ppt-master Q2: SVG 지침·아이콘·JS 범위
- `templates/icons/README.md`, `embed_icons.py`와 `references/` 파일 목록, `git ls-files '*.js' '*.ts' '*package.json'` 결과를 확인해 SVG 작성 지침 위치, 아이콘 연동 규약, 레포 내 JS 사용 범위를 정리했다.
- [q2-svg-guidelines-icons-and-js.md](reports/ppt-master/questions/q2-svg-guidelines-icons-and-js.md) 작성 및 `overview.md` 4절 연결.

## [2026-11-26] update | ppt-master Q3: 아이콘 위치·컴포넌트화·폰트 일괄 변경
- `templates/icons/README.md`, `preset_shape_svg.py`, `shape_boolean_svg.py`, `theme_fonts.py`, `elements.py`를 읽고 번들 아이콘 위치, 컴포넌트화 한계, `.pptx` 내 글꼴(`+mj`/`+mn` 테마 연동) vs 글자 크기(run별 `sz` 고정) 일괄 변경 여부를 확인했다.
- [q3-components-and-typography-override.md](reports/ppt-master/questions/q3-components-and-typography-override.md) 작성 및 `overview.md` 4절 연결.

## [2026-11-26] update | ppt-master Q4: 레퍼런스 이미지 처리·팔레트 위치
- `image-to-pptx.md`, `brands_index.json`, `styles_index.json`, `image-palettes/_index.md`와 `ai-image-comparison/rendering/` 목록을 확인해 외부 레퍼런스 이미지 3분기 처리 및 팔레트·미리보기 위치를 정리했다.
- [q4-reference-images-and-palettes.md](reports/ppt-master/questions/q4-reference-images-and-palettes.md) 작성 및 `overview.md` 4절 연결.

## [2026-11-27] update | ppt-master 커스텀 가이드 작성
- Q1~Q4에서 확인한 `elements.py`, `theme_fonts.py`, `use_expander.py`, `svg_editor`, C3/C4 계약을 바탕으로 커스텀 지점별 구현 방안과 한계를 정리했다.
- [customization-guide.md](reports/ppt-master/customization-guide.md) 작성 및 `overview.md` 5절 연결.

## [2026-11-27] update | artex-global Q5: BaaRai/ARTEX 비교
- BaaRai/ARTEX `e5c7bfc`를 임시 clone해 보유 `fdfb7a1`과 git 이력·파일 목록·README·CHANGELOG를 비교했다(실행 안 함).
- [q5-baarai-comparison.md](ai-pentest/reports/artex-global/questions/q5-baarai-comparison.md) 작성, `overview.md` 4절 연결.

## [2026-11-27] ingest | artex-baarai (ai-pentest/)
- BaaRai/ARTEX를 `ai-pentest/repos/artex-baarai`에 clone해 `e5c7bfc`에 고정하고 진입점·도구 등록·skill·중복/검증 경로를 읽었다(실행 안 함, 구조도는 사용자 요청으로 생략).
- `ai-pentest/reports/artex-baarai/{overview,next}.md`, metadata 작성, `GUIDE.md`·`repos.lock.tsv`·`index.md`·`handoff.md` 갱신. feature map 16행, 범위 승인 대기.

## [2026-11-27] update | artex-baarai Q1: skill·CLI·도구 관계
- `agent/assembly.go`, `server/assembly.go`, skill 문서를 확인해 [q1](ai-pentest/reports/artex-baarai/questions/q1-skills-and-entry.md)을 작성하고 `overview.md` 4절에 연결했다.

## [2026-11-27] capability | Ghost-Downloader-3 (1~7행 엔진 코어)
- 분석 목적 확정(PySide6 UI 분리 + 핵심 pack 재사용을 위한 엔진 코어·계약 파악) 및 승인 범위(1~7행) 7개 기능 스펙(`boot-engine`, `feature-pack`, `link-routing`, `task-model`, `task-queue`, `name-conflict`, `task-draft`) 작성 완료.
- 선행 의존 스펙 5건(`feature-pack`, `task-model`, `link-routing`, `name-conflict`, `task-queue`)은 `lean-reviewer` 독립 검토 + 메인 점검, 나머지 2건은 메인 점검을 거쳐 7건 모두 `ready` 승격(재구현 미수행).
- `overview.md`, `index.md`, `handoff.md`, `next.md` 갱신. `python3 scripts/check.py Ghost-Downloader-3` 실행 예정.

## [2026-11-27] capability | Ghost-Downloader-3 (8~10행 외부 입구)
- 승인 범위 확장(8~10행)에 따라 `browser-bridge`, `aria2-rpc`, `cli` 3개 기능 스펙 작성 및 메인 점검 완료(`ready` 승격, 재구현 미수행).
- `overview.md`, `index.md`, `next.md` 갱신(누적 `ready 10 / 미작성 14`). `python3 scripts/check.py Ghost-Downloader-3` 실행 예정.

## [2026-11-28] update | rea 6.10.1 feature map
- `repos/rea`를 `60c0880`→`2e59f08`로 pull. README·package.json·등록부·진입점을 정적으로 읽음(빌드·실행 없음).
- `reports/rea/overview.md`(feature map 20행+공유 계약 4, 변경 표)·`next.md`, metadata, index 갱신. 구조도는 사용자 요청으로 갱신하지 않음.

## [2026-11-28] update | rea Q1 (12·14·15·16행)
- docs/guides를 읽고 reports/rea/questions/q1 작성, overview 4절 링크. 구현 코드 미대조.

## [2026-11-28] update | rea Q2 (모바일 분석)
- docs의 android·apple·harmony·jeb guide와 AndroidAnalysisService를 읽고 reports/rea/questions/q2 작성, overview 4절 링크.


## [2026-11-29] delete | agent-skills
- 사용자 요청으로 `reports/agent-skills/`, `artifacts/agent-skills/`, `repos/agent-skills/` 삭제 및 `index.md` 행 제거.

## [2026-11-29] workflow | reverse-engineering/ 신설 및 rea·craft-anything 이동
- 주제 폴더 `reverse-engineering/`(`GUIDE.md`, `repos.lock.tsv`)를 신설하고 루트의 `rea`, `craft-anything`(`repos/`, `artifacts/`, `reports/`)을 이동했다.
- `.gitignore`에 `/reverse-engineering/repos/` 추가, `index.md` 경로·표기 갱신.

## [2026-11-29] delete | insane-search, obsidian-clipper, peerjs
- 사용자 요청으로 `reports/`, `artifacts/`, `repos/` 내 `insane-search`, `obsidian-clipper`, `peerjs` 삭제 및 `index.md` 행 제거.

## [2026-11-29] ingest | Agent-Reach, agent-browser, uptime-kuma overview.md
- 3개 레포를 최신 HEAD(`Agent-Reach` `8d9ecc1`, `agent-browser` `3f43a2a`, `uptime-kuma` `ddbf686`)로 pull하고 `artifacts/<repo>/repo-metadata.txt` 갱신.
- 각 레포의 LICENSE·매니페스트·진입점·모듈 목록을 정적 코드로 확인해 `reports/<repo>/overview.md`(feature map 포함) 작성 및 `index.md` 갱신. 구조도·기능 스펙은 요청 범위 밖이라 생략.

## [2026-11-29] update | reverse-engineering: rea vs craft-anything 비교 문서 작성
- `reverse-engineering/reports/rea-vs-craft-anything.md` 작성(조사 파트, 리빌드 루프, 장단점, 2중 구조 비교) 및 `reverse-engineering/GUIDE.md`에 링크 추가.

## [2026-11-29] workflow | 검색 인프라 구축 (summary·tags, CATALOG.md, search.py)
- `SCHEMA.md`·`templates/overview-template.md`에 `summary`·`tags` 규칙을 추가하고, 전체 `overview.md`(63개)에 frontmatter를 일괄 백필.
- `scripts/build_catalog.py`·`CATALOG.md` 및 SQLite FTS5 기반 `scripts/search.py`를 추가하고, `.gitignore`( `/.cache/` ), `scripts/check.py`, `AGENTS.md` 탐색 순서를 갱신.

## [2026-11-29] workflow | handoff.md 삭제 및 레포 추가·삭제 체크리스트 반영
- `handoff.md` 삭제, `AGENTS.md`·`OSS_ANALYSIS_WORKFLOW.md`의 참조를 `index.md`·`next.md`·`CATALOG.md` 기준으로 정리하고 레포 삭제 체크리스트를 추가.

## [2026-11-30] update | last30days-skill (research/) 기준 SHA 갱신
- 새 clone 후 `331025e` → `2107c76`. overview feature map을 8행에서 13행으로 다시 쓰고 repo-metadata·repos.lock.tsv·GUIDE·index를 갱신. Q1~Q4는 이전 SHA 기준.

## [2026-11-30] capability | last30days-skill (research/) 행 5·6·8·11
- reddit-collection(ready), x-collection·trend-discovery·research-store(draft) 작성. Reddit·X는 독립 검토 지적을 반영, 메인 점검은 일부 R-ID. 원본 실행·재구현 미수행.

## [2026-12-01] capability | last30days-skill (research/) 행 2·4
- `research/repos/last30days-skill`을 `331025e`에서 `2107c76`으로 fast-forward(원격 `main`은 `28fc8d4`까지 진행, 반영하지 않음).
- `capabilities/onboarding-doctor.md`(draft), `capabilities/resolve-planning.md`(draft) 작성. 메인 점검만 수행, 실행·재구현·독립 검토 미수행.
- `overview.md`(범위·feature map·대표 흐름), `next.md`, `index.md` 갱신.

## [2026-12-01] capability | last30days-skill (research/) onboarding-doctor 미결정 해소
- `doctor.py` source builder, `backends.py`, cookie 선택, setup 요약·Rust 설치, `diagnose`·`available_sources` 코드를 읽고 R-35~R-47 추가, U-01~U-04 제거. 상태는 draft 유지(추가 규칙 원본 대조·독립 검토 미수행).

## [2026-12-01] update | last30days-skill onboarding-doctor
- R-48(extra host의 X login 보조 `box_chrome_login.py`)과 C-20 추가. 실행·원본 재대조 안 함.

## [2026-12-02] update | ai-job-search 기준 SHA 갱신 및 feature map 재작성
- `repos/ai-job-search`를 새로 clone해 `e16acee` → `98dbac6` 변경분(포털 CLI 외부 `community-portals` 분리, `10-echo-traps.md` 추가, `/html-report` 스크립트화, `work authorization`·`employment_type` 추가, 가드 강화)을 확인.
- `overview.md`(14행 feature map + 공유 계약 C1~C3 + 변경 표), `q1`~`q6` 질문 문서, `next.md`, `repo-metadata.txt`, `index.md`, `CATALOG.md`를 갱신.

## [2026-12-02] update | ai-job-search 스펙 권장 범위 정리
- 한국 구직 워크플로 참고 목적에 맞춰 `overview.md` 1절(분석 목적·스펙 권장 범위)·2절(행 2·3·7·8 경계), `next.md`, `index.md`를 승인 대기 상태로 갱신.

## [2026-12-02] capability | ai-job-search 스펙 12개 (C1~C3, 행 1·2·3·4·6·7·8·9·11)
- 범위 승인(행 9 추가). `capabilities/`에 공유 계약 3개와 기능 스펙 9개를 작성하고 모두 `ready`. 행 7·8은 LaTeX/PDF 조판 제외, 행 2는 포털 CLI 계약·중복 제거 중심.
- 검토는 메인 점검만: 인용한 줄 약 25곳을 다시 열고 `make_key`·`overall_score`·`band`를 직접 실행해 사례를 확인. 이 과정에서 04 줄 번호 설명과 `C++` 키 사례를 고침. 독립 검토·재구현·`/apply` 등 명령 실행은 하지 않음.
- `overview.md` feature map 상태·링크, `index.md` 갱신. 행 5·10·12·13·14는 미작성.


## [2026-12-02] update | ai-job-search capabilities 파일 읽기 순서 번호 부여
- `reports/ai-job-search/capabilities/` 12개 스펙 파일에 읽기·의존 순서(`01-`~`12-`) 접두사를 붙이고, 스펙 내부 `depends`·본문 참조, `overview.md`, `next.md`, `index.md` 링크를 일괄 갱신.
- `python scripts/check.py ai-job-search` 통과 (`ERROR 0 / NOTE 2`).

## [2026-12-02] update | 기능 스펙 파일명 NN-<기능-slug>.md 규칙 반영
- `OSS_ANALYSIS_WORKFLOW.md`(1장·4장), `SCHEMA.md`, `templates/capability-request-template.md`, `templates/overview-template.md`, `templates/next-template.md`에 읽기·의존 순서 두 자리 번호(`NN-`) 접두사 규칙을 반영.

## [2026-12-01] ingest | herdr-plugin: repodash·visor·zoetrope clone, dashboard 구성 방식 정리
- `herdr-plugin/repos/`에 clone, `repos.lock.tsv`·GUIDE·index 갱신, `herdr-plugin/reports/dashboard-composition.md` 작성. 설치·실행 안 함.

## [2026-12-01] update | herdr-plugin: dashboard 문서에 마우스 조작 절 추가
- 세 레포의 mouse event 처리 코드를 읽고 `herdr-plugin/reports/dashboard-composition.md` 5절 추가. 실행 안 함.

## [2026-12-01] workflow | log.md 추가 방식 명시
- `SCHEMA.md` "log.md" 절에 "파일을 읽지 말고 >>로 추가한다" 규칙을 넣었다.

## [2026-12-01] ingest | herdr-plugin: repodash·visor·zoetrope feature map
- 세 레포의 원본을 읽고 `herdr-plugin/reports/<repo>/overview.md`를 작성(스펙·구조도 없음), index·GUIDE·CATALOG 갱신, 비교 문서의 issue 갱신 간격 보정. 실행 안 함.

## [2026-12-01] ingest | video-shotcraft (video/) clone·feature map
- `video/repos/video-shotcraft`에 clone(`28c4648`), repo-metadata·repos.lock.tsv·GUIDE·index 갱신. SKILL.md 전문, 매니페스트, CLI·workbench 진입점을 읽고 `video/reports/video-shotcraft/overview.md`(feature map 18행, 공유 계약 4)·`next.md` 작성. 구조도·실행 없음.

## [2026-12-01] update | herdr-plugin: repodash Q1
- card의 lazygit·note·cover, agent 상태·context, workspace 이동 코드를 읽고 `herdr-plugin/reports/repodash/questions/q1-card-features.md` 작성, overview에 링크.

## [2026-12-01] update | herdr-plugin: visor Q1
- 화면 구성, 조립·그리기, plugin runtime 코드를 읽고 `herdr-plugin/reports/visor/questions/q1-screen-and-plugin.md` 작성, overview에 링크.

## [2026-12-01] update | herdr-plugin: visor Q1 보충, zoetrope Q1
- visor built-in 추가 방법을 Q1에 보충, zoetrope의 live tail·replay 코드를 읽고 `herdr-plugin/reports/zoetrope/questions/q1-live-and-replay.md` 작성.

## [2026-12-01] update | reverse-engineering: 웹 네트워크 캡처 방식 확인
- rea·craft-anything의 CDP·HAR·mitmproxy 코드를 읽고 reverse-engineering/reports/rea-vs-craft-anything.md 3.5절 추가. 실행 안 함.

## [2026-12-02] update | video-shotcraft (video/) Q1 입력 영상 분석 방식
- SKILL.md·pipeline.md·aesthetic-rules.md·sfx-source.py를 확인해 `questions/q1-video-input-analysis.md` 작성, overview 4절 링크. 실행 없음.

## [2026-12-02] update | rea-video (video/) 기준 SHA 갱신
- `538eb3a` → `966fe40`(커밋 72개). diff·CLI 등록부·신규 모듈 docstring을 읽고 overview feature map 21행으로 갱신(moments 추가, 7행 수정), 변경 표 추가, repo-metadata·repos.lock.tsv·GUIDE·index·next 갱신. Q1~Q6은 이전 SHA 기준으로 두고 next에 재확인 표시. 실행 없음.

## [2026-12-02] update | rea-video (video/) Q7 영상 이해 방식
- `pipeline.py` `decompose` 본문, `survey.py`·`features.py` docstring, `vlm.py` `SHOT_PROMPT`·`shot_hints`를 읽고 `questions/q7-how-it-understands.md` 작성, overview 4절 링크. 실행 없음.

## [2026-12-03] update | claude-trading-skills (trading/) 기준 SHA 갱신·feature map 재작성
-  → (커밋 311개) checkout, repo-metadata 신규·repos.lock.tsv 갱신. skills-index 집계, workflow 4개, exposure-coach(새 FTD cap overlay), provenance·fmp_client·price_bars 생성 구조를 읽고 overview를 템플릿 형식(feature map 17행·공유 계약 3, 변경 표, 그림 해설 글)으로 재작성, next.md 작성, index 갱신. archify는 사용자 요청으로 제외. 스펙 범위 승인 대기. 실행 없음.

## [2026-12-03] update | claude-trading-skills (trading/) Q1 지표와 사용 방식
- exposure-coach 입력 추출 함수, 시장 레짐 skill 6개의 scorer 가중치와 calculator docstring, ftd 상수를 읽고 코드 구성 줄 수를 집계해  작성, overview 4절 링크. 실행 없음.

## [2026-12-03] spec | claude-trading-skills (trading/) 점수 산정 스펙 12개 draft
- 사용자 승인 범위(A 시장 게이트 1~6, B 종목 점수 7~12, 내용은 점수 기준·데이터·과정)로 feature map 23행 재편, 서브에이전트 6개가 capabilities/01~12 작성(모두 draft). 원본 대조 점검·통합 검토·보정 제안 반영은 next.md 2절에 남김. 실행 없음.

## [2026-12-03] review | claude-trading-skills (trading/) 스펙 12개 ready
- 읽기 전용 검토 서브에이전트 6개(고위험 R-ID·C-ID 줄·수락 사례 손계산) → 수정 서브에이전트 6개 반영. 구현 영향 결함 03(신고가 재개 검사 시점)·07(피벗 대체 경로)·04(T-07·T-08 불성립) 수정, 05 U-01은 메인이 생산자 JSON 조립 코드로 해소. feature map 보정(3·5·7·10·12행, S1 보충, S4 후보), Q1 점수표 정정(2.7절), overview 8절 통합 검토, index·next 갱신. 재구현 미수행.


## [2026-12-04] update | rea-video (video/) Q7 보강
- 컷 찾기 상세(`shots.py`)와 VLM 자리에 구독 CLI agent 넣기(agent 파일 왕복 경로, `ask_json` 교체 지점).

## [2026-12-04] update | codeburn·tokscale (artifacts/) 기준 SHA 갱신
- clone pull (codeburn `9a40cc6`→`88054de` 150 commits, tokscale `aebe4ea`→`255ef33` 899 commits). repo-metadata·index SHA만 갱신, reports 내용 갱신은 사용자 요청으로 보류. 새 HEAD 재확인 결과는 프로필 repo `usage-card/SPEC.md`에 반영.

## [2026-12-06] ingest | ai-website-cloner-template (reverse-engineering/) 초기 분석 · feature map
- `https://github.com/JCodesMore/ai-website-cloner-template` clone(`14085f8`, v0.6.2, MIT). feature map 8행(핵심 7 / 부속 1)과 공유 계약 2개를 `reverse-engineering/reports/ai-website-cloner-template/overview.md`에 쓰고 `next.md`를 만들었다. 실행 코드 없이 `/clone-website` 스킬(SKILL.md 61줄 + 참고 문서 2개)이 핵심이라는 점, AGENTS.md와 코드의 차이 3건(scripts/ 비어 있음, Vercel 설정 없음, pixel-perfect 표현)을 기록. 목적 미정, 스펙 범위 승인 대기(권장안 F1~F6). archify 구조도는 사용자 요청으로 생략. 스킬 실행·빌드는 하지 않음.

## [2026-12-06] spec | ai-website-cloner-template (reverse-engineering/) 조사·비교수리 스펙 5개 ready
- 사용자가 "어떤 식으로 조사하고 비교해 다시 고치는지만 본다"고 정해 feature map을 5행으로 재편(경로 매핑·첫 빌드·입구·출력 틀·Docker/CI는 범위 밖)하고 `capabilities/01~05`를 썼다: 폭·레이아웃·자산, 변화 요인·상태 증거, Framer·모션, 증거 정리·인계, 비교·수리·완료 판정. 스펙은 "스킬이 agent에게 시키는 내용"이며 R-ID 51개를 줄 단위로 대조했다(메인 점검, C-ID 줄 번호 1건 수정). 독립 검토·실행·재구현은 하지 않았다.
