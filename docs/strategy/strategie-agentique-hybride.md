# **Sommaire — Document de référence consolidé : Stratégie agentique hybride**

> 1. **Principes directeurs et architecture hybride (déterministe vs probabiliste)**
   * 1.1 Séparation stricte orchestration déterministe / exécution LLM
   * 1.2 Cartographie des composants BMAD v7.2 et des guardrails locaux ORCIA
   * 1.3 Schéma d'enchaînement des appels et graphe de dépendances (BMAD vs ORCIA / Déterministe vs Non déterministe)
> 2. **Gouvernance BMAD v7.2, altitudes fractales et précédence ORCIA**
   * 2.1 Arbre fractal *Intent-Spec* et couplage par rayon d'impact
   * 2.2 Hiérarchie des couches de configuration et règles de fusion TOML
   * 2.3 Clauses de précédence ORCIA sur le socle BMAD amont
> 3. **Routage multi-modèles, plafonds opérationnels et stratégie KV-Cache (Q-08)**
   * 3.1 Matrice des rôles, paliers de modèles et plafonds de tours
   * 3.2 Discipline d'économie de contexte et de lecture (Q-07, R-READ-02)
   * 3.3 Rotation de session aux frontières de phase (Q-08)
> 4. **Cycle de vie complet d'une story (interactif bmad-build et autonome bmad-build-auto)**
   * 4.1 Phase 0 : Preflight, Scout AST et verrouillage d'intention
   * 4.2 Planification, Checkpoint 1 et délégation d'implémentation
   * 4.3 Portes post-worker, boucle de réparation séquentielle et revue multi-lentilles
   * 4.4 Séquence de clôture on\_complete (close-story 1–8 \+ commit local 9\) et génération du TLR zéro-token
> 5. **Cadence de revue (T-D3), staging filtré et exigences qualité AD-17**
   * 5.1 Déclencheurs de bascule quick → thorough et configuration des lentilles
   * 5.2 Staging filtré workspace-local (.agent\_check/tmp/)
   * 5.3 Cibles AD-17, couverture diff-cover, domaines Tier-1 et cliquets (*ratchets*)
> 6. **Contrôle des boucles, escalade (R-ROUTE-03) et hygiène documentaire**
   * 6.1 Propriété des artefacts et plafonds de tentatives (Q-02)
   * 6.2 Arbre d'escalade strict (pro docs-only vs HALT opérateur)
   * 6.3 Machine à états des retries, boucles et escalade (post-worker, bmad-fixer-worker, Q-02, R-ROUTE-03)
   * 6.4 Budgets d'attention (AGENTS.md, always-on) et détection de dérive
> 7. **Chaîne d'outillage déterministe (agent\_check.py) et télémétrie de coût**
   * 7.1 Exécution bornée, reçus SHA-256 et règle de rebond (*bounce rule*)
   * 7.2 Sélection d'impact statique AST et sharding Playwright fail-closed
   * 7.3 Modèle de coût pondéré et audit de transcripts (agent\_token\_report.py)
> 8. **Topologie Git, worktrees et isolation de l'outillage**
> 9. **Annexe opérationnelle — Guide multi-projets bmod-eng-guardrails**

#

# **Partie I — Document de référence consolidé : Stratégie agentique hybride**

##

## **1\. Principes directeurs et architecture hybride**

###

### **1.1 Séparation stricte orchestration déterministe / exécution LLM**

La stratégie agentique hybride d'ORCIA repose sur un principe d'ingénierie système : **ne jamais déléguer à un LLM une vérification, un comptage, un filtrage ou un état que du code déterministe peut prouver à 0 token**. Les agents probabilistes conservent la responsabilité du raisonnement produit, de la conception, de l'écriture de code et de l'analyse sémantique des cas limites ; l'ensemble des vérifications de conformité, de couverture, de budget temps, d'impact AST et de traçabilité repose sur des scripts Python locaux exécutés en mode *zero-trust*.
Cette séparation est concrétisée par le remplacement de l'ancien vérificateur LLM v6 (verifier.md) par la porte déterministe scripts/agent\_check.py gate, qui émet un verdict machine (.agent\_check/gate\_verdict.json) indépendant des déclarations du worker et enregistre explicitement toute contradiction (worker\_claim\_contradicted).

###

### **1.2 Cartographie des couches de la plateforme hybride**

| Couche | Rôle dans la stratégie | Implémentation de référence |
| :---- | :---- | :---- |
| **Socle méthodologique (bmod-core-tools \+ bmod-method v7.2.0)** | Facilitation documentaire, personas spécialisés (Mary, John, Sally, Winston, Sofia, Amelia), arbre de tickets fractal et workflows de build/revue. | .agents/skills/bmad\*, \_bmad/scripts/, \_bmad/method/scripts/ |
| **Gouvernance SSOT & Playbooks** | Autorité unique des seuils AD-17, routage de modèles, règles de couches backend/frontend et budgets d'attention. | AGENTS.md, docs/agent-playbooks/GOVERNANCE-SSOT.md, layers/backend.md, layers/frontend.md |
| **Personnalisation BMAD v7.2** | Injection cross-skill des invariants, précédences ORCIA, lentilles de revue et séquence de clôture on\_complete. | \_bmad/custom/config.toml, rules.toml, bmad-build.toml, bmad-build-auto.toml, bmad-code-review.toml, bmad-review.toml |
| **Adaptateur bmod-eng-guardrails (v7.2.0)** | Point d'entrée CLI unifié et chargeur de seuils configurables découplant les hooks BMAD des scripts locaux. | .agents/skills/bmod-eng-guardrails/, \_bmad/custom/eng-guardrails.toml, scripts/agent\_check\_lib/guardrails\_config.py |
| **Moteur de garde-fous zéro-token** | Preflight, scout AST, lint de tests/règles/gouvernance/spine, couverture diff-cover \+ Tier-1, budgets \--no-cov, sharding E2E, TLR et télémétrie. | scripts/agent\_check.py, scripts/agent\_check\_lib/\*, scripts/lint\_\*.py, scripts/generate\_story\_tlr.py, scripts/agent\_token\_report.py |

###

### **1.3 Schéma d'enchaînement des appels et graphe de dépendances (BMAD vs ORCIA / Déterministe vs Non déterministe)**

Ce schéma modélise les enchaînements réels d'appels et de dépendances entre fichiers sur deux axes orthogonaux : l'origine du composant (**BMAD** socle amont v7.2 vs **ORCIA** spécialisation locale) et sa nature d'exécution (**Déterministe \[DET\]** à 0 token vs **Non déterministe \[LLM\]** probabiliste, paramétrés par les contrats **\[CFG\]**).

#### **Légende des quadrants et types de liens**

| Code | Origine | Nature | Rôle et fichiers représentatifs |
| :---- | :---- | :---- | :---- |
| **\[BMAD \| LLM\]** | BMAD v7.2 | Non déterministe | Workflows et agents du socle (.agents/skills/bmad-build, bmad-build-auto, bmad-code-review, bmad-dev-worker, bmad-fixer-worker, bmad-scout, bmad-architect-worker, lentilles flash). |
| **\[ORCIA \| LLM\]** | ORCIA | Non déterministe | Lentille d'architecture spécialisée injectée par customisation (arch-orcia, seule lentille pro). |
| **\[BMAD \| DET\]** | BMAD v7.2 | Déterministe (0 token) | Scripts amont de fusion TOML, résolution worktree et gestion de tickets (\_bmad/scripts/resolve\_config.py, resolve\_customization.py, config\_utils.py, \_bmad/method/scripts/tickets.py). |
| **\[BMAD↔ORCIA \| DET\]** | Passerelle | Déterministe (0 token) | Adaptateur CLI du module bmod-eng-guardrails (\_bmad/eng-guardrails/scripts/eng\_guardrails\_cli.py) relayant les 11 sous-commandes vers scripts/\*.py. |
| **\[ORCIA \| DET\]** | ORCIA | Déterministe (0 token) | Moteur local de garde-fous, AST, couverture, budgets, TLR et télémétrie (scripts/agent\_check.py, scripts/agent\_check\_lib/\*, preflight\_story\_scope.py, scout\_pack.py, lint\_\*.py, agent\_token\_report.py, generate\_story\_tlr.py). |
| **\[BMAD / ORCIA \| CFG\]** | BMAD / ORCIA | Configuration / Contrat | Fichiers TOML et Markdown pilotant le comportement sans exécution (bmod.toml, customize.toml, model-catalog.toml, \_bmad/custom/\*.toml, eng-guardrails.toml, AGENTS.md, GOVERNANCE-SSOT.md, ARCHITECTURE-SPINE.md). |

Conventions de flux dans le schéma ci-dessous :

* ──▶ : appel direct (invocation CLI, sous-agent ou sous-processus)
* ╌╌▶ : lecture ou écriture de configuration / artefact sur disque (mémoire partagée sans coût de contexte)
* ↺ : boucle bornée par compteur déterministe

####

#### **Schéma d'enchaînement des appels (vue de bout en bout)**

