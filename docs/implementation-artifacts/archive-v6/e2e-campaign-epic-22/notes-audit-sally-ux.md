# 🎨 Visual UX/UI Audit — Epic 22 E2E Campaign (Sally / Story 22.9)

- **Auditor**: 🎨 **Sally** (UX Designer — `bmad-agent-ux-designer`)
- **Scope**: Visual and ergonomic review of Playwright screenshots from the Epic 22 E2E campaign (`feat/epic-22-remediation-pg18-direction-c`, commit `a1bb059`)
- **Applied References**:
  - [`DESIGN.md`](../../planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md) (Direction C Sobriety — 4-Zone Shell, tokens, 19 signature components)
  - [`EXPERIENCE.md`](../../planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md) (6 UX rules, 3 microcopy invariants, Mobile Companion)
  - The 11 core UX/UI rules & 3 microcopy rules of [`GEMINI.md`](../../../GEMINI.md)
  - [`bilan-execution-tests-e2e-epic-22.md`](./bilan-execution-tests-e2e-epic-22.md) & [`manifest.jsonl`](./manifest.jsonl)

---

## 1. Quantitative Executive Summary

🎨 The visual audit covers a campaign of **110 planned scenarios** (`55` `desktop-cockpit` at `1440×900` + `55` `mobile-companion` at `390×844` / Retina render `1024×2216`), of which **110 / 110** have their PNG screenshot in `./screenshots/`.

| Category | Campaign Total | Visually Inspected by Sally | Inspection Rate | Dominant Visual State |
| --- | ---: | ---: | ---: | --- |
| **Passed (`passed`)** | **7** (`7` desktop, `0` mobile) | **7** | **100%** | `/cockpit` loading (`#1`), Day 0 Modal (`#2`, `#6`), post-admin Cockpit (`#5`, `#10`), `Mon Assistant` + Folders (`#8`, `#9`) |
| **Direct `HTTP 401` Failures** | **3** (`3` desktop, `0` mobile) | **3** | **100%** | Silent Day 0 Modal (`#3`, `#4`), `/assistant` with misleading alert banner on `401` (`#7`) |
| **`beforeEach` Cascade Failures (`resetDay0()`)** | **87** (`43` desktop, `44` mobile) | **14** (`6` desktop, `8` mobile) | **16.1%** *(sample covering 9 specs)* | `/login` screen (`Connexion à ORCIA`) — residual `Alice Admin E2E` user in DB without session |
| **Skipped (`skipped` viewport)** | **13** (`2` desktop, `11` mobile) | **0** *(PNG size identical to `/login`)* | — | `/login` screen captured at `afterEach` |
| **Total** | **110** | **24** | **21.8%** | — |

### Real UX Coverage Finding (Critical Mobile & Business Screens Blind Spot)
- 🎨 **Effective visibility on Desktop (`1440×900`)**: only **3 screens** were rendered and visually observable in this campaign:
  1. **Cockpit** (`/`, `/cockpit`) — loading state (`#1`), Day 0 state with Portal modal (`#2`, `#3`, `#4`, `#6`), post-admin state (`#5`), post-execution state (`#10`).
  2. **Mon Assistant** (`/assistant`) — with `401` alert banner (`#7`) and active folder + notes state (`#8`, `#9`).
  3. **`/login` screen** (`Connexion à ORCIA`) — unauthenticated cascade state (`#11`–`#110`).
- 🎨 **100% blind spot on Mobile Companion (`0 / 55` PASS) and business screens `04`–`21`**: the `resetDay0()` SQL failure (`RestrictViolationError` on `DELETE FROM step_executions` right after scenario `#10`) prevented execution of **all** `mobile-companion` scenarios (`44` `beforeEach` failures + `11` skips) as well as all specs `04` to `21` and `shell.spec.ts`. Consequently, **no** authenticated mobile screen (3-tab bottom bar, `/finops`, `/processes`, `/assistant`, mobile Day 0 modal) nor any review surface (`HumanLedAnchorCard`, `ChunkedValidationCard`, `ReviewBriefingGrid`, Studio, `Configuration`) could be visually audited in Epic 22.

---

## 2. Direction C & UX/UI Invariants Compliance Summary

