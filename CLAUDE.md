@AGENTS.md

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

- Scope all queries to the active checkout/worktree. Refresh index with `npx gitnexus analyze --index-only`.
- Run `impact({target, direction: "upstream"})` before editing **existing exported/shared symbols** (skip newly created files and local private helpers); treat `risk: UNKNOWN` as unresolved and confirm with `grep_search`.
- Run `detect_changes({scope: "all"})` before committing; treat `partial: true` or `truncated: true` as incomplete.
- Skills: `.agent/skills/gitnexus-{cli,impact-analysis,debugging}/SKILL.md`.
<!-- gitnexus:end -->