```
================================================================================
0. BOOT & RÉSOLUTION DE CONFIGURATION (avant exécution)
================================================================================
[BMAD | CFG] <module>/bmod.toml, <skill>/customize.toml, _bmad/config.toml
[ORCIA | CFG] _bmad/custom/{config,rules,bmad-build*,bmad-code-review}.toml
     │
     ├──╌╌▶ [BMAD | DET] _bmad/scripts/{resolve_config.py, resolve_customization.py}
     │           │       (+ _bmad/scripts/config_utils.py en worktree)
     │           └──▶ injecte règles, lentilles & hooks dans [BMAD | LLM] bmad-build / bmad-build-auto
     │
[ORCIA | CFG] _bmad/custom/eng-guardrails.toml (fallback _bmad/custom/config.toml -> _bmad/config.toml)
     └──╌╌▶ [ORCIA | DET] scripts/agent_check_lib/guardrails_config.py
                 └──╌╌▶ paramètre tous les scripts [ORCIA | DET] (seuils AD-17, globs, Tier-1)

================================================================================
1. PHASE 0 : PREFLIGHT, SCOUT AST & VERROUILLAGE D'INTENTION
================================================================================
[BMAD | LLM] Parent Orchestrator (.agents/skills/bmad-build ou bmad-build-auto)
     │
     ├──▶ ([BMAD↔ORCIA | DET] eng_guardrails_cli.py preflight)
     │         └──▶ [ORCIA | DET] scripts/preflight_story_scope.py (max_story_files = 15 + alerte plan > 1 600 tok, cible <= 1 300)
     │
     ├──▶ ([BMAD↔ORCIA | DET] eng_guardrails_cli.py scout)
     │         └──▶ [ORCIA | DET] scripts/scout_pack.py (AST + TIER1_DOMAIN_SPECS)
     │                   └──╌╌▶ [ORCIA | ART] .agent_check/tmp/scout_pack-<story_id>.md
     │
     ├──▶ [optionnel si ambiguïté] [BMAD | LLM] bmad-scout (flash, <= 10 tours, lecture seule)
     │
     └──╌╌▶ écrit [ORCIA | ART] .agent_check/story_intent.md (< 500 tokens, RO pour workers)

================================================================================
2. PLANIFICATION (step-02-plan.md) & IMPLÉMENTATION (step-03-implement.md)
================================================================================
[BMAD | LLM] Parent Orchestrator
     ├──╌╌▶ produit <leaf-stem>-plan.md (bloc gelé + ### AD-17 Test Delta)
     ├──▶ Checkpoint 1 : "Approve and stop" -> rotation de session KV-Cache (Q-08)
     └──▶ dispatche [BMAD | LLM] bmad-dev-worker (flash, <= 50 tours, contexte zéro)
               ├──╌╌▶ lit <leaf-stem>-plan.md & .agent_check/story_intent.md
               ├──▶ [ORCIA | DET] scripts/agent_search.py (recherche bornée 0-token)
               └──▶ [ORCIA | DET] scripts/agent_check.py impact
                         └──▶ [ORCIA | DET] agent_check_lib/impact.py (graphe AST inversé, Alembic, Vitest)

================================================================================
3. PORTES ZERO-TRUST, BOUCLE FIXER & ESCALADE (R-ROUTE-03)
================================================================================
[BMAD | LLM] Parent Orchestrator
     │
     ├──▶ [ORCIA | DET] scripts/agent_check.py gate --profile post-worker
     │         ├──▶ [ORCIA | DET] agent_check_lib/{gate_runner.py, static_gates.py, bounded_exec.py, receipts.py, bounce.py}
     │         ├──▶ [ORCIA | DET] scripts/lint_tests.py (anti_padding.py), ruff, mypy, audits
     │         └──╌╌▶ écrit [ORCIA | ART] .agent_check/gate_verdict.json + .agent_check/state/last_failure.json
     │
     ├──▶ ↺ si FAIL — [ORCIA | DET] agent_check.py fixer-guard --story <id> --check (exit 2 => HALT_OPERATOR_REQUIRED) :
     │         [ORCIA | DET] fixer-guard --record-dispatch ──▶ [BMAD | LLM] bmad-fixer-worker (flash, stateless, 1 tentative)
     │              └──▶ retour Parent (tour isolé) ──▶ [ORCIA | DET] agent_check.py gate --profile post-fixer + fixer-guard --record-outcome
     │
     └──▶ si plafond dépassé :
               ├── ambiguïté design/contrat ──▶ [BMAD | LLM] bmad-architect-worker (pro, docs-only sous docs/ & _bmad/)
               └── blocage code/runtime    ──▶ HALT vers opérateur humain (diagnostic 3 points)

================================================================================
4. REVUE MULTI-LENTILLES (step-04-review.md, cadence T-D3)
================================================================================
[BMAD | LLM] Parent Orchestrator
     ├──▶ [ORCIA | DET] scripts/agent_check.py stage-diff --base <baseline_rev>
     │         └──▶ [ORCIA | DET] agent_check_lib/stage_diff.py ╌╌▶ .agent_check/tmp/diff-<sha>.diff
     │
     ├──▶ dispatch parallèle (lisent le chemin du diff stagé, jamais de diff brut en prompt) :
     │         ├── [BMAD | LLM] quick (flash, <= 15)                   [toujours actif en mode quick]
     │         ├── [BMAD | LLM] edge-case-hunter (flash, <= 20)        [mode thorough / T-D3]
     │         ├── [BMAD | LLM] verification-gap (flash, <= 20)        [mode thorough / T-D3]
     │         ├── [BMAD | LLM] intent-alignment (flash, <= 15)        [bmad-code-review uniquement]
     │         └── [ORCIA | LLM] arch-orcia (pro, <= 20)               [mode thorough / T-D3 — seule lentille pro]
     │
     └──▶ ↺ triage Parent dans ## Review Triage Log (HALT si review_loop_iteration > 2, Q-02)

================================================================================
5. CLÔTURE on_complete (close-story 1–8 fail-closed + Step 9 local) & VALIDATION
================================================================================
[BMAD | LLM] Parent Orchestrator (si status in {built, done} et baseline_revision valide — court-circuité sur HALT)
     ├── 1. [ORCIA | DET] agent_check.py close-story (close_story.py — tour isolé, fail-closed sur statut/baseline)
     │         ├── 1.1 [ORCIA | DET] agent_check.py full ──▶ coverage_gate.py + tier1_risk.py ╌╌▶ .agent_check/coverage.xml
     │         ├── 1.2 [ORCIA | DET] agent_check.py gate --profile pre-merge
     │         │         ├──▶ [ORCIA | DET] scripts/lint_tests.py & scripts/lint_spine.py (lit ARCHITECTURE-SPINE.md)
     │         │         ├──▶ [ORCIA | DET] scripts/check_agent_rules.py (lit AGENTS.md, CLAUDE.md, GEMINI.md, .agents/rules/*)
     │         │         ├──▶ [ORCIA | DET] scripts/lint_agent_governance.py (lit guardrails_config.py)
     │         │         │         └──▶ [dépendance croisée] rappelle [BMAD | DET] resolve_config.py --check
     │         │         │                                         & resolve_customization.py --check
     │         │         ├──▶ [ORCIA | DET] export_openapi.py --check & generate_vitest_openapi_mocks.py --check
     │         │         └──▶ [ORCIA | DET] coverage_gate.py (diff-cover >= 80% + Tier-1) ╌╌▶ .agent_check/gate_verdict.json
     │         ├── 1.3 [ORCIA | DET] agent_check.py budget ──▶ budgets.py (--no-cov, <= 1.0 s/test)
     │         ├── 1.4 [ORCIA | DET] scripts/agent_token_report.py (multi---conv Plan+Exec, *-xhigh -> deep, step_index_inversions)
     │         │         ├──╌╌▶ [dépendance croisée] lit [BMAD | CFG] .agents/skills/bmad/assets/model-catalog.toml
     │         │         └──╌╌▶ écrit .agent_check/token_report.json
     │         ├── 1.5 [ORCIA | DET] scripts/generate_story_tlr.py (derive_tlr_filename dédupliqué)
     │         │         └──╌╌▶ lit <plan>, gate_verdict.json, token_report.json ╌╌▶ génère TLR + README.md (0 token)
     │         ├── 1.6 [ORCIA | DET] pnpm site:sync
     │         ├── 1.7 [ORCIA | DET] scripts/check_implementation_docs.py (valide TLR, README.md + pre-merge & ### 3.4 si >= 2026-12-11)
     │         └── 1.8 [ORCIA | DET] pnpm site:check
     └── 2. Step 9 : Commit local sélectif des artefacts de clôture & contrôle git status --porcelain (sans git push)

[Humain] ──▶ [BMAD | DET] _bmad/method/scripts/tickets.py mark <container-dir> <ref> done
```

####

#### **Matrice des dépendances d'appels et points de couplage croisé BMAD ↔ ORCIA**

| Phase | Appelant | Origine & Nature | Cible appelée / lue | Origine & Nature | Contrat ou artefact échangé |
| :---- | :---- | :---- | :---- | :---- | :---- |
| **Boot** | \_bmad/scripts/resolve\_config.py & resolve\_customization.py | BMAD \| DET | \_bmad/custom/\*.toml, rules.toml, bmod.toml, customize.toml | ORCIA \+ BMAD \| CFG | Configuration fusionnée injectée dans les prompts skills |
| **Boot** | scripts/agent\_check\_lib/guardrails\_config.py | ORCIA \| DET | \_bmad/custom/eng-guardrails.toml → \_bmad/config.toml | ORCIA \+ BMAD \| CFG | Seuils AD-17, diff\_excludes, barrel\_hub\_modules, tier1\_domain\_specs |
| **Phase 0** | Parent (bmad-build\*) | BMAD \| LLM | eng\_guardrails\_cli.py → preflight\_story\_scope.py, scout\_pack.py | Passerelle → ORCIA \| DET | Verdict périmètre \<= 15 fichiers \+ alerte plan \> 1 600 tokens ; .agent\_check/tmp/scout\_pack-\<story\_id\>.md |
| **Implémentation** | Parent (bmad-build\*) → bmad-dev-worker | BMAD \| LLM | agent\_search.py, agent\_check.py impact (impact.py) | ORCIA \| DET | Résultats bornés ; liste ciblée des tests impactés (AST \+ Alembic \+ Vitest) |
| **Portes & Fix** | Parent (bmad-build\*) | BMAD \| LLM | agent\_check.py gate & fixer-guard (gate\_runner.py, fixer\_guard.py, lint\_tests.py, receipts.py, bounce.py) | ORCIA \| DET | .agent\_check/gate\_verdict.json, .agent\_check/state/last\_failure.json, compteurs fixer-guard |
| **Escalade** | Parent (bmad-build\*) | BMAD \| LLM | bmad-fixer-worker (flash) ou bmad-architect-worker (pro) | BMAD \| LLM | Digest minimal d'échec ou diagnostic docs-only (docs/, \_bmad/) |
| **Revue T-D3** | Parent (bmad-build\*) | BMAD \| LLM | stage\_diff.py → lentilles flash (BMAD) \+ arch-orcia (pro, ORCIA) | ORCIA \| DET → BMAD & ORCIA \| LLM | Chemin absolu .agent\_check/tmp/diff-\<sha\>.diff ; findings dans \#\# Review Triage Log |
| **Clôture unifiée** | Parent (bmad-build\*) | BMAD \| LLM | agent\_check.py close-story (close\_story.py) | ORCIA \| DET | Exécution fail-closed des étapes 1–8 (full → pre-merge → budget → token-report → TLR → site:sync → check\_docs → site:check) |
| **Couplage inverse \#1** | scripts/lint\_agent\_governance.py (en pre-merge) | ORCIA \| DET | \_bmad/scripts/resolve\_config.py \--check & resolve\_customization.py \--check | BMAD \| DET | Validation structurelle des fichiers TOML \_bmad/custom/ |
| **Couplage inverse \#2** | scripts/agent\_token\_report.py (en close-story) | ORCIA \| DET | .agents/skills/bmad/assets/model-catalog.toml | BMAD \| CFG | Poids normalisés (router/quick/standard/deep \+ \*-xhigh → deep) \+ step\_index\_inversions → token\_report.json |
| **Clôture TLR** | scripts/generate\_story\_tlr.py & check\_implementation\_docs.py | ORCIA \| DET | \<plan\>, gate\_verdict.json, token\_report.json | ORCIA \| ART | TLR dédupliqué à 0 token \+ validation pre-merge & \#\#\# 3.4 (\>= 2026-12-11) |
| **Validation finale** | Opérateur humain | Humain | \_bmad/method/scripts/tickets.py | BMAD \| DET | Passage du statut built → done |

####

#### **Source Mermaid équivalente (pour export Markdown / rendu graphique)**