| Direction C Criterion / UX Invariant | Observed Verdict | Visual Evidence (inspected screenshots) |
| --- | :---: | --- |
| **8 unnumbered Sidebar entries + no "New chat" button** | ⚠️ **Partial** | Exact `8` entries, unnumbered, after admin creation (`#5`, `#7`–`#10`). **Gap**: before admin creation (`#2`–`#4`, `#6`), `Configuration` is hidden (`7` entries) and `Mes Espaces` remains active/black while `Mon Assistant`..`FinOps` are greyed out. Also, the clickable `ORCIA` brand sits in `TopHeaderBar` rather than at the top of the Sidebar (`DESIGN.md` §2.1). |
| **Stacked Org Dual Selector (`Équipe / Direction` + `Espace`)** | ✅ **Compliant** *(with header truncation)* | Clean stacking at the top of Zone 1 (`#2`–`#10`), synchronized with context changes (`Equipe E2E` / `Espace E2E Dossiers PG` in `#9`, `Espace Gouvernance E2E` in `#10`). |
| **`TopHeaderBar` & Breadcrumb** | ⚠️ **Partial** | `ORCIA > Cockpit` / `ORCIA > Mon Assistant` + `⌘K` search + `Aide` + `Notifications`. **Gaps**: `Équipe / Direction` missing from breadcrumb (`DESIGN.md` §2.1); `Espace : Plateforme Globale O...` pill and `... ou partout (... ⌘K` placeholder truncated at `1440px`; **`Notifications 4`** counter present from Day 0 before any activity (`#2`–`#5`, `#7`). |
| **Zone 4 — Dynamic Contextual Help (`340px`, no `Chef1`/`aqwZSX`)** | ❌ **Non-compliant** | Zero `Chef1` / `aqwZSX` leaks ✅. **However**: on `/assistant` (`#7`, `#8`, `#9`), Zone 4 renders **Cockpit** cards (`ⓘ Décisions en attente et relectures : "Le Cockpit regroupe..."`); on `/cockpit` (`#5`), it renders `Les 3 modes de réponse de Mon Assistant`; the bottom of Zone 4 is **clipped** even on `1362px` full-page screenshots (`#2`, `#5`); prescribed blocks (`EN N GESTES`, amber `UN EXEMPLE RÉEL` box, `CE QUI COINCE SOUVENT`) are replaced by technical metadata (`@1.0.0`, `Sources du guide : BASE → PACK → WORKSPACE (core)`). |
| **Cockpit `<= 3` blocks** | ❌ **Non-compliant** | **`6` blocks** on `#5` (post-admin Day 0) and **`7` blocks / zones** on `#10` (including untitled launch form at very bottom), exceeding `900px` (`1303px`–`1362px`) and creating heavy redundancy (`Accès rapide à Mon Assistant` + `Mon Assistant` tile + `Étape 3` checklist). |
| **`Accostage X/5` without `LOCK TABLE...`** | ⚠️ **Partial** | No `LOCK TABLE...` text ✅. **However**: `Accostage 0/5` displayed **twice** in `#5` even though `Étape 1` is already green (`✓`); `Étape 3 : Création de votre premier Espace` lists `1. Modèles IA` (duplicate of `Étape 2`) and truncates 3 out of 5 labels; the `X/5` scale diverges from `1/6` in `DESIGN.md` and fails to count Step 1. |
| **`OrciaDialog` Portal Modals** | ⚠️ **Partial** | Portal properly centered above all 4 zones without clipping by Zone 4 (`#2`, `#3`, `#4`, `#6`) ✅. **However**: duplicate `Annuler (Esc)` button (top-right with thick black border + bottom-left), primary button `Créer le compte Administrateur` lacking primary visual hierarchy, and `Mot de passe` field showing `••••••••••••••` by default. |
| **Mobile Companion & Responsive** | ⚠️ **Unverifiable in substance** | `0 / 55` PASS on mobile. On the sole reached screen (`/login`, 8 inspected screenshots), clean rendering with zero horizontal overflow at `390×844` (`1024×2216`). No authenticated mobile screen could be validated. |
| **Business language & microcopy (0 `[LAYER_5_*]`, 0 blue `(!)`, 0 jargon)** | ⚠️ **Partial** | Zero `[LAYER_5_*]` and zero red `(!)` pills inside blue buttons ✅. **However**: erroneous and technical `401` message in `#7` (`(HTTP 401 Unauthorized). Vérifiez que le modèle IA configuré est bien démarré`), jargon `embedding sémantique` (`#7`–`#9`), `BASE → PACK → WORKSPACE (core)` (`#2`–`#4`, `#7`), `(Esc)` (`#2`–`#4`, `#6`). |
| **WCAG AA Contrasts & Typography** | ⚠️ **Partial** | Good contrast on `/login`, `#0F172A` headings, `#2563EB` primary buttons. **Watchpoints**: low contrast on greyed-out menu items without visible explanation, amber alert contrast in `#7` to verify, weak visual differentiation on `#8`/`#9` send button and Day 0 modal CTA (`#2`). |

---

## 3. Detailed Screenshot-by-Screenshot Analysis

### 3.1. The `7` `passed` Screenshots (`100%` inspected)

