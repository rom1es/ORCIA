@AGENTS.md

For full test pyramid & anti-test-debt rules see [`docs/testing-strategy.md`](docs/testing-strategy.md); for delivered capabilities grep [`docs/product/capabilities.yaml`](docs/product/capabilities.yaml) by CAP ID.

@AGENTS.md

For full test pyramid & anti-test-debt rules see [`docs/testing-strategy.md`](docs/testing-strategy.md); for delivered capabilities read [`docs/product/capabilities-index.md`](docs/product/capabilities-index.md) first, then grep [`docs/product/capabilities.yaml`](docs/product/capabilities.yaml) by CAP ID.

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

- Scope all queries to the active checkout/worktree. Refresh index with `npx gitnexus analyze --index-only`.
- Run `impact({target, direction: "upstream"})` before editing **existing exported/shared symbols** (skip newly created files and local private helpers); treat `risk: UNKNOWN` as unresolved and confirm with `grep_search`.
- Run `detect_changes({scope: "all"})` before committing; treat `partial: true` or `truncated: true` as incomplete.
- Skills: `.agent/skills/gitnexus-{cli,impact-analysis,debugging}/SKILL.md`.
<!-- gitnexus:end -->