```
flowchart TD
    %% Classes : distinction Origine (BMAD vs ORCIA) et Nature (DET vs LLM vs CFG)
    classDef bmadLLM fill:#E8F0FE,stroke:#1A73E8,stroke-width:2px,color:#0D47A1
    classDef orciaLLM fill:#F3E8FD,stroke:#8E24AA,stroke-width:2px,color:#4A148C
    classDef bmadDET fill:#E6F4EA,stroke:#1E8E3E,stroke-width:2px,color:#137333
    classDef orciaDET fill:#FEF7E0,stroke:#F9AB00,stroke-width:2px,color:#B06000
    classDef bridgeDET fill:#E4F7FB,stroke:#00838F,stroke-width:2px,color:#004D40
    classDef cfgNode fill:#F1F3F4,stroke:#5F6368,stroke-dasharray: 4 3,color:#202124

    subgraph BMAD["Socle BMAD v7.2"]
        direction TB
        B_CFG["[BMAD | CFG]<br/>bmod.toml · customize.toml<br/>_bmad/config.toml · model-catalog.toml"]:::cfgNode
        B_RES["[BMAD | DET]<br/>resolve_config.py<br/>resolve_customization.py<br/>config_utils.py"]:::bmadDET
        B_PARENT["[BMAD | LLM]<br/>Parent Orchestrator<br/>(bmad-build / bmad-build-auto)"]:::bmadLLM
        B_SCOUT["[BMAD | LLM]<br/>bmad-scout (flash)"]:::bmadLLM
        B_DEV["[BMAD | LLM]<br/>bmad-dev-worker (flash)"]:::bmadLLM
        B_FIX["[BMAD | LLM]<br/>bmad-fixer-worker (flash)"]:::bmadLLM
        B_ARCH["[BMAD | LLM]<br/>bmad-architect-worker (pro, docs-only)"]:::bmadLLM
        B_REV["[BMAD | LLM]<br/>Lentilles flash :<br/>quick · edge-case-hunter<br/>verification-gap · intent-alignment"]:::bmadLLM
        B_TKT["[BMAD | DET]<br/>tickets.py (mark done)"]:::bmadDET
    end

    subgraph BRIDGE["Passerelle bmod-eng-guardrails"]
        BR_CLI["[BMAD↔ORCIA | DET]<br/>eng_guardrails_cli.py"]:::bridgeDET
    end

    subgraph ORCIA["Couche ORCIA (Custom & Guardrails 0-token)"]
        direction TB
        O_CFG["[ORCIA | CFG]<br/>_bmad/custom/*.toml · rules.toml<br/>eng-guardrails.toml · AGENTS.md<br/>GOVERNANCE-SSOT.md · ARCHITECTURE-SPINE.md"]:::cfgNode
        O_GCFG["[ORCIA | DET]<br/>guardrails_config.py"]:::orciaDET
        O_PRE["[ORCIA | DET]<br/>preflight_story_scope.py<br/>scout_pack.py"]:::orciaDET
        O_IMP["[ORCIA | DET]<br/>agent_check.py impact (impact.py)<br/>agent_search.py"]:::orciaDET
        O_GATE["[ORCIA | DET]<br/>agent_check.py gate & fixer-guard<br/>(gate_runner · bounded_exec · receipts · bounce<br/>lint_tests · check_agent_rules · lint_spine)"]:::orciaDET
        O_GOV["[ORCIA | DET]<br/>lint_agent_governance.py"]:::orciaDET
        O_DIFF["[ORCIA | DET]<br/>agent_check.py stage-diff<br/>(stage_diff.py -> .agent_check/tmp/)"]:::orciaDET
        O_ARCH["[ORCIA | LLM]<br/>Lentille arch-orcia (pro)"]:::orciaLLM
        O_CLOSE["[ORCIA | DET]<br/>agent_check.py close-story<br/>(close_story.py — steps 1..8 fail-closed)"]:::orciaDET
        O_FULL["[ORCIA | DET]<br/>agent_check.py full & budget<br/>(coverage_gate · tier1_risk · budgets)"]:::orciaDET
        O_TOK["[ORCIA | DET]<br/>agent_token_report.py<br/>(multi---conv · xhigh · inversions)"]:::orciaDET
        O_TLR["[ORCIA | DET]<br/>generate_story_tlr.py<br/>check_implementation_docs.py<br/>pnpm site:sync / site:check"]:::orciaDET
    end

    %% Résolution de configuration
    B_CFG -.-> B_RES
    O_CFG -.-> B_RES
    B_RES --> B_PARENT
    O_CFG -.-> O_GCFG
    B_CFG -.-> O_GCFG
    O_GCFG -.-> O_PRE & O_IMP & O_GATE & O_GOV & O_DIFF & O_FULL

    %% Phase 0 & Plan
    B_PARENT --> BR_CLI --> O_PRE
    B_PARENT -.->|si ambiguïté| B_SCOUT

    %% Implémentation
    B_PARENT -->|Checkpoint 1 Q-08| B_DEV
    B_DEV --> O_IMP

    %% Portes post-worker & réparation
    B_PARENT --> O_GATE
    O_GATE -->|FAIL + fixer-guard OK| B_FIX --> B_PARENT
    B_PARENT -->|R-ROUTE-03 design| B_ARCH

    %% Revue multi-lentilles
    B_PARENT --> O_DIFF
    O_DIFF -.-> B_REV & O_ARCH
    B_PARENT --> B_REV & O_ARCH

    %% Clôture on_complete & couplages croisés
    B_PARENT -->|on_complete close-story| O_CLOSE
    O_CLOSE --> O_FULL --> O_GATE --> O_GOV
    O_GOV -->|validation --check| B_RES
    O_CLOSE --> O_TOK --> O_TLR
    B_CFG -.->|model-catalog.toml| O_TOK
    O_GATE -.->|gate_verdict.json| O_TLR
    B_PARENT -.->|Validation humaine| B_TKT
```

##

## **2\. Gouvernance BMAD v7.2, altitudes fractales et précédence ORCIA**

###

### **2.1 Arbre fractal *Intent-Spec* et couplage par rayon d'impact**

Le travail est structuré par rayon d'impact (*blast radius*) sur trois altitudes quotidiennes (Story → Epic → Initiative) et une altitude optionnelle (Program) en cas de couplage inter-initiatives. Chaque niveau ne fige que les coutures (*seams*) entre ses enfants directs afin d'éviter le « waterfall IA » :

