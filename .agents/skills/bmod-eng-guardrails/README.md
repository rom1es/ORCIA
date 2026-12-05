# `bmod-eng-guardrails`

Reusable, zero-LLM-token deterministic engineering guardrails module for BMAD v7.2+.

## Subcommands (`scripts/eng_guardrails_cli.py`)

`preflight | scout | gate | lint-tests | lint-rules | lint-governance | lint-spine | budget | token-report | generate-tlr`

## Project Adapter Config

Override defaults without modifying module files by creating `_bmad/custom/eng-guardrails.toml` (see `assets/eng-guardrails.example.toml`) or adding `[modules.eng-guardrails]` in `_bmad/custom/config.toml`.
Resolution order: explicit `--config` -> `_bmad/custom/eng-guardrails.toml` -> `_bmad/custom/config.toml` -> `_bmad/config.toml` -> ORCIA defaults.
