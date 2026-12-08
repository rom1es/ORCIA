- source_plan: `docs/implementation-artifacts/bmad/epic-test-estate-optimization/tickets/story-opt-12-story4-consolidations-mutmut-and-layer-markers-plan.md`
  summary: Clear OPT-12's 10 `mutmut_verified_consolidations` entries in `scripts/lint_tests_ratchet.json` back to `[]` and restore `consolidations=0` / `== []` assertions in `tests/unit/tooling/test_lint_tests_ratchet.py` once OPT-12 merges to `main` (mirroring commit `8092fa9b`).
  evidence: OPT-12 remains uncommitted during review (`no git commit`), so `collect_git_test_diff` requires those 10 entries until merge.