* **Altitude 0 — Program (program-\*)** : portefeuille d'initiatives couplées (prd-program, arch-enterprise, INIT-01..), sans cartes d'epics ni exigences granulaires.
* **Altitude 1 — Initiative (initiative-\*)** : colonne vertébrale fine (prd, ux-system, arch-spine) figeant les OKR-N (bandes Passable / Good / Excellent), les invariants binaires INV-N, les noms partagés et la matrice de capacités CAP-N ; les préfixes FR et REQ y sont interdits (forbid\_id\_prefixes: \[FR, REQ\]).
* **Altitude 2 — Epic (epic-\*)** : unité de livraison *large-boulder* raffinée juste à temps lors de l'*Epic Inception* (prd-epic, ux-epic, arch-epic \+ contract.yaml), introduisant les exigences atomiques EARS E0X-REQ-xx et les clauses de mesure (OKR-N).
* **Altitude 3 — Story (story-\*.md \+ story-\*-plan.md)** : tranche verticale vérifiable de bout en bout (clauses EARS atomiques, contraintes INV-N, chemins context: relatifs à la racine) exécutée via un plan local éphémère portant le status (draft → ready-for-dev → in-progress → in-review → built → done validé par l'humain).
* **Spécialistes isolés** : Sofia (bmad-agent-po) possède la source de vérité de l'arbre de tickets et ne charge jamais John, Sally ou Winston dans sa propre session ; chaque changement de discipline s'effectue dans une conversation fraîche.

###

### **2.2 Hiérarchie des couches de configuration et règles de fusion TOML**

Les personnalisations résident exclusivement sous \_bmad/custom/ sans jamais modifier les répertoires de skills installés ni \_bmad/config.toml (propriété de bmad setup).
**Précédence des personnalisations de skills (de la plus forte à la plus faible) :**

> 1. \_bmad/custom/\<skill\>.user.toml (personnel, gitignoré ; fallback lecture seule vers le checkout principal dans un worktree)
> 2. \_bmad/custom/rules.user.toml (règles transverses personnelles, gitignoré)
> 3. \_bmad/custom/\<skill\>.toml (équipe, commité)
> 4. \_bmad/custom/rules.toml (règles transverses équipe par glob match, commité)
> 5. \<skill\>/customize.toml (valeurs par défaut livrées)

**Précédence de la configuration centrale (de la plus forte à la plus faible) :**

> 1. \_bmad/custom/config.user.toml
> 2. \_bmad/custom/config.toml (dans ORCIA : standalone \= true, output\_folder \= "{project-root}/docs/implementation-artifacts/bmad")
> 3. \_bmad/config.toml (réponses initiales de setup)
> 4. \<module\>/bmod.toml \[bmod.config\_defaults\]

**Règles de fusion structurelle :** les scalaires sont écrasés par la couche supérieure ; les tables fusionnent récursivement clé par clé ; les tableaux de tables indexés par code ou id (ex. lentilles de revue, menus) remplacent l'entrée correspondante (une instruction \= "" désactive la lentille) et ajoutent les nouvelles ; les autres listes (persistent\_facts, activation\_steps\_\*, principles) s'concatènent de la couche basse vers la couche haute.

###

### **2.3 Clauses de précédence ORCIA sur le socle BMAD amont**

Cinq règles injectées via \_bmad/custom/rules.toml, bmad-build.toml, bmad-build-auto.toml et bmad-code-review.toml surchargent explicitement les instructions génériques BMAD v7.2 :

| Clause ORCIA | Comportement BMAD amont surchargé | Comportement imposé sur ORCIA |
| :---- | :---- | :---- |
| **Routage hiérarchisé des reviewers** | Tous les sous-agents de revue doivent tourner au même niveau de modèle que la session courante. | Respect strict des affectations Model="flash" et Model="pro" : seule la lentille arch-orcia utilise pro ; quick, edge-case-hunter, verification-gap et intent-alignment tournent sur flash. |
| **Staging de diff workspace-local** | Écriture du diff et des claims dans le répertoire /tmp/ système hors dépôt. | Staging obligatoire sous {project-root}/.agent\_check/tmp/ via scripts/agent\_check.py stage-diff \--base \<baseline\_revision\> pour garantir la lecture fiable par les sous-agents research sandboxés. |
| **Plafond de boucle de revue (Q-02)** | Arrêt après 5 itérations de boucle bad\_plan. | Arrêt immédiat (HALT \+ escalade) dès review\_loop\_iteration \> 2 sur une même cause racine ; les itérations 3 à 5 sont interdites. |
| **Hygiène outillage & code-intel (R-CORE-01, R-CORE-12, Q-07)** | Appels shell libres et recherche générique. | .venv/bin/\* obligatoire pour Python ; interdiction de rg et du chaînage && ; interdiction de GitNexus MCP au profit des scripts locaux 0-token (scout\_pack.py, agent\_check.py impact, agent\_search.py). |
| **Tours de portes isolés (*Isolated Gate Turns*)** | Lancement opportuniste de vérifications en parallèle d'éditions ou de sous-agents. | Toute commande déterministe de porte ou de clôture (agent\_check.py gate \--profile \<post-worker\|post-fixer\|pre-merge\>, static, close-story) s'exécute dans son propre tour isolé, jamais en parallèle avec invoke\_subagent, send\_message ou des éditions de fichiers. |

##

## **3\. Routage multi-modèles, plafonds opérationnels et stratégie KV-Cache (Q-08)**

###

### **3.1 Matrice des rôles, paliers de modèles et plafonds de tours**

| Rôle / Agent | Type d'invocation & Palier | Plafonds stricts | Périmètre et interdictions |
| :---- | :---- | :---- | :---- |
| **Parent Orchestrator** | Coordinateur | \<= 45 tours (rotation obligatoire au-delà) | Planification, dispatch, triage et clôture. Aucune édition directe sous apps/, packages/ ou tests/, ni boucle de debug (R-ROUTE-01, R-ROUTE-06). |
| **bmad-dev-worker** | TypeName="self", Model="flash" | \<= 50 tours, \<= 12 files/lot | Implémente uniquement le lot assigné et le \#\#\# AD-17 Test Delta scopé (R-ROUTE-02). Ne doit jamais invoquer bmad-build\* ni bmad-agent-dev. |
| **bmad-architect-worker** | TypeName="research", Model="pro" | \<= 20 tours | Mode **docs-only** (docs/ et \_bmad/ uniquement). Zéro édition de code/tests et zéro run\_command (R-ARCH-01). |
| **bmad-scout** | TypeName="research", Model="flash" | \<= 10 tours | Lecture seule ; invoqué uniquement après scripts/scout\_pack.py s'il subsiste une ambiguïté de graphe d'appel ou de prototype. |
| **bmad-fixer-worker** | TypeName="self", Model="flash" | 1 tentative ciblée / appel | Exécution **stateless et séquentielle** (1 seul actif à la fois) sur un digest minimal. Ne compte jamais ses propres retries. |
| **Reviewers (arch-orcia / autres)** | TypeName="research", Model="pro" (sole arch-orcia) / Model="flash" | \<= 20 tours (\<= 15 pour quick et intent-alignment) | Inspection seule sur diff filtré dans .agent\_check/tmp/. Retour compact uniquement. |

###

### **3.2 Discipline d'économie de contexte et de lecture**

* **Batching et anti-relecture** : les lectures indépendantes sont groupées dans un même tour ; aucune plage de fichier inchangé déjà en contexte ne doit être relue (duplicate\_read\_rate \< 5%).
* **Exclusions R-READ-02** : lecture intégrale proscrite sur les artefacts générés ou volumineux (packages/api-client/src/generated/, apps/web/dist/, openapi.json, pnpm-lock.yaml, uv.lock, epics.md, architecture.md, docs/testing-strategy.md, tech-lead-reports/README.md, capabilities.yaml) — suivie automatiquement par agent\_token\_report.py.
* **Recherche locale 0-token (Q-07)** : scripts/agent\_search.py applique .rgignore plus 24 motifs d'exclusion intégrés et plafonne la sortie (40 lignes par défaut, 80 max, 200 colonnes) ; tests/README.md (index généré par scripts/generate\_test\_fixture\_index.py) est consulté avant de fouiller tests/.
* **Exécution non-bloquante sans polling** : interdiction de sonder manage\_task en boucle ; usage de run\_command avec WaitMsBeforeAsync=10000 et NotificationTimeoutSeconds\>=120, et DEBUG\_PRINT\_LIMIT=1000 sur Vitest/RTL.

###

### **3.3 Rotation de session aux frontières de phase (Q-08)**

Le changement de modèle entre la phase de planification et la phase d'exécution réinitialise le cache KV à 0%. La règle Q-08 formalise donc quatre comportements stricts :

* **Hygiène d'écriture pré-stop au Checkpoint 1** : finaliser .agent\_check/story\_intent.md, .agent\_check/tmp/scout\_pack-\<story\_id\>.md et {plan\_file} **avant** l'arrêt au Checkpoint 1, et ne jamais réécrire d'artefacts de prompt gelés ou en lecture seule en milieu de vague afin de préserver le préfixe KV-cache.
* **Rotation au Checkpoint 1 (Approve and stop)** : pour toute story en route="full" ou multi-lots (W\_plan \> 3k tokens, N\_seuil \= 1), l'orchestrateur recommande explicitement **« Approve and stop »** (et non « Approve and continue ») afin de reprendre l'implémentation dans une conversation fraîche sans transporter l'historique de planification.
* **Préservation du cache chaud en exécution et partitionnement par vagues** : ne pas faire de rotation en milieu d'exécution pour une story \<= 25 tours afin de maximiser le cache\_hit\_rate (plafond absolu du coordinateur \<= 45 tours). Si une story dépasse \> 3 lots ou \> 25 fichiers, la découper en vagues séquentielles (\<= 6 fichiers/lot) et s'arrêter proprement à chaque frontière de vague après passage de gate \--profile post-worker pour reprendre dans une session fraîche.
* **Frontières de story et de vague** : ouvrir une conversation fraîche entre chaque story, entre vagues multi-lots et après un temps d'inactivité ; la continuité transite exclusivement par le disque (.agent\_check/story\_intent.md, .agent\_check/tmp/scout\_pack-\<story\_id\>.md, \<leaf-stem\>-plan.md, TLR).

##

## **4\. Cycle de vie complet d'une story**

Le flux unifie l'exécution interactive (bmad-build) et l'exécution non supervisée (bmad-build-auto), toutes deux configurées sur route \= "full" et review \= "quick" par défaut.

###

### **4.1 Phase 0 : Preflight, Scout AST et verrouillage d'intention**

> 1. **Preflight de périmètre et budget de plan (0 token)** : .venv/bin/python scripts/preflight\_story\_scope.py \--story \<story\_or\_plan\> vérifie que le nombre de fichiers impactés ne dépasse pas max\_story\_files \= 15 (sauf \--allow-oversize \--reason "...") et émet un avertissement WARN \[preflight\]: si le plan dépasse 1 600 tokens estimés (cible \<= 1 300 tokens).
> 2. **Scout AST local (0 token)** : .venv/bin/python scripts/scout\_pack.py \--story \<story\_path\> construit .agent\_check/tmp/scout\_pack-\<story\_id\>.md et identifie les modules appartenant à TIER1\_DOMAIN\_SPECS. Un sous-agent bmad-scout (flash, \<= 10 tours) n'est lancé qu'en cas d'ambiguïté résiduelle.
> 3. **Verrouillage d'intention & hygiène du plan** : l'orchestrateur rédige .agent\_check/story\_intent.md (\< 500 tokens, strictement lecture seule pour les workers), garde \<leaf-stem\>-plan.md compact (\<= 1 300 tokens) en liant .agent\_check/tmp/scout\_pack-\<story\_id\>.md par chemin plutôt qu'en collant l'inventaire de symboles inline, annote baseline\_revision: en frontmatter avec \# pragma: allowlist secret (anti-rebond detect-secrets), et vérifie la présence de \#\#\# AD-17 Test Delta dans la section \#\# Verification.

###

### **4.2 Planification, Checkpoint 1 et délégation d'implémentation**

> 1. **Planification (step-02-plan.md)** : production du plan cible (900–1300 tokens, alerte oversized au-delà de 1600\) contenant le bloc gelé (\<frozen-after-approval\> ou \<intent-contract\>), le Code Map, la matrice I/O & cas limites, les tâches et critères d'acceptation EARS, ainsi que la liste context: des contrats amont (DESIGN.md, EXPERIENCE.md, contract.yaml).
> 2. **Checkpoint 1** : en mode interactif (bmad-build), validation humaine puis rotation Approve and stop (Q-08). En mode autonome (bmad-build-auto), passage direct si le *Ready-for-Development Gate* réussit (ou arrêt sur Halt after planning. si un plan\_checkpoint est posé sur l'entrée).
> 3. **Implémentation (step-03-implement.md)** : enregistrement du baseline\_revision Git, puis dispatch synchrone d'un bmad-dev-worker (TypeName="self", Model="flash", contexte zéro) dont l'unique source de vérité est le plan et .agent\_check/story\_intent.md. Le worker utilise scripts/agent\_check.py impact \--files ... pour ses vérifications ciblées.

###

### **4.3 Portes post-worker, réparation séquentielle et revue**

> 1. **Porte déterministe post-worker (0 token)** : immédiatement au retour du worker, le parent exécute .venv/bin/python scripts/agent\_check.py gate \--profile post-worker (ruff-check, ruff-format, mypy \--strict ciblé, lint-tests, audits english-dev et no-manual-app-state, et site-check si route/capacité/spine touché).
> 2. **Réparation séquentielle** : en cas d'échec, le parent dispatche un bmad-fixer-worker (TypeName="self", Model="flash", stateless, 1 tentative/appel) suivi de gate \--profile post-fixer, sous les plafonds stricts max\_consecutive\_failures \= 2 et max\_fixer\_calls\_per\_story \= 3\.
> 3. **Revue multi-lentilles (step-04-review.md)** : staging du diff filtré dans .agent\_check/tmp/ via scripts/agent\_check.py stage-diff \--base \<baseline\_revision\>, lancement parallèle des lentilles actives selon la cadence T-D3, puis triage par le parent (high/medium/low/false/maybe-false → intent\_gap, bad\_plan, patch ou defer) et journalisation exhaustive dans \#\# Review Triage Log.

###

### **4.4 Séquence de clôture on\_complete (close-story 1–8 \+ Step 9 local)**

La clôture est protégée par deux garde-fous stricts appliqués en mode *fail-closed* : le **Completion Guard** (exécutée uniquement si le statut final est built ou done et le fichier plan existe sur disque ; court-circuitée sur tout HALT blocked/dropped) et le **Baseline Revision Guard** (interdiction de passer \--base-rev "" ou NO\_VCS à agent\_check.py).
L'orchestrateur exécute deux étapes séquentielles dans des tours isolés (jamais chaînées par &&) :

> 1. **Étapes 1–8 consolidées (100% déterministe, fail-closed)** : .venv/bin/python scripts/agent\_check.py close-story \--plan "{plan\_file}" \--story \<story\_id\> \--domain "\<Domain (feature\|fix\|chore)\>" \--conv \<plan\_uuid\>,\<exec\_uuid\> \--transcripts-dir "\${ORCIA\_TRANSCRIPTS\_DIR:-\$HOME/.gemini/antigravity/brain}" \[\--mutmut-results .agent\_check/tmp/mutmut-results-\<story\_id\>.json\]. Avant toute exécution, scripts/agent\_check\_lib/close\_story.py vérifie que status est built ou done et que baseline\_revision est non vide et différent de NO\_VCS (exit non nul, 0 effet de bord sinon), puis enchaîne séquentiellement :
>    * 1.1 agent\_check.py full \--base-rev \<baseline\_rev\> \--skip-docs-site — exécute tests/unit, tests/evals, tests/security, tests/contract et les tests PG18 impactés sous couverture parallèle, génère .agent\_check/coverage.xml, vérifie diff-cover \>= 80% et Tier-1, puis exécute Vitest complet.
>    * 1.2 agent\_check.py gate \--profile pre-merge \--base-rev \<baseline\_rev\> \--skip-docs-site — valide tous les garde-fous statiques (mypy full, lint-imports, lint-spine, rules-lint, governance-lint, fixture-index, openapi-check, vitest-openapi-mocks, coverage-gate, diff-cover) et écrit .agent\_check/gate\_verdict.json.
>    * 1.3 agent\_check.py budget — valide les budgets muraux bruts \--no-cov et le plafond \<= 1.0 s par test unitaire (séparé de l'étape 1.1 instrumentée).
>    * 1.4 scripts/agent\_token\_report.py — agrège les UUIDs \--conv répétés ou séparés par virgule (Plan \+ Exec Q-08 avec sous-agents dédupliqués) et écrit .agent\_check/token\_report.json (sans redirection shell \> pour éviter toute corruption si le dossier est absent).
>    * 1.5 scripts/generate\_story\_tlr.py \--sync-index — génère le *Tech Lead Report* à 0 token avec nom canonique dédupliqué via derive\_tlr\_filename (sans préfixe story- ni segments répétés) et met à jour son index.
>    * 1.6 pnpm site:sync — synchronise le manifeste web, le catalogue et l'index des capacités.
>    * 1.7 scripts/check\_implementation\_docs.py — vérifie la conformité structurelle du TLR et de son README.md, et impose pour les rapports actifs non exemptés (hors telemetry\_exempt: true) datés \>= 2026-12-11 un verdict profile=pre-merge et un tableau \#\#\# 3.4 de télémétrie tout en préservant les rapports historiques immuables \<= 2026-12-10 et archive-v6/.
>    * 1.8 pnpm site:check — contrôle l'intégrité du catalogue et des manifestes générés.
> 2. **Étape 9 — Commit de clôture sélectif & propreté Git** — si la story a été commitée en Step 5 / step-oneshot, indexe uniquement les artefacts de clôture (\<tlr\>, docs/implementation-artifacts/tech-lead-reports/README.md, apps/web/src/generated/orciaSiteManifest.ts, docs/site-catalog/index.html, docs/product/capabilities-index.md), vérifie git diff \--cached \--quiet (crée un commit local docs(tlr): ... si non vide, **sans jamais lancer git push**), puis vérifie que git status \--porcelain est vide. Si l'utilisateur a différé le commit de la story, conserve les artefacts générés sur disque sans commit de clôture.

La transition finale vers done reste exclusivement humaine via tickets.py mark \<container-dir\> \<ref\> done.

##

## **5\. Cadence de revue (T-D3), staging filtré et exigences qualité AD-17**

###

### **5.1 Cadence de revue T-D3 et matrice des lentilles**

* **Mode par défaut (quick)** : les stories standard exécutent la seule lentille quick (flash, \<= 15 turns) lors du build, complétée par un audit thorough de fin d'epic sur le lot complet (1..N-1 \+ diff final).
* **Règle d'élévation T-D3 (quick → thorough)** : bascule obligatoire dès qu'au moins une condition est vérifiée : risk \== "high" dans le plan, module TIER1\_DOMAIN\_SPECS signalé par scout\_pack.py, modification de frontières de sécurité / architecture spine / Consolidate/Delete, ou dernière story de l'epic.
* **Désactivation des lentilles redondantes ou inflationnistes** : blind-hunter (dans bmad-build\* et bmad-code-review) et adversarial (dans bmad-review) sont explicitement désactivées (instruction \= "") ; intent-alignment est désactivée dans bmad-build\* et conservée en flash dans bmad-code-review.


| Lentille | Skill(s) | Modèle | Plafond | Focus spécifique |
| :---- | :---- | :---- | :---- | :---- |
| quick | bmad-build\*, bmad-code-review | flash | \<= 15 tours | ACs/invariants non couverts, règles R-CORE-\*, bugs concrets. |
| arch-orcia | bmad-build\*, bmad-code-review | pro (seule lentille pro) | \<= 20 tours | DAG hexagonal (orcia\_kernel \<- orcia\_core \<- orcia\_connectors \<- orcia\_api/orcia\_worker), RBAC/tenant, SSRF/LLM, réversibilité SQL, Consolidate/Delete. |
| edge-case-hunter | bmad-build\*, bmad-code-review, bmad-review | flash | \<= 20 tours | Énumération exhaustive des branches, lifetime de handles, deletion check et claims check différé. |
| verification-gap | bmad-build\*, bmad-code-review, bmad-review | flash | \<= 20 tours | Trous sémantiques AC → tests et catalogue SQL Alembic (sans dupliquer lint\_tests.py). |
| intent-alignment | bmad-code-review (seul) | flash | \<= 15 tours | Alignement descriptif entre intention verbatim et surface réellement testée/modifiée. |

###

### **5.2 Staging filtré workspace-local (stage-diff)**

scripts/agent\_check.py stage-diff \--base \<sha\> génère un diff unifié filtré dans .agent\_check/tmp/diff-\<short\_sha\>.diff en incluant les fichiers non suivis pertinents et en excluant automatiquement .agent\_check/ ainsi que tous les motifs diff\_excludes de guardrails\_config.py (packages/api-client/src/generated/\*\*, packages/api-client/openapi.json, pnpm-lock.yaml, uv.lock, docs/site-catalog/\*\*, apps/web/dist/\*\*). Les lentilles ne reçoivent jamais le diff en texte brut dans leur prompt, uniquement son chemin absolu.

###

### **5.3 Cibles AD-17, couverture Tier-1 et cliquets (*ratchets*)**

| Exigence AD-17 | Cible / Seuil | Mécanisme de contrôle |
| :---- | :---- | :---- |
| **Couverture diff-cover exécutable** | \>= 80% sur les lignes Python modifiées | coverage run \--parallel-mode \--branch \+ combine \+ xml \+ diff-cover \--fail-under=80 (jamais pytest \--cov avec testcontainers). |
| **Couverture de branches Tier-1** | \>= 80.0% sur 4 domaines (auth\_iam, destructive\_isolation, core\_worker\_packs\_rag, llm\_safety) | scripts/agent\_check\_lib/tier1\_risk.py : 18 modules *Wave 1* stricts à \>= 80.0% ; 16 modules non encore durcis protégés par cliquets anti-régression (floor(live) \- 2.0pp, ex. assistant\_folders\_and\_sharing.py à 62.0% jusqu'à post-33.3). En pre-merge, évaluation \--touched-only. |
| **Score de mutation (mutmut)** | \>= 75% sur Tier-1 ; 0 nouveau survivant sur Consolidate/Delete | Exécuté depuis apps/api pour orcia\_api.\*, suivi du nettoyage de mutants/ et apps/api/mutants/. |
| **Budget & Mocks L1a (Unit)** | \< 100 ms cible, \<= 1.0 s dur ; \<= 5 mocks cible, \> 10 interdit ; suites brutes \<= 120 s (unit) et \<= 45 s (ESC) | scripts/agent\_check.py budget (JUnit XML \--no-cov, vérification des IDs obsolètes dans l'allowlist) \+ scripts/lint\_tests.py. Zéro create\_app()/app.openapi() par test. |
| **Intégration L2 (PG18)** | SharedIntegrationTopology obligatoire ; images épinglées (pgvector:pg18, redis:7.4.2-alpine, seaweedfs:4.17) | Conteneurs isolés uniquement si crash/kill/restart approuvé en TLR §1.2 ; tests Alembic vérifiant information\_schema / pg\_indexes / triggers. |
| **Anti-padding & Parité contrats** | 0 violation AST (lint\_tests.py) ; 0-diff OpenAPI \+ mocks Vitest | Interdiction de test\_story\_\*, \*\_cov.py, tests sans assertion, tests purement mockés, waitForTimeout, .only/.skip non tracés ; export\_openapi.py \--check \+ generate\_vitest\_openapi\_mocks.py \--check. |

##

## **6\. Contrôle des boucles, escalade (R-ROUTE-03) et hygiène documentaire**

###

### **6.1 Propriété des artefacts et plafonds de tentatives**

* **.agent\_check/story\_intent.md** appartient exclusivement au Parent Orchestrator (Phase 0, \< 500 tokens) et est **en lecture seule** pour bmad-dev-worker et bmad-fixer-worker.
* **Suivi déterministe des retries (`fixer-guard`)** : les plafonds max\_consecutive\_failures \= 2 (sur une même cause racine) et max\_fixer\_calls\_per\_story \= 3 sur l'ensemble des portes post-worker / post-fixer sont appliqués de manière déterministe via scripts/agent\_check.py fixer-guard \--story \<id\> \--check\|\--record-dispatch\|\--record-outcome (\--success\|\--failure) ; un code retour exit 2 (HALT\_OPERATOR\_REQUIRED) déclenche immédiatement un HALT avec escalade sans lancer de fixer.
* **Plafond de boucle de revue (Q-02)** : tout dépassement de review\_loop\_iteration \> 2 déclenche un HALT immédiat avec escalade.

###

### **6.2 Matrice d'escalade (R-ROUTE-03)**

* **Ambiguïté de design, de contrat ou de spécification** → routage vers bmad-architect-worker (TypeName="research", Model="pro") produisant un diagnostic **docs-only** sous docs/ (zéro édition de code, zéro run\_command).
* **Blocage d'exécution code, runtime ou environnement** → HALT vers l'opérateur humain ou le tour de planification parent avec un **diagnostic en 3 points** : (1) commande et erreur exacte, (2) cause racine identifiée, (3) tentatives effectuées et point de blocage.

###

### **6.3 Machine à états des retries, boucles et escalade (post-worker, bmad-fixer-worker, Q-02, R-ROUTE-03)**

Cette machine à états formalise l'ensemble des transitions déterministes pilotées par le **Parent Orchestrator** entre l'implémentation (bmad-dev-worker), les portes zero-trust (post-worker / post-fixer), la réparation séquentielle stateless (bmad-fixer-worker), la boucle de revue multi-lentilles (Q-02) et l'arbre d'escalade (R-ROUTE-03).

#### **Variables d'état et invariants (tenus exclusivement par le Parent Orchestrator)**

* **consecutive\_failures** (initialisé à 0\) et **fixer\_calls** (initialisé à 0\) : suivis de façon déterministe par scripts/agent\_check.py fixer-guard \--story \<id\> (plafonds stricts max\_consecutive\_failures \= 2 sur une même cause racine, remis à 0 dès qu'une porte passe ou à 1 si la cause change, et max\_fixer\_calls\_per\_story \= 3 sur la story). Le Parent exécute fixer-guard \--check avant chaque dispatch (exit 2 \= HALT\_OPERATOR\_REQUIRED), puis \--record-dispatch et \--record-outcome (\--success\|\--failure) après gate \--profile post-fixer. Le fixer est **stateless et séquentiel** (1 seul actif à la fois, 1 tentative/appel) et ne compte jamais ses propres retries.
* **review\_loop\_iteration** (initialisé à 0\) : compteur de boucles bad\_plan / intent\_gap issues de la revue ; plafond strict **Q-02** à \<= 2 (tout dépassement \> 2 déclenche un HALT \+ escalade immédiat ; les itérations 3 à 5 de BMAD amont sont interdites).
* **gate\_verdict.json** et **last\_failure.json** (.agent\_check/state/last\_failure.json) : verdict machine indépendant des déclarations du worker (signalant explicitement worker\_claim\_contradicted) et état alimentant la règle de rebond bounce.py (ONLY\_FAILED\_CHECK vs STAGE1\_STAGE2\_AND\_FAILED).
* **story\_intent.md** (.agent\_check/story\_intent.md, \< 500 tokens) : contrat d'intention gelé en **lecture seule** pour bmad-dev-worker et bmad-fixer-worker.
* **Completion Guard & Baseline Revision Guard** : close-story (étapes 1–8) et Step 9 ne s'exécutent que si le statut terminal atteint built (ou done), le fichier plan existe sur disque et baseline\_revision est non vide et différent de NO\_VCS ; tout HALT (blocked / dropped) ou precondition invalide court-circuite intégralement la clôture.

####

#### **Schéma complet de la machine à états**

```
                       ┌───────────────────────────────────────────┐
                       │  INIT_EXECUTION (status: in-progress)     │
                       │  consecutive_failures = 0                 │
                       │  fixer_calls = 0                          │
                       │  review_loop_iteration = 0                │
                       │  .agent_check/story_intent.md (RO worker) │
                       └─────────────────────┬─────────────────────┘
                                             │ dispatch (Model="flash", <= 50 tours, <= 12 fichiers/lot)
                                             ▼
                       ┌───────────────────────────────────────────┐
                       │  DEV_WORKER_RUN [BMAD | LLM]              │
                       │  bmad-dev-worker (contexte zéro)          │
                       │  + scripts/agent_check.py impact          │
                       └─────────────────────┬─────────────────────┘
                                             │ retour worker (déclarations non fiables / zero-trust)
                                             ▼
                       ┌───────────────────────────────────────────┐
                       │  GATE_POST_WORKER [ORCIA | DET] (0 token) │
                       │  agent_check.py gate --profile post-worker│
                       │  -> écrit .agent_check/gate_verdict.json  │
                       │     (+ flag worker_claim_contradicted)    │
                       └──────────┬───────────────────────┬────────┘
                                  │ PASS                  │ FAIL (écrit last_failure.json)
                                  │                       ▼
                                  │         ┌─────────────────────────────────────────────┐
                                  │         │  EVAL_FIX_BUDGET [ORCIA | DET]              │
                                  │         │  agent_check.py fixer-guard --story <id>    │
                                  │         │  --check (max_consec<=2, fixer_calls<3)     │
                                  │         │  + bounce.py (ONLY_FAILED / STAGE1+2+FAIL)  │
                                  │         └───────┬──────────────────────────┬──────────┘
                                  │                 │                          │
                                  │                 │ exit 0                   │ exit 2
                                  │                 │                          │ (HALT_OPERATOR_REQUIRED)
                                  │                 ▼                          │
                                  │   ┌───────────────────────────────────┐    │
                                  │   │  FIXER_RUN [BMAD | LLM]           │    │
                                  │   │  fixer-guard --record-dispatch    │    │
                                  │   │  bmad-fixer-worker (flash)        │    │
                                  │   │  stateless, séquentiel (1 actif), │    │
                                  │   │  1 tentative sur digest minimal   │    │
                                  │   └─────────────────┬─────────────────┘    │
                                  │                     │                      │
                                  │                     ▼                      │
                                  │   ┌───────────────────────────────────┐    │
                                  │   │  GATE_POST_FIXER [ORCIA | DET]    │    │
                                  │   │  gate --profile post-fixer (isolé)│    │
                                  │   │  + fixer-guard --record-outcome   │    │
                                  │   └────────┬────────────────┬─────────┘    │
                                  │            │ PASS           │ FAIL         │
                                  │            │ (reset         └──────↺───────┘ (retour EVAL_FIX_BUDGET)
                                  │            │  consecutive=0)               │
                                  ▼            ▼                               │
                       ┌───────────────────────────────────────────┐           │
                       │  IN_REVIEW : STAGE_DIFF & LENTILLES T-D3  │           │
                       │  1. [ORCIA|DET] stage-diff -> .agent_check│           │
                       │  2. [LLM] quick (flash) ou thorough       │           │
                       │     (+ edge-case, verif-gap, arch-orcia)  │           │
                       └─────────────────────┬─────────────────────┘           │
                                             │                                 │
                                             ▼                                 │
                       ┌───────────────────────────────────────────┐           │
                       │  TRIAGE_PARENT (## Review Triage Log)     │           │
                       │  high / medium / low / false / maybe-false│           │
                       └──┬──────────────┬────────────────────┬────┘           │
                          │              │                    │                │
         aucun bloquant   │        patch │           bad_plan │ / intent_gap   │
         (OK/defer/false) │       mineur │                    ▼                │
                          │              │      ┌──────────────────────────┐   │
                          │              │      │  EVAL_Q02 (Parent)       │   │
                          │              │      │  review_loop_iteration++ │   │
                          │              │      └────┬────────────────┬────┘   │
                          │              │           │                │        │
                          │              │     <= 2  │          > 2   │ (Q-02) │
                          │              │           ▼                │        │
                          │              │    Replanif / correction   │        │
                          │              │    (boucle -> DEV/FIXER)   │        │
                          │              └───────↺ (vers EVAL_FIX)    │        │
                          │                                           ▼        ▼
                          │                           ┌────────────────────────────────────┐
                          │                           │  ESCALADE_R_ROUTE_03 (triage cause)│
                          │                           └────────┬──────────────────┬────────┘
                          │                                    │                  │
                          │             ambiguïté design /     │                  │ blocage code /
                          │             contrat / spec         │                  │ runtime / env
                          │                                    ▼                  ▼
                          │                     ┌────────────────────────┐  ┌─────────────────────────┐
                          │                     │ ARCHITECT_DIAGNOSTIC   │  │ HALT_OPERATEUR          │
                          │                     │ bmad-architect-worker  │  │ status: blocked|dropped │
                          │                     │ (research, pro, <=20)  │  │ Completion Guard actif  │
                          │                     │ DOCS-ONLY (docs/,_bmad)│  │ (court-circuite 1..9)   │
                          │                     │ zéro code, zéro cmd    │  │                         │
                          │                     └───────────┬────────────┘  │ Diagnostic en 3 points :│
                          │                                 │               │ 1. commande + erreur    │
                          │                                 ▼               │ 2. cause racine         │
                          │                        Reprise plan parent      │ 3. tentatives + blocage │
                          │                        ou HALT opérateur        └─────────────────────────┘
                          ▼
┌──────────────────────────────────────────────────────────┐
│  ON_COMPLETE (status: built — Completion & Base Guards)  │
│  1. close-story (1..8 fail-closed) : full -> pre-merge   │
│     -> budget -> token-report -> TLR -> site:sync        │
│     -> check_docs -> site:check                          │
│  2. Step 9 : commit local sélectif + git status vide     │
└─────────────────────────────┬────────────────────────────┘
                              │ validation humaine exclusive :
                              │ _bmad/method/scripts/tickets.py mark <dir> <ref> done
                              ▼
                  ┌───────────────────────┐
                  │  DONE (état terminal) │
                  └───────────────────────┘
```

####

#### **Table des transitions, gardes et actions**

| État source | Événement / Garde | État cible | Action / Effet sur les compteurs |
| :---- | :---- | :---- | :---- |
| DEV\_WORKER\_RUN | Fin du lot bmad-dev-worker | GATE\_POST\_WORKER | Exécution systématique à 0 token (agent\_check.py gate \--profile post-worker). |
| GATE\_POST\_WORKER | passed \== true | IN\_REVIEW | consecutive\_failures \= 0 ; lancement stage-diff \+ lentilles T-D3. |
| GATE\_POST\_WORKER | passed \== false | EVAL\_FIX\_BUDGET | Écriture gate\_verdict.json (worker\_claim\_contradicted si applicable), last\_failure.json et contrôle agent\_check.py fixer-guard \--check. |
| EVAL\_FIX\_BUDGET | fixer-guard \--check \=\= exit 0 | FIXER\_RUN | Appel fixer-guard \--record-dispatch puis dispatch séquentiel d'un bmad-fixer-worker (flash, stateless, digest minimal). |
| EVAL\_FIX\_BUDGET | fixer-guard \--check \=\= exit 2 (HALT\_OPERATOR\_REQUIRED) | ESCALADE\_R\_ROUTE\_03 | Arrêt immédiat des tentatives automatiques (consecutive\_failures \> 2 ou fixer\_calls \>= 3). |
| GATE\_POST\_FIXER | passed \== true | IN\_REVIEW | fixer-guard \--record-outcome \--success (consecutive\_failures \= 0 ; conservation du cumul fixer\_calls). |
| GATE\_POST\_FIXER | passed \== false | EVAL\_FIX\_BUDGET | fixer-guard \--record-outcome \--failure (incrément ou réinitialisation à 1 si nouvelle cause) ; application bounce.py. |
| TRIAGE\_PARENT | Aucun finding bloquant (OK / defer / false) | ON\_COMPLETE | Passage au statut built ; exécution de close-story (1–8) puis Step 9 local. |
| TRIAGE\_PARENT | Finding patch ciblé | EVAL\_FIX\_BUDGET | Correction bornée dans le budget fixer\_calls restant puis re-vérification post-fixer. |
| TRIAGE\_PARENT | Finding bad\_plan ou intent\_gap | EVAL\_Q02 | review\_loop\_iteration \+= 1 (journalisé dans \#\# Review Triage Log). |
| EVAL\_Q02 | review\_loop\_iteration \<= 2 | DEV\_WORKER\_RUN / EVAL\_FIX\_BUDGET | Reprise ciblée après ajustement du plan ou de l'implémentation. |
| EVAL\_Q02 | review\_loop\_iteration \> 2 (Q-02) | ESCALADE\_R\_ROUTE\_03 | Plafond strict ORCIA (les itérations 3 à 5 de BMAD amont sont interdites). |
| ESCALADE\_R\_ROUTE\_03 | Ambiguïté de design, de contrat ou de spécification | ARCHITECT\_DIAGNOSTIC | Routage vers bmad-architect-worker (research, pro, \<= 20 tours, docs-only sous docs/ et \_bmad/). |
| ESCALADE\_R\_ROUTE\_03 | Blocage code, runtime ou environnement | HALT\_OPERATEUR | status \= blocked (ou dropped) ; Completion Guard saute on\_complete ; remise du diagnostic en 3 points. |
| ON\_COMPLETE | close-story (1–8) vert \+ Step 9 commit local \+ git status \--porcelain vide | DONE (après action humaine) | Commit local docs(tlr): ... sans git push ; passage built → done uniquement via tickets.py. |

####

#### **Source Mermaid équivalente (stateDiagram-v2)**

```
stateDiagram-v2
    [*] --> DEV_WORKER_RUN : Phase 0 OK + story_intent.md (RO)

    DEV_WORKER_RUN --> GATE_POST_WORKER : Fin lot bmad-dev-worker (flash)

    GATE_POST_WORKER --> IN_REVIEW : PASS (consecutive = 0)
    GATE_POST_WORKER --> EVAL_FIX_BUDGET : FAIL (gate_verdict.json + last_failure.json)

    state EVAL_FIX_BUDGET <<choice>>
    EVAL_FIX_BUDGET --> FIXER_RUN : fixer-guard --check == 0 (consecutive <= 2 && fixer_calls < 3)
    EVAL_FIX_BUDGET --> ESCALADE_R_ROUTE_03 : fixer-guard --check == 2 (HALT_OPERATOR_REQUIRED)

    FIXER_RUN --> GATE_POST_FIXER : fixer-guard --record-dispatch + bmad-fixer-worker (flash, 1 tentative)

    GATE_POST_FIXER --> IN_REVIEW : PASS (fixer-guard --record-outcome --success)
    GATE_POST_FIXER --> EVAL_FIX_BUDGET : FAIL (fixer-guard --record-outcome --failure + bounce.py)

    IN_REVIEW --> TRIAGE_PARENT : stage-diff + lentilles T-D3

    state TRIAGE_PARENT <<choice>>
    TRIAGE_PARENT --> ON_COMPLETE : Aucun bloquant (OK / defer / false)
    TRIAGE_PARENT --> EVAL_FIX_BUDGET : patch mineur
    TRIAGE_PARENT --> EVAL_Q02 : bad_plan / intent_gap (review_loop++)

    state EVAL_Q02 <<choice>>
    EVAL_Q02 --> DEV_WORKER_RUN : review_loop <= 2
    EVAL_Q02 --> ESCALADE_R_ROUTE_03 : review_loop > 2 (plafond Q-02)

    state ESCALADE_R_ROUTE_03 <<choice>>
    ESCALADE_R_ROUTE_03 --> ARCHITECT_DIAGNOSTIC : Ambiguite design / contrat / spec
    ESCALADE_R_ROUTE_03 --> HALT_OPERATEUR : Blocage code / runtime / env

    ARCHITECT_DIAGNOSTIC --> DEV_WORKER_RUN : Diagnostic pro docs-only valide -> reprise
    ARCHITECT_DIAGNOSTIC --> HALT_OPERATEUR : Arbitrage humain requis

    HALT_OPERATEUR --> [*] : status blocked|dropped (on_complete court-circuite + diagnostic 3 pts)

    ON_COMPLETE --> BUILT : close-story (1..8 fail-closed) + Step 9 commit local (sans git push)
    BUILT --> DONE : Humain -> tickets.py mark done
    DONE --> [*]
```

###

### **6.4 Budgets d'attention et garde-fous anti-dérive**

Deux linters dédiés exécutés dès Stage 1 et en pre-merge empêchent la dégradation silencieuse des instructions :

* **scripts/check\_agent\_rules.py** : vérifie que AGENTS.md reste \<= 4 096 B, que le volume cumulé unique des règles *always-on* (AGENTS.md, CLAUDE.md, GEMINI.md, .agents/rules/\*.md après expansion récursive des @\[...\] et détection de cycles) reste \<= 20 480 B (marge de sécurité sous le plafond de troncature Antigravity de 24 000 B), qu'aucun marqueur \<truncated n'apparaît, et que chaque identifiant \[R-\<GROUP\>-\<NN\>\] est globalement unique entre règles *always-on* et playbooks.
* **scripts/lint\_agent\_governance.py** : bloque toute réapparition de jetons v6 retirés (verifier.md, orchestrator.md, .agents/bmad-custom, \[\[workflow.review\_layers\]\]), contrôle l'absence de dérive numérique des seuils diff-cover et Tier-1 dans les docs/CI/scripts par rapport à guardrails\_config.py, et exécute resolve\_config.py \--check et resolve\_customization.py \--check sur tous les fichiers équipe de \_bmad/custom/.
* **scripts/lint\_spine.py** : vérifie mécaniquement ARCHITECTURE-SPINE.md (zéro TBD/TODO/similar to AD-n, monotonicité et unicité des AD-n, champs obligatoires Binds/Prevents/Rule, épinglage des versions dans \#\# Stack).

##

## **7\. Chaîne d'outillage déterministe (agent\_check.py) et télémétrie de coût**

###

### **7.1 Exécution bornée, reçus SHA-256 et règle de rebond (*bounce rule*)**

* **Exécution bornée (bounded\_exec.py)** : chaque sous-processus tourne dans une session dédiée (start\_new\_session=True) avec timeout\_s=300 et grâce SIGTERM \-\> SIGKILL de 10 s. La sortie brute est déchargée dans .agent\_check/logs/, le bruit répétitif (warnings React act(...), localStorage, bannières) est filtré, et stdout est borné à \<= 80 lignes × \<= 200 colonnes avec en pied STATUS et LOG:.
* **Reçus déterministes (receipts.py)** : le digest SHA-256 du worktree intègre l'index Git (git ls-files \--stage), le contenu des fichiers modifiés/non suivis, les distributions .venv, pnpm-lock.yaml, les versions Python/Node, le hash des variables ORCIA\_\* (jamais stockées en clair), PYTHONPATH et le code source des scripts scripts/. Les étapes skippables (static, full-unit, full-pg18, full-vitest, full-diff-cover) retournent SKIP en une ligne si un reçu valide existe.
* **Règle de rebond (bounce.py)** : si le dernier échec enregistré (.agent\_check/state/last\_failure.json) concerne un état où aucun fichier non-docs n'a changé, la relance n'exécute que le contrôle en échec (ONLY\_FAILED\_CHECK, voire uniquement les fichiers de test fautifs résolus depuis JUnit XML) ; si du code a été modifié, elle enchaîne Stage 1 (static) \+ Stage 2 (impact) \+ le contrôle initialement fautif (STAGE1\_STAGE2\_AND\_FAILED).

###

### **7.2 Sélection d'impact statique AST et sharding Playwright fail-closed**

* **Sélection d'impact (impact.py)** : construit le graphe d'imports inverses AST Python, filtre les hubs *barrel* (barrel\_hub\_modules) pour éviter l'explosion combinatoire tout en déclenchant des *smoke tests* dédiés si un hub de composition est touché, propage les préfixes de routeurs FastAPI, mappe infra/migrations/ sur les tests Alembic PG18, inclut les 5 audits permanents (DEFAULT\_ALWAYS\_RUN\_AUDITS) et résout les paquets Vitest impactés (vitest related).
* **Sharding Playwright (playwright\_shards.py)** : exécute les specs E2E sur N shards isolés (ports web/API et fichiers d'état dédiés par shard, \--retries=0, \--reporter=json) et échoue en mode *fail-closed* si un shard échoue, expire, produit un JSON malformé ou laisse des specs attendues non exécutées (missing\_specs).

###

### **7.3 Modèle de coût pondéré et audit de transcripts (agent\_token\_report.py)**

Outil strictement dev-only (jamais en CI), scripts/agent\_token\_report.py agrège les transcripts JSONL d'une ou plusieurs conversations racines et de leurs sous-agents (sender=\<parent\_uuid\>), puis calcule le coût pondéré normalisé (1.0 \= 1 token d'entrée frais sur un modèle quick) en s'appuyant sur le catalogue BMAD .agents/skills/bmad/assets/model-catalog.toml :

* **Agrégation multi-sessions Q-08** : l'option \--conv accepte des UUIDs répétés ou séparés par des virgules (\--conv \<plan\_uuid\>,\<exec\_uuid\>, également relayée par close-story) afin de cumuler les sessions Plan et Exec en dédupliquant les sous-agents partagés.
* **Élévation dynamique des paliers \*-xhigh** : scripts/agent\_check\_lib/model\_catalog.py (classify\_catalog\_model) classe automatiquement tout modèle à suffixe xhigh (ex. gemini-4-hydrogen-tiered-xhigh) au palier deep (3.0×) sans modifier le fichier amont .agents/skills/bmad/assets/model-catalog.toml (parité 1:1 préservée avec FALLBACK\_MODEL\_CATALOG).
* **Détection de *split-brain* (step\_index\_inversions)** : scripts/agent\_check\_lib/token\_parser.py comptabilise les transitions non monotones de step\_index (step\_index\_inversions) ; les rapports JSON et Markdown exposent le compteur par conversation et au global, avec une bannière > WARNING: Split-brain transcript detected dès qu'une inversion est détectée.

| Paramètre de coût / Palier | Poids par défaut | Notes |
| :---- | :---- | :---- |
| Token d'entrée frais (fresh\_input) | 1.00× | Base de normalisation |
| Token d'entrée en cache (cached\_input) | 0.10× | Mesure directe du gain Q-08 |
| Token de sortie (output) | 4.00× | Pondération de génération |
| Palier router | 0.5× | Ex. gemini-decision, jev |
| Palier quick (alias flash) | 1.0× | Ex. gemini-flash, claude-haiku, gpt-mini |
| Palier standard | 1.5× | Ex. claude-sonnet, claude-opus, gemini-neon |
| Palier deep (alias pro) | 3.0× | Ex. gemini-pro, gemini-carbon, claude-fable, gpt-astra \+ modèles \*-xhigh |
| Modèle non reconnu (unknown) | 1.0× | Signalé explicitement dans unrecognized\_models |

##

## **8\. Topologie Git, worktrees et isolation de l'outillage**

En BMAD v7.2, \_bmad/ est suivi dans Git et n'est jamais lié symboliquement en bloc. Dans un worktree Git lié :

* Les scripts BMAD (config\_utils.py, tickets.py) résolvent automatiquement la racine \_bmad/ via .git → gitdir → commondir, et lisent en fallback (lecture seule) les fichiers personnels \*.user.toml du checkout principal s'ils sont absents du worktree.
* scripts/init\_worktree.sh configure idempotemment un répertoire .venv proxy contenant des shims exécutables (python, pytest, alembic, lint-imports, coverage, diff-cover, uvicorn, dramatiq, mutmut, mypy) qui préfixent dynamiquement le PYTHONPATH vers les sources du **worktree courant** (et non du checkout principal), tout en liant .secrets.baseline et les éventuels \_bmad/custom/\*.user.toml sans jamais muter le checkout principal.

#

# **Partie II — Guide multi-projets bmod-eng-guardrails**

##

## **1\. Architecture actuelle et périmètre exact de bmod-eng-guardrails**

bmod-eng-guardrails (version 7.2.0, code module eng-guardrails) est un module BMAD v7.2 situé dans .agents/skills/bmod-eng-guardrails/ qui expose les garde-fous déterministes zéro-token via un adaptateur CLI léger (scripts/eng\_guardrails\_cli.py, copié dans \_bmad/eng-guardrails/scripts/eng\_guardrails\_cli.py par bmad setup).
**État réel de portabilité (important)** : tel que livré aujourd'hui, bmod-eng-guardrails est explicitement un **adaptateur interne ORCIA** (update\_source \= "file:./.agents/skills", skills \= \[\], dépendance bmad-build \>= 7.0.0) qui dispatche ses commandes vers les scripts locaux du dépôt hôte sous scripts/. Il sépare déjà proprement :

> 1. **La couche de configuration et d'interface** (portable, pilotée par TOML via bmod.toml, \_bmad/custom/eng-guardrails.toml et guardrails\_config.py).
> 2. **La couche d'implémentation des vérifications** (actuellement couplée aux scripts Python présents dans scripts/ d'ORCIA).

###

###

### **Structure du module**

`.agents/skills/bmod-eng-guardrails/`
`├── bmod.toml                         # Métadonnées module, defaults & config_questions`
`├── customize.toml                    # Surface [workflow] (config_file, hooks, persistent_facts)`
`├── SKILL.md                          # Enregistrement requis (non invocable directement)`
`├── README.md                         # Contrat de portée et sous-commandes`
`├── help/routing.toml                 # Routage BMAD Help vers bmad-build / eng_guardrails_cli.py`
`├── assets/eng-guardrails.example.toml# Modèle de configuration projet`
`└── scripts/eng_guardrails_cli.py     # Adaptateur CLI (11 sous-commandes)`

## **2\. Contrat CLI et résolution de configuration**

###

### **2.1 Les 11 sous-commandes de eng\_guardrails\_cli.py**

L'adaptateur résout automatiquement la racine du dépôt (.git ou scripts/agent\_check.py), sélectionne .venv/bin/python si présent (sinon sys.executable), injecte la racine dans PYTHONPATH, et relaie intégralement les arguments après la sous-commande (exit 2 explicite si le script cible est absent du dépôt hôte).

| Sous-commande | Script cible dans le dépôt hôte | Usage dans le cycle de vie |
| :---- | :---- | :---- |
| preflight | scripts/preflight\_story\_scope.py | Phase 0 — contrôle max\_story\_files et budget tokens plan (\> 1 600 avertissement / \<= 1 300 cible) |
| scout | scripts/scout\_pack.py | Phase 0 — génération du pack AST et détection Tier-1 |
| gate | scripts/agent\_check.py gate | Step 3 (post-worker, post-fixer) et clôture (pre-merge) |
| lint-tests | scripts/lint\_tests.py | Stage 1 & gate — anti-padding AST, noms, mocks, Playwright |
| lint-rules | scripts/check\_agent\_rules.py | Stage 1 & pre-merge — budgets AGENTS.md / always-on et IDs |
| lint-governance | scripts/lint\_agent\_governance.py | Stage 1 & pre-merge — dérive de seuils, v6, TOML BMAD v7.2 |
| lint-spine | scripts/lint\_spine.py | Stage 1 & pre-merge — intégrité mécanique ARCHITECTURE-SPINE.md |
| budget | scripts/agent\_check.py budget | Clôture — budgets muraux \--no-cov et \<= 1.0 s / test |
| stage-diff | scripts/agent\_check.py stage-diff | Step 4 — staging du diff filtré sous .agent\_check/tmp/ |
| token-report | scripts/agent\_token\_report.py | Clôture — télémétrie JSON/Markdown et coût pondéré |
| generate-tlr | scripts/generate\_story\_tlr.py | Clôture — génération du *Tech Lead Report* à 0 token |

Vérification rapide de l'adaptateur :

.venv/bin/python \_bmad/eng-guardrails/scripts/eng\_guardrails\_cli.py \--list

### **2.2 Chaîne de résolution de configuration (guardrails\_config.py)**

scripts/agent\_check\_lib/guardrails\_config.py résout les seuils et sélecteurs selon 5 niveaux (le premier défini l'emporte) :

> 1. Fichier explicite \--config \<chemin.toml\> (clé racine ou table \[eng-guardrails\] / \[guardrails\] / \[modules.eng-guardrails\])
> 2. \_bmad/custom/eng-guardrails.toml (fichier dédié équipe, recommandé)
> 3. \_bmad/custom/config.toml → table \[modules.eng-guardrails\]
> 4. \_bmad/config.toml → table \[modules.eng-guardrails\] (alimenté par bmad setup depuis config\_defaults et config\_questions)
> 5. Constantes par défaut de guardrails\_config.py (valeurs ORCIA)

*Normalisation d'alias* : les clés unit\_test\_budget\_s (canonique bmod.toml) et max\_unit\_test\_s (legacy interne) sont normalisées couche par couche afin qu'une couche supérieure écrase proprement la couche inférieure sans masquage involontaire.

##

## **3\. Catalogue des paramètres et adaptation par stack**

###

### **3.1 Référence complète des paramètres**

| Clé TOML | Source bmod.toml | Défaut | Consommateurs directs |
| :---- | :---- | :---- | :---- |
| stack | config\_questions (team) | "python-ts" | Routage de stack / métadonnée projet |
| diff\_cover\_min | config\_questions (team) | 80 | coverage\_gate.py, gate\_runner.py, stages.py, lint\_agent\_governance.py |
| tier1\_branch\_min | config\_defaults | 80.0 | coverage\_gate.py, tier1\_risk.py, lint\_agent\_governance.py |
| max\_story\_files | config\_questions (team) | 15 | preflight\_story\_scope.py |
| unit\_test\_budget\_s | config\_questions (team) | 1.0 | budgets.py (prioritaire sur scripts/test\_budgets.json si défini) |
| max\_mocks\_per\_test | config\_defaults | 10 | lint\_tests.py / anti\_padding.py |
| max\_agents\_bytes | config\_defaults | 4096 | check\_agent\_rules.py, lint\_agent\_governance.py |
| max\_always\_on\_bytes | config\_defaults | 20480 | check\_agent\_rules.py, lint\_agent\_governance.py |
| diff\_excludes | Optionnel (eng-guardrails.toml) | 6 globs ORCIA | stage\_diff.py, ai\_lint.py |
| barrel\_hub\_modules | Optionnel (eng-guardrails.toml) | 13 hubs ORCIA | impact.py |
| \[tier1\_domain\_specs\] | Optionnel (eng-guardrails.toml) | 4 domaines ORCIA | tier1\_risk.py, coverage\_gate.py, scout\_pack.py |

###

### **3.2 Profils cibles recommandés par stack (\_bmad/custom/eng-guardrails.toml)**

Le champ stack de bmod.toml prévoit explicitement les profils python-ts, ts-react, java-quarkus et go. Voici comment adapter \_bmad/custom/eng-guardrails.toml sur un autre dépôt :

#### **Profil A — Monorepo python-ts (type ORCIA, opérationnel immédiatement)**

Ini, TOML
stack \= "python-ts"
diff\_cover\_min \= 80
tier1\_branch\_min \= 80.0
max\_story\_files \= 15
unit\_test\_budget\_s \= 1.0
max\_mocks\_per\_test \= 10
max\_agents\_bytes \= 4096
max\_always\_on\_bytes \= 20480
diff\_excludes \= \[
  "packages/api-client/src/generated/\*\*",
  "packages/api-client/openapi.json",
  "pnpm-lock.yaml",
  "uv.lock",
\]
barrel\_hub\_modules \= \["my\_app", "my\_app.api", "my\_app.core"\]

\[tier1\_domain\_specs\]
auth\_iam \= \["my\_app/auth/", "my\_app/rbac/"\]
billing\_tx \= \["my\_app/billing/ledger.py"\]

#### **Profil B — Frontend / BFF ts-react**

* **Réutilisable directement (agnostique du langage)** : check\_agent\_rules.py, lint\_agent\_governance.py, lint\_spine.py, stage\_diff.py, agent\_search.py, agent\_token\_report.py, generate\_story\_tlr.py, playwright\_shards.py.
* **À adapter dans le dépôt hôte** : diff\_excludes (dist/\*\*, coverage/\*\*, pnpm-lock.yaml, \*.gen.ts), barrel\_hub\_modules \= \[\], remplacement des étapes pytest/mypy/ruff du gate\_runner.py par eslint, tsc \--noEmit, vitest \--coverage (format Cobertura XML compatible avec diff-cover et tier1\_risk.py).

#### **Profil C — Backend java-quarkus (ex. microservices / Keycloak) ou go**

* **Réutilisable directement** : toute la gouvernance BMAD (rules.toml, bmad-build\*.toml, bmad-code-review.toml), les budgets d'attention (check\_agent\_rules.py), le contrôle de dérive (lint\_agent\_governance.py), lint\_spine.py, stage-diff, token-report et generate-tlr.
* **À brancher côté gate\_runner.py / coverage\_gate.py** :
  * **Java/Quarkus** : diff\_excludes \= \["target/\*\*", "\*\*/generated-sources/\*\*"\], export couverture JaCoCo converti ou lu en Cobertura XML pour alimenter diff-cover / tier1\_domain\_specs ("src/main/java/.../security/"), mvn test / spotless:check / archunit en remplacement de ruff / mypy / lint-imports.
  * **Go** : diff\_excludes \= \["vendor/\*\*", "\*\*/\*.pb.go", "go.sum"\], golangci-lint, go test \-race \-coverprofile=... converti en Cobertura (gocover-cobertura) pour réutiliser diff-cover et les domaines tier1\_domain\_specs.

##

## **4\. Guide de déploiement dans un nouveau projet**

###

### **4.1 Installation dans un dépôt unique (*monorepo*)**

> 1. **Installer les modules BMAD v7.2** (core-tools, method) et copier .agents/skills/bmod-eng-guardrails/ dans le dépôt cible (ou pointer update\_source vers un dépôt Git interne dédié).
> 2. **Exécuter bmad setup** : le setup installe \_bmad/scripts/, copie eng\_guardrails\_cli.py dans \_bmad/eng-guardrails/scripts/, pose les 4 questions (stack, diff\_cover\_min, max\_story\_files, unit\_test\_budget\_s) et initialise \_bmad/config.toml.
> 3. **Activer l'isolation si nécessaire** : dans \_bmad/custom/config.toml, fixer standalone \= true si le dépôt ne doit pas hériter d'un \_bmad/ parent, et définir output\_folder.
> 4. **Créer \_bmad/custom/eng-guardrails.toml** à partir de .agents/skills/bmod-eng-guardrails/assets/eng-guardrails.example.toml en remplaçant diff\_excludes, barrel\_hub\_modules et \[tier1\_domain\_specs\] par ceux du projet.
> 5. **Déployer les surcharges de gouvernance** sous \_bmad/custom/ (rules.toml, bmad-build.toml, bmad-build-auto.toml, bmad-code-review.toml, bmad-review.toml) et créer docs/agent-playbooks/GOVERNANCE-SSOT.md \+ un AGENTS.md \<= 4 096 B via bmad-project-context.
> 6. **Valider les schémas TOML** avant le premier commit :
>    Bash
>    uv run \_bmad/scripts/resolve\_config.py \--project-root . \--root .agents/skills \--check
>    uv run \_bmad/scripts/resolve\_customization.py \--project-root . \--skill .agents/skills/bmad-build \--check
>    .venv/bin/python \_bmad/eng-guardrails/scripts/eng\_guardrails\_cli.py lint-rules
>    .venv/bin/python \_bmad/eng-guardrails/scripts/eng\_guardrails\_cli.py lint-governance

### **4.2 Topologies multi-dépôts (*polyrepo*) et worktrees**

BMAD v7.2 gère nativement trois layouts multi-dépôts :

| Topologie | Emplacement de \_bmad/ | Comportement d'héritage | Point d'attention bmod-eng-guardrails |
| :---- | :---- | :---- | :---- |
| **Polyrepo à parent commun** | Dossier parent au-dessus des dépôts frères | Chaque dépôt hérite des règles équipe (rules.toml, config.toml) et peut superposer son propre \_bmad/custom/eng-guardrails.toml. | Les seuils globaux (ex. diff\_cover\_min, max\_agents\_bytes) se placent au parent ; les sélecteurs (diff\_excludes, tier1\_domain\_specs, barrel\_hub\_modules) restent par dépôt. |
| **Polyrepo dispersé** | Dossier workspace dédié \+ git config bmad.workspace \<chemin\> dans chaque repo | Résolution automatique via le config Git commun sans dupliquer les règles transverses. | Installer les skills globalement ou par dépôt pour les harnais qui arrêtent la découverte à .git (ex. Antigravity). |
| **Worktrees parallèles** | \_bmad/ suivi dans Git ; commondir résout le checkout principal | Fallback lecture seule sur \*.user.toml du checkout principal ; jamais de symlink global sur \_bmad/. | Lancer un équivalent de scripts/init\_worktree.sh par worktree pour isoler le PYTHONPATH et les shims .venv. |

##

## **5\. Limites actuelles de portabilité et feuille de route de découplage**

Pour passer de l'**adaptateur interne ORCIA** actuel à un **module BMOD autonome distribuable** sur l'ensemble des projets d'une organisation, cinq couplages explicites présents dans le code actuel doivent être levés :

| Couplage actuel constaté | Localisation | Action de découplage recommandée |
| :---- | :---- | :---- |
| **Dispatch vers scripts/ du dépôt hôte** | eng\_guardrails\_cli.py (SUBCOMMAND\_SCRIPTS pointe vers scripts/\*.py) | Empaqueter les scripts agnostiques (guardrails\_config.py, bounded\_exec.py, stage\_diff.py, check\_agent\_rules.py, lint\_spine.py, token\_parser.py, agent\_token\_report.py, tlr\_generator\_lib) dans un package Python versionné (orcia-eng-guardrails ou bmod-eng-guardrails/scripts/), et ne garder dans le dépôt hôte que le plugin de stack. |
| **Defaults et modules ORCIA en dur** | tier1\_risk.py (TIER1\_WAVE1\_HARDENED\_MODULES, TIER1\_MODULE\_RATCHET\_FLOORS), static\_gates.py (TS\_PACKAGE\_FILTERS, orcia-\*), gate\_runner.py (\_FULL\_MYPY\_PKGS, audits tests/unit/test\_\*), impact.py (DEFAULT\_ALWAYS\_RUN\_AUDITS, \_LIFESPAN\_HUB\_MODULES) | Déplacer les listes de packages, d'audits obligatoires, de modules durcis et de cliquets dans \_bmad/custom/eng-guardrails.toml (ou scripts/ratchets.toml) avec des valeurs par défaut vides hors ORCIA. |
| **Commandes gate spécifiques Python/TS** | gate\_runner.py (ruff, mypy, lint-imports, pnpm site:check) | Introduire une table \[\[gate.profiles.\<name\>\]\] déclarative dans eng-guardrails.toml (ou des adaptateurs par stack: python-ts, ts-react, java-quarkus, go) tout en conservant le contrat JSON unique gate\_verdict.json. |
| **Chemins de playbooks et spine codés en dur** | rules.toml, bmad-code-review.toml, gate\_contracts.py (docs/architecture/ARCHITECTURE-SPINE.md, docs/agent-playbooks/layers/\*.md) | Paramétrer spine\_workspace, governance\_ssot et layer\_playbooks dans \[modules.eng-guardrails\] afin de supprimer toute référence au slug ORCIA. |
| **Source locale file:./.agents/skills** | bmod-eng-guardrails/bmod.toml | Publier le module sur un dépôt Git interne (github:\<org\>/bmod-eng-guardrails/skills) avec stamp\_release.py et validate\_manifests.py en CI pour bénéficier de bmad status et npx skills update. |

> **Note d'évolution CLI** : `eng_guardrails_cli.py` expose actuellement 11 sous-commandes ; les commandes ORCIA locales `close-story` et `fixer-guard` (portées aujourd'hui directement par `scripts/agent_check.py`) constituent des candidates naturelles pour une exposition future dans le CLI BMOD lors de la phase de découplage.

##

## **6\. Checklist d'adoption multi-projets**

Avant d'activer la stratégie agentique hybride en production sur un nouveau projet, vérifier les 7 points suivants :

* \[ \] bmad status retourne current: true avec core-tools, method et eng-guardrails à versions alignées.
* \[ \] resolve\_config.py \--check et resolve\_customization.py \--check retournent ok: true et 0 erreur sur tous les skills ciblés par rules.toml.
* \[ \] \_bmad/custom/eng-guardrails.toml définit explicitement stack, diff\_cover\_min, tier1\_branch\_min, max\_story\_files, unit\_test\_budget\_s, diff\_excludes et \[tier1\_domain\_specs\].
* \[ \] eng\_guardrails\_cli.py lint-rules confirme AGENTS.md \<= 4 096 B, total always-on \<= 20 480 B et zéro doublon d'identifiant \[R-\*-NN\].
* \[ \] eng\_guardrails\_cli.py lint-governance confirme zéro dérive de seuil entre GOVERNANCE-SSOT.md, la CI et eng-guardrails.toml.
* \[ \] eng\_guardrails\_cli.py stage-diff \--base HEAD\~1 produit un diff filtré propre sous .agent\_check/tmp/ excluant les fichiers générés et lockfiles.
* \[ \] Un cycle complet bmad-build sur une story pilote produit un .agent\_check/gate\_verdict.json valide (passed: true), un .agent\_check/token\_report.json (si transcripts disponibles) et un TLR généré à 0 token validé par le contrôle documentaire.
