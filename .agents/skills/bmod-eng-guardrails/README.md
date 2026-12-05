# `bmod-eng-guardrails`

ORCIA-internal BMAD v7.2 adapter module that dispatches deterministic, zero-LLM-token checks to ORCIA's repository-local `scripts/` gates.

> **Scope Note**: This module is an ORCIA-internal adapter, not a standalone portable package. It requires running inside an ORCIA repository root containing `scripts/` (`scripts/agent_check.py`, `scripts/preflight_story_scope.py`, `scripts/scout_pack.py`, `scripts/lint_tests.py`, `scripts/check_agent_rules.py`, `scripts/lint_agent_governance.py`, `scripts/lint_spine.py`, `scripts/agent_token_report.py`, `scripts/generate_story_tlr.py`).

## Subcommands (`scripts/eng_guardrails_cli.py`)

`preflight | scout | gate | lint-tests | lint-rules | lint-governance | lint-spine | budget | stage-diff | token-report | generate-tlr`

## ORCIA Adapter Configuration (`guardrails_config.py`)

Threshold and selector overrides live in `_bmad/custom/eng-guardrails.toml` (see `assets/eng-guardrails.example.toml`) or under `[modules.eng-guardrails]` in `_bmad/custom/config.toml`, loaded by `scripts/agent_check_lib/guardrails_config.py`.
Resolution order: explicit `--config` -> `_bmad/custom/eng-guardrails.toml` -> `_bmad/custom/config.toml` -> `_bmad/config.toml` -> ORCIA defaults.
