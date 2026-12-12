# Story 5 Plan — Declarative Packs Agents Skills and Gates

## Intent
Translate the 13 non-i18n declarative pack markdown files across `packs/sdlc/{agents,skills,gates}/` and `packs/orcia-docs/{agents,skills}/` into English in-place (REQ-07, REQ-08, OKR-2) while preserving all filenames, slugs, `x-orcia` YAML frontmatter contract keys/values, `@Redacteur-Documentation-Orcia` handle, and `packs/sdlc/help/fr/` untouched.

Docs/declarative-markdown-only story; exempt from TLR per `[R-CORE-11]`.

## Scope
1. `packs/orcia-docs/agents/redacteur-documentation-orcia.md`
2. `packs/orcia-docs/skills/redaction-aide-bilingue.md`
3. `packs/sdlc/agents/agent-us.md`
4. `packs/sdlc/agents/crl-etude-archi.md`
5. `packs/sdlc/agents/crl-socle-generateur.md`
6. `packs/sdlc/agents/orchestrateur-produit.md`
7. `packs/sdlc/gates/hunter-archi-contradicteur.md`
8. `packs/sdlc/gates/hunter-prd-challenger.md`
9. `packs/sdlc/gates/hunter-us-controller.md`
10. `packs/sdlc/skills/decoupe-us-invest.md`
11. `packs/sdlc/skills/diagrammes-mermaid.md`
12. `packs/sdlc/skills/qualification-besoin.md`
13. `packs/sdlc/skills/redaction-prd-wsjf.md`

Preserved untouched: `packs/sdlc/help/fr/spaces-sources.md`, `packs/sdlc/help/en/spaces-sources.md`, all `.yaml`/`.yml` pack manifests/workflows, `x-orcia` contract blocks, `command_handle` slugs, `skill_refs`, `connector_slots`, and `# @Redacteur-Documentation-Orcia`.

## Verification
- `.venv/bin/python scripts/check_markdown_english.py --strict --path packs` (`0` hits; `help/fr/` excluded)
- `git diff -- packs/sdlc/help/fr/` (empty output)
- `.venv/bin/pytest tests/unit/packs/test_declarative_packs_loading.py tests/unit/test_federated_catalog.py tests/unit/test_help_orcia_docs_workflow_count.py tests/unit/test_declarative_packs_and_durable_wizards_persistence.py tests/unit/test_story_3_2e_sdlc_pack_and_connectors.py tests/unit/test_epic_11_story_11_4_pack_builder_processes.py` (all pass)
- `pnpm --filter @orcia/web test --run src/__tests__/declarative-packs-and-durable-wizards-f5.test.tsx src/__tests__/epics-14-15-process-studio-v2-and-declarative-packs.test.tsx src/__tests__/story-31-6-pack-registry-and-slots.test.tsx src/__tests__/shell-assistant-agents-and-processes.test.tsx` (all pass)
- `git status --short` (only the 13 pack `.md` files modified and this plan file untracked)