1. **`#1` — `00-stack-smoke` (`desktop-cockpit`): Vite → FastAPI Proxy**
   - **Screenshot**: [`desktop-cockpit--l-api-fastapi-repond-via-le-proxy-vite-navigateur-vite-fastapi--passed.png`](./screenshots/00-stack-smoke/desktop-cockpit--l-api-fastapi-repond-via-le-proxy-vite-navigateur-vite-fastapi--passed.png) (`1440×900`, `3121 ms`, `url: /cockpit`)
   - **Finding 🎨**: Displays only centered text `Chargement de la session...` in small slate grey on `#EAF2FB` background. Although technically expected if captured during initial resolution, the transition screen lacks brand identity (discreet ORCIA logo, progress indicator/spinner, or 4-zone shell skeleton) — a user on a slow connection feels the page is stuck (UX Rule #4: immediate feedback).

2. **`#2` — `00-stack-smoke` (`desktop-cockpit`): Day 0 First Administrator Modal**
   - **Screenshot**: [`desktop-cockpit--apres-reset-jour-0-la-modale-de-premier-administrateur-est-presentee--passed.png`](./screenshots/00-stack-smoke/desktop-cockpit--apres-reset-jour-0-la-modale-de-premier-administrateur-est-presentee--passed.png) (`1440×1362` fullPage, `3632 ms`, `url: /`)
   - **Finding 🎨**:
     - **Portal & Isolation** ✅: The `OrciaDialog` modal cleanly layers above all 4 zones (Zone 4 dimmed behind the backdrop, zero clipping).
     - **Duplicated buttons & inverted hierarchy** ❌: Two `Annuler (Esc)` buttons coexist in the same modal (top-right with a heavily pronounced black border drawing all attention, and bottom-left). Conversely, the primary CTA `Créer le compte Administrateur` looks like a pale secondary button (same appearance as `Annuler (Esc)`). Moreover, `(Esc)` is an Anglicism in a French UI (`Échap`), and canceling a mandatory Day 0 setup leaves an ambiguous state.
     - **Ambiguous password field** ❌: The `Mot de passe` field already displays dark grey `••••••••••••••`, giving the visual illusion of a pre-filled password while `Nom complet` (`Ex : Romain`) and `Adresse e-mail` (`admin@entreprise.fr`) have lighter placeholder styling.
     - **Day 0 ghosts in background** ❌: Sidebar footer already displays `AP Administrateur de la ... Contributeur` while zero accounts exist in DB; `TopHeaderBar` already displays **`Notifications 4`**; `Configuration` is absent (`7` entries instead of `8`) and `Mes Espaces` remains black/active while `Mon Assistant`, `Mes Processus`, `Mes Agents`, and `FinOps` are greyed out.

3. **`#5` — `01-day0-boot-and-f5-persistence` (`desktop-cockpit`): F5 Survival of First Created Admin**
   - **Screenshot**: [`desktop-cockpit--le-premier-administrateur-cree-survit-a-un-f5-sans-localstorage-rehydratation-postgresql--passed.png`](./screenshots/01-day0-boot-and-f5-persistence/desktop-cockpit--le-premier-administrateur-cree-survit-a-un-f5-sans-localstorage-rehydratation-postgresql--passed.png) (`1440×1303` fullPage, `5539 ms`, `url: /`)
   - **Finding 🎨**:
     - **8-entry Sidebar & Identity** ✅: Exact 8 entries (`Cockpit`, `Mon Assistant`, `Mes Processus`, `Mes Agents`, `Mes Espaces`, `FinOps`, `Configuration`, `Aide`) appear unnumbered; bottom-left displays `AE Alice Admin E2E / Administrateur de la plate...` (truncated at end of role).
     - **Cockpit Explosion (`6` blocks > `3` max)** ❌: Zone 3 stacks 6 blocks over `1303 px` height (`403 px` below the `900px` fold): (1) `Accostage 0/5 ⓘ` + `Contexte actif` bar, (2) `Guide de Démarrage de la Plateforme`, (3) `✅ Aucune décision en attente`, (4) `Accès rapide à Mon Assistant`, (5) `Mon Assistant / Mes Processus / Mes Espaces` trio, (6) `Aucun Espace de Travail ni processus en cours` + `+ Créer un Espace de Travail`. Multiple entry points are redundant (3 different paths to `Mon Assistant` or workspace creation on one screen).
     - **`Accostage 0/5` inconsistency** ❌: `Accostage 0/5` is repeated twice (top bar + card title), and stays at **`0/5`** even though `Étape 1 : Compte Administrateur de la plateforme` displays `Administrateur de plateforme initialisé ✓ Alice Admin E2E` in green. In `Étape 3 : Création de votre premier Espace`, item `1. Modèles IA` duplicates `Étape 2` and 3 of 5 labels are truncated (`2. Structure Organisationnel...`, `4. Sources Documentaires &...`, `5. Packs Métiers & Atelier de...`).
     - **`TopHeaderBar` & Zone 4 truncations** ❌: `Espace : Plateforme Globale O...` and `Rechercher dans cet Espace ou partout ... ⌘K` are truncated at `1440px`. In Zone 4, the 4th card (`Les 3 modes de réponse de Mon Assistant`) is cut mid-sentence at the bottom of the screenshot and talks about `Mon Assistant` on the `Cockpit` page.

4. **`#6` — `01-day0-boot-and-f5-persistence` (`desktop-cockpit`): Modal Return After Day 0 Reset**
   - **Screenshot**: [`desktop-cockpit--apres-reset-jour-0-la-modale-revient-0-utilisateur-en-base--passed.png`](./screenshots/01-day0-boot-and-f5-persistence/desktop-cockpit--apres-reset-jour-0-la-modale-revient-0-utilisateur-en-base--passed.png) (`1440×1362` fullPage, `6148 ms`, `url: /`)
   - **Finding 🎨**: Visually identical to `#2` — confirms exact reproducibility of Day 0 reset and the same modal defects (duplicated `Annuler (Esc)`, `••••••••••••••`, `Notifications 4`, ghost user `AP Administrateur de la ...`, clipped Zone 4 bottom).

5. **`#8` — `02-assistant-streaming-and-folders` (`desktop-cockpit`): Folder Created & Rehydrated After F5**
   - **Screenshot**: [`desktop-cockpit--un-dossier-cree-dans-un-espace-est-rehydrate-depuis-l-api-apres-un-vrai-f5-cache-navigat--passed.png`](./screenshots/02-assistant-streaming-and-folders/desktop-cockpit--un-dossier-cree-dans-un-espace-est-rehydrate-depuis-l-api-apres-un-vrai-f5-cache-navigat--passed.png) (`1440×900`, `10959 ms`, `url: /assistant`)
   - **Finding 🎨**:
     - **`Mon Assistant` readability** ✅: Clean, airy central interface: header card (`Votre assistant conversationnel appuyé sur vos sources ⓘ`), action bar (`+ Nouvelle conversation`, `Conversations sauvegardées (0)`, `Dossiers (1)`, `⚙ Réglages de Mon Assistant`), light amber state banner without indexing model with action link `Configurer un modèle d'embedding →`, and lower panel `Dossier actif : Dossier E2E persistant` with `Notes épinglées`, `Partager / Visibilité`, `Désélectionner`, notes field, and high-contrast `#2563EB` `Enregistrer les notes` button.
     - **Observed defects** ❌:
       - **Zone 4 pollution by Cockpit cards**: On `/assistant`, Zone 4 card #3 displays `ⓘ Décisions en attente et relectures — Le Cockpit regroupe uniquement les points qui demandent votre intervention...`, and card #4 (`Les 3 modes de réponse de Mon Assistant`) cites labels (`Réponse rapide`, `Avec un agent`, `Analyse approfondie`) that do not match the on-screen selector (`Polyvalent · Standard ⌄`). Additionally, Zone 4 is clipped sharply at `900px` with no visual scroll indicator.
       - **Residual jargon**: `Modèle d'embedding sémantique requis` / `Configurer un modèle d'embedding →` (technical term `embedding` vs `indexation sémantique`), and `Sources du guide : BASE (core)` / `@1.0.0` in Zone 4.
       - **Search truncation**: Placeholder `Rechercher dans cet Espace ou partout (... ⌘K` cut mid-opening-parenthesis `(...`!
       - **Scope consistency**: `Dossier E2E persistant` is active while the left Sidebar still shows `Plateforme Globale ORCIA` / `Tous les espaces` (unlike `#9` where the E2E workspace is selected).

6. **`#9` — `02-assistant-streaming-and-folders` (`desktop-cockpit`): Folder Survives API Restart**
   - **Screenshot**: [`desktop-cockpit--un-dossier-survit-au-redemarrage-de-l-api-persistance-postgresql--passed.png`](./screenshots/02-assistant-streaming-and-folders/desktop-cockpit--un-dossier-survit-au-redemarrage-de-l-api-persistance-postgresql--passed.png) (`1440×900`, `9930 ms`, `url: /assistant`)
   - **Finding 🎨**: Confirmed consistent on dual selector (`Equipe E2E` / `Espace E2E Dossiers PG`) and breadcrumb (`ORCIA > Mon Assistant  Espace : Espace E2E Dossiers PG ⌄`). Same UX remarks as `#8` regarding Zone 4 (off-topic `Décisions en attente et relectures`, bottom clipping, `BASE (core)`, `@1.0.0`), `partout (... ⌘K` truncation, and `embedding` term.

7. **`#10` — `03-human-led-anchor-and-arbitration` (`desktop-cockpit`): Purple Anchor & Arbitration (F5 Survival)**
   - **Screenshot**: [`desktop-cockpit--signature-de-l-ancrage-violet-30-car-rejet-agent-422-arbitrage-motive-et-survie-au-f5--passed.png`](./screenshots/03-human-led-anchor-and-arbitration/desktop-cockpit--signature-de-l-ancrage-violet-30-car-rejet-agent-422-arbitrage-motive-et-survie-au-f5--passed.png) (`1440×900`, `11281 ms`, `url: /cockpit`)
   - **Finding 🎨**: Important note: the final screenshot was captured after returning to `/cockpit`, so the purple `HumanLedAnchorCard` (`#6D28D9`) and arbitration matrix do not appear in this final PNG (they are only observable mid-test). On the captured `/cockpit` screen:
     - **Dual selector & Accostage**: `Equipe E2E` / `Espace Gouvernance E2E` properly selected, but `Espace : Espace Gouvernance ...` truncated in `TopHeaderBar`. `Accostage 2/5` reflects `2. Structure Organisationnelle ✓` and `3. Espaces de Travail ✓`, yet still ignores `Étape 1 ✓`.
     - **Vertical overload (`7` elements / blocks)** ❌: The bottom quick-launch block (`Espace Gouvernance E2E v` | `Assistant ORCIA (Processus standard) v` | `Intitulé de l'exécution...` | `Démarrer le processus`) stacks on top of all existing onboarding and quick-access blocks, without title or `ⓘ` icon, pressing its controls against the bottom edge at `900px`.

---

### 3.2. The `3` Direct `HTTP 401` Failure Screenshots (`100%` inspected)

8. **`#3` — `00-stack-smoke` (`desktop-cockpit`): Story 16.1 Surgical Inspection (`HTTP 401`)**
   - **Screenshot**: [`desktop-cockpit--story-16-1-l-inspection-chirurgicale-l1-40-retourne-40-lignes-badge-y-et-bloque-en-rfc-9--failed.png`](./screenshots/00-stack-smoke/desktop-cockpit--story-16-1-l-inspection-chirurgicale-l1-40-retourne-40-lignes-badge-y-et-bloque-en-rfc-9--failed.png) (`1440×900`, `1979 ms`, `url: /cockpit`)
   - **Finding 🎨**: The E2E assertion targeted a direct `apiGet(request, "/api/v1/sources/inspect-lines...")` call before Day 0 admin creation. Visually, the browser displays the Day 0 modal with no UI error (consistent with an off-DOM API call). Note however the same Day 0 modal defects as `#2`, and in this `900px`-tall capture we observe the full Cockpit screen exceeds viewport height (`Aucun Espace de Travail ni processus en cours` block touches the bottom edge).

9. **`#4` — `00-stack-smoke` (`desktop-cockpit`): Story 16.2 Reflexive Engine (`HTTP 401`)**
   - **Screenshot**: [`desktop-cockpit--story-16-2-moteur-reflexif-asyncio-survie-f5-waiting-write-preview-approbation-writeprev--failed.png`](./screenshots/00-stack-smoke/desktop-cockpit--story-16-2-moteur-reflexif-asyncio-survie-f5-waiting-write-preview-approbation-writeprev--failed.png) (`1440×1303` fullPage, `1214 ms`, `url: /cockpit`)
   - **Finding 🎨**: Same context as `#3` (direct `apiPost(request, "/api/v1/executions/reflexive")` call returning `401` before Day 0 initialization). Same visual state: Day 0 modal + `Notifications 4` + ghost user `AP Administrateur de la ...` + clipped Zone 4 bottom.

10. **`#7` — `02-assistant-streaming-and-folders` (`desktop-cockpit`): Assistant Turn (`HTTP 401` on `/api/v1/assistant/three-speed/stream`) — MAJOR UX DEFECT**
    - **Screenshot**: [`desktop-cockpit--un-tour-d-assistant-traverse-le-navigateur-l-api-et-la-cassette-llm-0-et-affiche-une-rep--failed.png`](./screenshots/02-assistant-streaming-and-folders/desktop-cockpit--un-tour-d-assistant-traverse-le-navigateur-l-api-et-la-cassette-llm-0-et-affiche-une-rep--failed.png) (`1440×900`, `5114 ms`, `url: /assistant`)
    - **Finding 🎨 (Critical UX / Microcopy / Error Recovery)**:
      - **The message displayed to the user** inside the amber alert box is:
        > `⚠ Impossible d'obtenir une réponse de Mon Assistant (HTTP 401 Unauthorized). Vérifiez que le modèle IA configuré est bien démarré.`
      - **Misleading UX diagnosis (`P0`)**: When the server returns **`401 Unauthorized`** (missing/expired session or unauthorized), the UI wrongly blames the **AI model server** (`Vérifiez que le modèle IA configuré est bien démarré`) instead of informing the user of a **session / authentication issue**! The user (or admin) will chase a nonexistent LLM outage.
      - **HTTP jargon leak (`P1`)**: Raw exposure of `(HTTP 401 Unauthorized)` violating microcopy rule #1 (`EXPERIENCE.md` §1.2 / `GEMINI.md`).
      - **Dead end with no escape hatch (`P1`)**: No action button inside the error box (no `Se reconnecter →`, no `Réessayer`) — violating UX rules #4 (actionable feedback) and #5 (escape hatches).
      - **Visual treatment of alert (`P2`)**: The box uses amber tint (`arbitration-amber`) whereas a `401` block is a blocking error (`stale-danger` red or dedicated re-login banner), and orange/amber text contrast on light beige background deserves tightening to guarantee `>= 4.5:1` WCAG AA.
      - **Zone 4 drift between `#7` and `#8`**: In `#7`, Zone 4 titles `Mon Assistant` (short) with `Sources du guide : BASE → PACK → WORKSPACE (core)`, whereas in `#8`/`#9` it titles `Mon Assistant : questions, dossiers et citations vérifiées` with `Sources du guide : BASE (core)`, yet in both cases Zone 4 retains the Cockpit's `ⓘ Décisions en attente et relectures` card!

---

### 3.3. Representative Sample of `beforeEach` Failure Screenshots (`14` inspected out of `87`)

All `87` `beforeEach` failure screenshots (`#11`–`#110` excluding `13` skips) stem from the `resetDay0()` SQL block (`09_reset_db_first_boot.py` / `reset_day0.py` on `RestrictViolationError` FK `blackboard_snapshots_step_execution_id_fkey`). File-size analysis across all `110` PNGs confirms total homogeneity: all `45` desktop `beforeEach`/skip captures are exactly `25,424` bytes (`1440×900`) and all `55` mobile `beforeEach`/skip captures are exactly `71,421` bytes (`1024×2216`).

#### `desktop-cockpit` Sample (`6` inspected screenshots — all on `/login` `Connexion à ORCIA`)
- **`#11`** (`04-multi-actor-claim-sse`): [`desktop-cockpit--a-prend-en-charge-une-tache-b-est-refuse-409-et-un-nouveau-flux-sse-rejoue-l-evenement-5--failed.png`](./screenshots/04-multi-actor-claim-sse/desktop-cockpit--a-prend-en-charge-une-tache-b-est-refuse-409-et-un-nouveau-flux-sse-rejoue-l-evenement-5--failed.png)
- **`#13`** (`05-mobile-companion-and-rgaa`): [`desktop-cockpit--escape-sur-un-formulaire-modifie-demande-confirmation-avant-d-abandonner-garde-isdirty--failed.png`](./screenshots/05-mobile-companion-and-rgaa/desktop-cockpit--escape-sur-un-formulaire-modifie-demande-confirmation-avant-d-abandonner-garde-isdirty--failed.png)
- **`#28`** (`14-auth-2fa-account-and-profile`): [`desktop-cockpit--politique-d-authentification-et-bascule-2fa-persistent-apres-f5-en-base-postgresql--failed.png`](./screenshots/14-auth-2fa-account-and-profile/desktop-cockpit--politique-d-authentification-et-bascule-2fa-persistent-apres-f5-en-base-postgresql--failed.png)
- **`#35`** (`16-ai-models-reindex-connectors-and-broker`): [`desktop-cockpit--jour-0-sans-embedding-garde-ssrf-modeles-chat-embedding-1024-et-reindexation-survivent-a--failed.png`](./screenshots/16-ai-models-reindex-connectors-and-broker/desktop-cockpit--jour-0-sans-embedding-garde-ssrf-modeles-chat-embedding-1024-et-reindexation-survivent-a--failed.png)
- **`#41`** (`18-catalog-packs-wizards-and-mcp-bench`): [`desktop-cockpit--explorateur-du-catalogue-federe-droits-granulaires-et-definitions-persistent-en-base-apr--failed.png`](./screenshots/18-catalog-packs-wizards-and-mcp-bench/desktop-cockpit--explorateur-du-catalogue-federe-droits-granulaires-et-definitions-persistent-en-base-apr--failed.png)
- **`#52`** (`shell.spec.ts`): [`desktop-cockpit--presente-les-4-zones-masque-parametres-tant-qu-aucun-platform-admin-n-est-connecte-et-l---failed.png`](./screenshots/shell/desktop-cockpit--presente-les-4-zones-masque-parametres-tant-qu-aucun-platform-admin-n-est-connecte-et-l---failed.png)

#### `mobile-companion` Sample (`8` inspected screenshots — all on `/login` `Connexion à ORCIA`)
- **`#57`** (`00-stack-smoke` mobile): [`mobile-companion--apres-reset-jour-0-la-modale-de-premier-administrateur-est-presentee--failed.png`](./screenshots/00-stack-smoke/mobile-companion--apres-reset-jour-0-la-modale-de-premier-administrateur-est-presentee--failed.png)
- **`#62`** (`02-assistant-streaming-and-folders` mobile): [`mobile-companion--un-tour-d-assistant-traverse-le-navigateur-l-api-et-la-cassette-llm-0-et-affiche-une-rep--failed.png`](./screenshots/02-assistant-streaming-and-folders/mobile-companion--un-tour-d-assistant-traverse-le-navigateur-l-api-et-la-cassette-llm-0-et-affiche-une-rep--failed.png)
- **`#69`** (`05-mobile-companion-and-rgaa` mobile): [`mobile-companion--aucun-debordement-horizontal-sur-mobile-une-fois-la-plateforme-initialisee--failed.png`](./screenshots/05-mobile-companion-and-rgaa/mobile-companion--aucun-debordement-horizontal-sur-mobile-une-fois-la-plateforme-initialisee--failed.png)
- **`#80`** (`12-finops-and-audit-provenance` mobile): [`mobile-companion--mobile-finops-et-activity-s-affichent-sans-debordement-horizontal-ni-erreur-serveur--failed.png`](./screenshots/12-finops-and-audit-provenance/mobile-companion--mobile-finops-et-activity-s-affichent-sans-debordement-horizontal-ni-erreur-serveur--failed.png)
- **`#85`** (`14-auth-2fa-account-and-profile` mobile): [`mobile-companion--popup-compte-utilisateur-parametres-5-onglets-cle-ide-mcp-et-page-profil-survivent-a-un-f5--failed.png`](./screenshots/14-auth-2fa-account-and-profile/mobile-companion--popup-compte-utilisateur-parametres-5-onglets-cle-ide-mcp-et-page-profil-survivent-a-un-f5--failed.png)
- **`#99`** (`18-catalog-packs-wizards-and-mcp-bench` mobile): [`mobile-companion--parcours-guide-d-initialisation-avec-retour-arriere-survit-a-f5-et-persiste-dans-wizard---failed.png`](./screenshots/18-catalog-packs-wizards-and-mcp-bench/mobile-companion--parcours-guide-d-initialisation-avec-retour-arriere-survit-a-f5-et-persiste-dans-wizard---failed.png)
- **`#107`** (`shell.spec.ts` mobile): [`mobile-companion--presente-les-4-zones-masque-parametres-tant-qu-aucun-platform-admin-n-est-connecte-et-l---failed.png`](./screenshots/shell/mobile-companion--presente-les-4-zones-masque-parametres-tant-qu-aucun-platform-admin-n-est-connecte-et-l---failed.png)
- **`#110`** (`shell.spec.ts` mobile): [`mobile-companion--la-modale-jour-0-est-un-dialogue-accessible-qui-bloque-le-shell--failed.png`](./screenshots/shell/mobile-companion--la-modale-jour-0-est-un-dialogue-accessible-qui-bloque-le-shell--failed.png)

#### What These `14` `beforeEach` Screenshots Reveal
1. **Why `/login` appears everywhere**: because scenario `#10` (`03-human-led-anchor-and-arbitration`) created `Alice Admin E2E` and persisted a `step_executions` + `blackboard_snapshots` row in DB, the failure of `resetDay0()` from `#11` onward left the admin user in DB. Every new unauthenticated Playwright context navigating to `/cockpit` is therefore properly redirected to the `Connexion à ORCIA` login screen (secure behavior ✅).
2. **Visual quality of `/login` (Desktop & Mobile)** ✅: Centered white card on `#EAF2FB` background, crisp hierarchy (`Connexion à ORCIA`, explicit subtitle, clear labels `Adresse e-mail professionnelle` and `Mot de passe`, full-width `#2563EB` `Se connecter` button with strong contrast), **zero horizontal overflow at `390×844`**.
3. **Areas for improvement on `/login`**: missing ORCIA logo/brand at card top (UX Rule #3) and missing show/hide password eye toggle.
4. **UX impact of cascade on `[role="alert"]` and Mobile error tests**: without reaching authenticated screens (`04`–`21` and the `44` mobile tests), **no** `[role="alert"]` behavior on mobile, nor the Mobile Companion 3-entry bottom tab bar, nor Desktop redirect banners (`Configuration avancée réservée au poste Desktop`) could be visually verified.

---

## 4. Prioritized List of Visual / UX Defects (`P0`..`P3`) for Dialogue with Winston

### `P0` — Blockers (critical impact on user comprehension or UX verifiability)

1. **`P0-UX-1` — Misleading diagnosis, HTTP jargon, and dead end without action on `401` error in `Mon Assistant`** (`#7`)
   - **Finding**: On `HTTP 401`, `/assistant` displays `⚠ Impossible d'obtenir une réponse de Mon Assistant (HTTP 401 Unauthorized). Vérifiez que le modèle IA configuré est bien démarré.`
   - **Expected fix**: Explicitly distinguish `401/403` codes from LLM outages (`502/503/504`) in the `Mon Assistant` client/handler: on `401`, show a clear business-French error banner (`Votre session a expiré ou doit être renouvelée pour continuer la conversation.`, zero raw HTTP codes) with action button **`Se reconnecter →`** (and stop blaming the AI model). Verify systematic presence of an accessible, high-contrast (`>= 4.5:1`) `role="alert"`.
2. **`P0-UX-2` — Total visual blind spot on Mobile Companion (`0 / 55` PASS) and screens `04`–`21` due to `resetDay0()` cascade** (`#11`–`#110`)
   - **Finding**: Impossible to visually audit authenticated Mobile Companion (3 bottom tabs, zero overflow on `/finops`, `/processes`, `/assistant`, mobile Day 0 modal) or signature components (`HumanLedAnchorCard`, `ChunkedValidationCard`, `ReviewBriefingGrid`, Studio, `Configuration`) while `09_reset_db_first_boot.py` fails on `blackboard_snapshots_step_execution_id_fkey`.
   - **Joint action with Winston**: Prioritize fixing E2E reset (`Story 23.x`) then replay the full campaign to unblock visual audit of 100% of Desktop + Mobile screens.

### `P1` — Major (direct violations of `DESIGN.md` / `EXPERIENCE.md` or Day 0 flow confusion)

3. **`P1-UX-3` — Overloaded Cockpit (`6` to `7` blocks instead of `<= 3` max) and redundancies** (`#5`, `#10`)
   - **Finding**: `1303px`–`1362px` height on Day 0, multiplying redundant cards (`Guide de Démarrage` + `Accès rapide à Mon Assistant` + 3-tile grid + `Aucun Espace de Travail` + untitled `Démarrer le processus` bar in `#10`).
   - **Expected fix**: Strictly enforce `DESIGN.md` `<= 3` blocks rule (empty/onboarding: `1.` Single Accostage card + `2.` Pending decisions + `3.` Consolidated quick actions), removing the redundant `Accès rapide à Mon Assistant` field and the anonymous bottom banner in `#10` (or folding it into the quick-actions block).
4. **`P1-UX-4` — Day 0 Modal: double `Annuler (Esc)` button, inverted CTA hierarchy, and `••••••••••••••` mask** (`#2`, `#3`, `#4`, `#6`)
   - **Finding**: Two `Annuler (Esc)` buttons (including one at top-right with a dominant black border), visually weak/secondary `Créer le compte Administrateur` primary button, and `Mot de passe` field pre-displaying `••••••••••••••`.
   - **Expected fix**: Remove the duplicate `Annuler (Esc)` (and assess whether the mandatory Day 0 modal should be non-dismissible while 0 admins exist, or have only a sober `×` close / French `(Échap)` label); give `Créer le compte Administrateur` CTA a clear primary cobalt (`#2563EB`) style (or clearly distinct disabled state); empty the `••••••••••••••` mask in favor of an explicit or blank placeholder.
5. **`P1-UX-5` — Zone 4 (`Aide Contextuelle`) desynchronized from active screen and clipped at bottom** (`#2`, `#5`, `#7`, `#8`, `#9`, `#10`)
   - **Finding**: On `/assistant`, Zone 4 still renders the Cockpit card (`ⓘ Décisions en attente et relectures : "Le Cockpit regroupe..."`); on `/cockpit`, it renders `Les 3 modes de réponse de Mon Assistant` whose names diverge from the `Polyvalent · Standard` selector; the bottom of Zone 4 is clipped with no visible scroll/indicator, and the 4 prescribed blocks (`EN N GESTES`, amber `UN EXEMPLE RÉEL` box, `CE QUI COINCE SOUVENT`) are not rendered.
   - **Expected fix**: Strictly align `HelpArticle` sections shown in Zone 4 to the current route (`/assistant` ≠ `/cockpit`), make Zone 4 vertical scrolling explicit, and restore the 4 structured blocks from `DESIGN.md`.
6. **`P1-UX-6` — Inconsistent and duplicated `Accostage 0/5` counter + Step 2 / Step 3 overlap** (`#5`, `#10`)
   - **Finding**: `Accostage 0/5` appears twice and stays at `0/5` even though `Étape 1` (`Administrateur de plateforme initialisé ✓`) is validated; `Étape 3 : Création de votre premier Espace` starts with `1. Modèles IA` (duplicate of `Étape 2`) and truncates 3 of 5 items.
   - **Expected fix**: Unify display into a single `Accostage X/5` badge (or `X/6` aligned with `DESIGN.md`), genuinely count progress from Step 1 onward, clarify Step 3 without duplicating Step 2, and widen items to avoid truncation.
7. **`P1-UX-7` — Pre-admin Day 0 state: ghost user `AP Administrateur de la ...`, `Notifications 4`, and active `Mes Espaces`** (`#2`, `#3`, `#4`, `#6`)
   - **Finding**: Even before creating the first user, Sidebar shows an `AP Administrateur de la ... Contributeur` profile, `TopHeaderBar` shows `Notifications 4`, `Configuration` is missing (`7` entries), while `Mes Espaces` and `Aide` are not greyed out like the rest of the menu.
   - **Expected fix**: Do not render ghost user identity or `Notifications 4` badge when `0` users exist in DB; uniformly lock entries requiring authentication/initialization on Day 0.

### `P2` — Minor / Microcopy Polish, Truncations & Contrasts

8. **`P2-UX-8` — Residual technical jargon in UI** (`#2`, `#4`, `#7`, `#8`, `#9`)
   - **Findings**: `Modèle d'embedding sémantique requis` / `Configurer un modèle d'embedding →` (replace `embedding` with `indexation sémantique`); `Sources du guide : BASE → PACK → WORKSPACE (core)` and `@1.0.0` in Zone 4 (hide or translate this internal plumbing); `(Esc)` instead of `(Échap)`; `Assistant ORCIA (Processus standard)` (`#10`).
9. **`P2-UX-9` — Premature truncations at `1440px` in `TopHeaderBar` and Sidebar** (`#2`–`#10`)
   - **Findings**: Pill `Espace : Plateforme Globale O...` / `Espace Gouvernance ...`, search placeholder `... ou partout (... ⌘K`, role `Administrateur de la plate...`, and onboarding items `2. Structure Organisationnel...` / `4. Sources Documentaires &...` / `5. Packs Métiers & Atelier de...`.
   - **Expected fix**: Widen or simplify labels (e.g., shorten search placeholder to `Rechercher... (⌘K)` and remove the repeated `Espace` selector if the Zone 1 dual selector already serves as selector).
10. **`P2-UX-10` — `TopHeaderBar` / `Zone 1` Consistency & Breadcrumb** (`#2`–`#10`)
    - **Findings**: Clickable `ORCIA` logo resides in `Zone 2` instead of top of `Zone 1` (`DESIGN.md` §2.1); breadcrumb omits `Équipe / Direction`; initial loading screen (`#1`, `Chargement de la session...`) is bare text without logo or spinner; `/login` screen lacks ORCIA logo and password eye toggle.
11. **`P2-UX-11` — WCAG AA verification of disabled states and amber alerts** (`#2`, `#7`, `#8`, `#9`)
    - **Findings**: Verify `>= 4.5:1` ratio of orange/amber text on beige background in `#7` alert, clarify contrast/tooltip of greyed-out menu items (`Mes Processus`, `Mes Agents`) and visual state of send button `➤` in `#8`/`#9`.

### `P3` — Nice-to-Have Improvements (Comfort & Readability)

12. **`P3-UX-12` — E2E proof screenshot on final target screens** (`#10`)
    - **Finding**: In `03-human-led-anchor-and-arbitration`, the test navigates back to `/cockpit` before finishing, so the final screenshot does not show the purple `HumanLedAnchorCard` or arbitration matrix (even though the test validated them). Adding or keeping intermediate step screenshots would facilitate Sally's future visual audits without slowing down the suite.
