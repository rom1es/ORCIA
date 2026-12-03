import { fireEvent, render, screen } from "@testing-library/react";
import React from "react";
import { describe, expect, it, vi } from "vitest";
import {
  ProgressiveDay0AccostageBanner,
  type ProgressiveDay0AccostageLabels,
  StreamlinedCockpitView,
  type StreamlinedCockpitLabels,
} from "../index";

const COCKPIT_LABELS: StreamlinedCockpitLabels = {
  orientationAssistantTitle: "💬 Mon Assistant",
  orientationAssistantDesc: "Interrogez vos sources avec citations [S1] en < 1,2 s.",
  orientationProcessesTitle: "☍ Mes Processus",
  orientationProcessesDesc: "Lancez le workflow pilote sdlc/ticket-to-tech-spec.",
  orientationSpacesTitle: "📦 Mes Espaces",
  orientationSpacesDesc: "Gérez vos sources, livrables et glossaire métier.",
  noPendingDecisionsEmptyState: "Aucune décision ni revue en attente — tout est à jour",
  kpiAnchorsLabel: "Ancrages Humains",
  kpiArbitrationsLabel: "Arbitrages Tie-Break",
  kpiReviewsLabel: "Revues 4 blocs",
  kpiAlertsLabel: "Alertes",
  filterAllLabel: "Toutes les décisions",
  filterShortLabel: "Décisions courtes (Tie-Break)",
  filterHeavyLabel: "Atelier de revue Fokus",
  tieBreakInlineBadge: "⚖️ Arbitrage rapide sur place",
  tieBreakResolvedPrefix: "Arbitrage tranché :",
  heavyActionBadge: "🔒 Revue Fokus requise",
  openFocusReviewCta: "Ouvrir l'atelier de revue →",
  focusWorkshopBreadcrumbPrefix: "Mes Processus › Exécutions & Décisions ›",
  focusWorkshopCloseCta: "← Retour au Cockpit",
  redisLockAcquiredPrefix: "🔒 Verrou Redis acquis :",
  runNumberPrefix: "Run #",
};

describe("Cockpit Decision Hub & Progressive Day-0 Accostage", () => {
  it("hides 0/0/0/0 KPI counters and filter bar when total == 0, and separates 1-click Tie-Break from Focus Review Workshop (with Redis lock AD-4) when total >= 1", () => {
    const onResolveTieBreak = vi.fn();
    const onOpenFocusReview = vi.fn();

    const { rerender } = render(
      <StreamlinedCockpitView
        decisions={[]}
        currentUserId="user-yanis-01"
        labels={COCKPIT_LABELS}
        onResolveTieBreak={onResolveTieBreak}
        onOpenFocusReview={onOpenFocusReview}
      />,
    );

    // When total == 0: KPI counters (0/0/0/0), filter bar, and Story 25.3 removed waiting blocks are hidden!
    expect(screen.queryByTestId("cockpit-kpi-counters-grid")).toBeNull();
    expect(screen.queryByTestId("cockpit-decisions-filter-bar")).toBeNull();
    expect(screen.queryByTestId("cockpit-zero-decisions-banner")).toBeNull();
    expect(screen.queryByTestId("cockpit-quick-assistant-box")).toBeNull();
    expect(screen.queryByTestId("cockpit-quick-assistant-input")).toBeNull();
    expect(screen.getByTestId("cockpit-calm-orientation-panel")).toBeDefined();
    expect(screen.getByTestId("cockpit-decisions-empty-state").textContent).toContain(
      "Aucune décision ni revue en attente — tout est à jour",
    );
    expect(screen.queryByTestId("cockpit-orientation-card-assistant")).toBeNull();
    expect(screen.queryByTestId("cockpit-orientation-card-processes")).toBeNull();
    expect(screen.queryByTestId("cockpit-orientation-card-spaces")).toBeNull();

    // When total >= 1: KPI counters appear, Tie-Break resolves in 1 click on place, heavy review opens Focus Review Workshop with Redis lock
    rerender(
      <StreamlinedCockpitView
        decisions={[
          {
            decisionId: "dec-tie-1",
            kind: "TIE_BREAK",
            runId: "run-101",
            stepExecutionId: "step-exec-101",
            title: "Choix du cache de session : Redis Cluster vs Valkey",
            summary: "Deux options équivalentes détectées par l'agent.",
            options: ["Option A : Redis 7.4", "Option B : Valkey 8"],
          },
          {
            decisionId: "dec-heavy-2",
            kind: "REVIEW_BRIEFING",
            runId: "run-202",
            stepExecutionId: "step-exec-202",
            title: "Spécification Technique Ticket PAY-412 (Briefing 4 blocs)",
            summary: "Artefact de 2 400 mots avec 3 hypothèses structurantes.",
          },
        ]}
        currentUserId="user-yanis-01"
        labels={COCKPIT_LABELS}
        onResolveTieBreak={onResolveTieBreak}
        onOpenFocusReview={onOpenFocusReview}
      />,
    );

    expect(screen.getByTestId("cockpit-kpi-counters-grid")).toBeDefined();
    expect(screen.getByTestId("cockpit-decisions-filter-bar")).toBeDefined();

    // 1-click inline resolution for Tie-Break
    fireEvent.click(screen.getByTestId("cockpit-tiebreak-option-dec-tie-1-0"));
    expect(onResolveTieBreak).toHaveBeenCalledWith("dec-tie-1", "Option A : Redis 7.4");
    expect(screen.getByTestId("cockpit-tiebreak-resolved-dec-tie-1").textContent).toContain(
      "Option A : Redis 7.4",
    );

    // Heavy action opens Focus Review Workshop and acquires Redis lock SET lock:step:<step_execution_id> <user_id> NX EX 900
    fireEvent.click(screen.getByTestId("cockpit-open-focus-review-btn-dec-heavy-2"));
    expect(onOpenFocusReview).toHaveBeenCalledWith(
      expect.objectContaining({
        decisionId: "dec-heavy-2",
        runId: "run-202",
        stepExecutionId: "step-exec-202",
        redisLockKey: "lock:step:step-exec-202",
        redisLockTtlSeconds: 900,
      }),
    );
    const workshop = screen.getByTestId("focus-review-workshop-view");
    expect(workshop.textContent).toContain("Run #run-202");
    expect(screen.getByTestId("focus-review-redis-lock-badge").textContent).toContain(
      "SET lock:step:step-exec-202 user-yanis-01 NX EX 900",
    );
  });

  it("Story 25.1 — renders unified 6-milestone ProgressiveDay0AccostageBanner without Step 1/2/3 sub-cards, locks uncollapsible < 6/6, and switches Quick Trial -> AD-10 badges", () => {
    const accostageLabels: ProgressiveDay0AccostageLabels = {
      bannerTitle: "Guide de Démarrage de la Plateforme",
      singleFamilyAmberWarning:
        "⚠️ Un seul fournisseur IA configuré — Ajoutez un 2e fournisseur indépendant dans Configuration › Modèles IA pour activer les revues croisées",
      dualFamilyAd10UnlockedBadge:
        "✅ ≥ 2 familles orthogonales actives — Gates Agentiques AD-10 débloquées",
      progressFormatTemplate: "{completed} / {total} complétées",
      collapseGuideLabel: "Réduire",
      expandGuideLabel: "Déplier le guide",
      milestoneDoneLabel: "Terminé",
      milestoneOpenLabel: "Configurer",
      adminInitializedBadge: "Administrateur de plateforme initialisé",
    };
    const onNavigateMilestone = vi.fn();

    const sixMilestones = (completedKeys: readonly string[]) => [
      { index: 1, key: "first-admin", title: "1. Compte Admin", completed: completedKeys.includes("first-admin"), targetRoute: "/profile" },
      { index: 2, key: "step-llm", title: "2. Modèles IA", completed: completedKeys.includes("step-llm"), targetRoute: "/configuration" },
      { index: 3, key: "step-iam", title: "3. Organisation", completed: completedKeys.includes("step-iam"), targetRoute: "/organization" },
      { index: 4, key: "step-workspaces", title: "4. Premier Espace d'équipe", completed: completedKeys.includes("step-workspaces"), targetRoute: "/spaces" },
      { index: 5, key: "step-connectors", title: "5. Première Source", completed: completedKeys.includes("step-connectors"), targetRoute: "/configuration" },
      { index: 6, key: "step-workflows", title: "6. Premier Processus", completed: completedKeys.includes("step-workflows"), targetRoute: "/processes" },
    ];

    const { rerender } = render(
      <ProgressiveDay0AccostageBanner
        completedCount={1}
        totalCount={6}
        defaultCompact={true}
        adminCreated={true}
        adminDisplayName="Alice Admin"
        initialFamilies={[]}
        milestones={sixMilestones(["first-admin"])}
        labels={accostageLabels}
        onNavigateMilestone={onNavigateMilestone}
      />,
    );

    // No redundant Step 1 / Step 2 / Step 3 wizard sub-blocks
    expect(screen.queryByTestId("welcome-setup-3step-wizard")).toBeNull();
    expect(screen.queryByTestId("welcome-setup-step1-card")).toBeNull();
    expect(screen.queryByTestId("welcome-setup-step2-card")).toBeNull();
    expect(screen.queryByTestId("welcome-setup-step3-card")).toBeNull();
    expect(screen.queryByTestId("welcome-setup-submit-admin-btn")).toBeNull();

    // Progress pill + uncollapsible lock when completedCount < 6 (even if defaultCompact=true)
    expect(screen.getByTestId("accostage-progress-pill").textContent).toBe("1 / 6 complétées");
    expect(screen.queryByTestId("accostage-compact-toggle-btn")).toBeNull();
    expect(screen.getByTestId("progressive-day0-accostage-banner").getAttribute("data-compact")).toBe("false");

    const wsMilestone = screen.getByTestId("accostage-milestone-step-workspaces");
    expect(wsMilestone.textContent).toContain("4. Premier Espace d'équipe");
    expect(wsMilestone.getAttribute("data-completed")).toBe("false");
    fireEvent.click(wsMilestone);
    expect(onNavigateMilestone).toHaveBeenCalledWith("/spaces");

    // Completed milestone uses green --color-gate-pass tokens and aligned grid
    const adminMilestone = screen.getByTestId("accostage-milestone-first-admin");
    expect(adminMilestone.getAttribute("data-completed")).toBe("true");
    expect(adminMilestone.className).toContain("bg-[var(--color-gate-pass-bg)]");
    expect(adminMilestone.className).toContain("text-[var(--color-gate-pass)]");
    expect(adminMilestone.className).toContain("w-full");
    expect(adminMilestone.querySelector('[class*="grid-cols-"]')).not.toBeNull();
    expect(adminMilestone.querySelector('[data-orcia-icon="check"]')).not.toBeNull();
    expect(wsMilestone.querySelector('[data-orcia-icon="arrowRight"]')).not.toBeNull();

    // 1 model family -> Quick Trial amber warning
    rerender(
      <ProgressiveDay0AccostageBanner
        completedCount={2}
        totalCount={6}
        adminCreated={true}
        adminDisplayName="Alice Admin"
        initialFamilies={["qwen-2.5"]}
        milestones={sixMilestones(["first-admin", "step-llm"])}
        labels={accostageLabels}
        onNavigateMilestone={onNavigateMilestone}
      />,
    );
    expect(screen.getByTestId("accostage-progress-pill").textContent).toBe("2 / 6 complétées");
    expect(screen.getByTestId("accostage-single-family-amber-badge").textContent).toContain(
      "⚠️ Un seul fournisseur IA configuré",
    );

    // 2 orthogonal families + 6/6 completed -> AD-10 badge + collapsible toggle unlocked!
    rerender(
      <ProgressiveDay0AccostageBanner
        completedCount={6}
        totalCount={6}
        defaultCompact={false}
        adminCreated={true}
        adminDisplayName="Alice Admin"
        initialFamilies={["qwen-2.5", "anthropic-claude"]}
        milestones={sixMilestones(["first-admin", "step-llm", "step-iam", "step-workspaces", "step-connectors", "step-workflows"])}
        labels={accostageLabels}
        onNavigateMilestone={onNavigateMilestone}
      />,
    );
    expect(screen.getByTestId("accostage-progress-pill").textContent).toBe("6 / 6 complétées");
    expect(screen.queryByTestId("accostage-single-family-amber-badge")).toBeNull();
    expect(screen.getByTestId("accostage-dual-family-ad10-badge").textContent).toContain("AD-10");
    const toggleBtn = screen.getByTestId("accostage-compact-toggle-btn");
    expect(toggleBtn.textContent).toContain("Réduire");
    fireEvent.click(toggleBtn);
    expect(screen.getByTestId("progressive-day0-accostage-banner").getAttribute("data-compact")).toBe("true");
    expect(screen.getByTestId("accostage-compact-toggle-btn").textContent).toContain("Déplier le guide");
  });

  it("Story 33.4 — CockpitOrientationCards retires Quick Access cards and renders calm empty state", () => {
    const onNavigateModule = vi.fn();
    render(
      <StreamlinedCockpitView
        decisions={[]}
        currentUserId="user-1"
        labels={{
          ...COCKPIT_LABELS,
          noPendingDecisionsEmptyState: "Aucune décision ni revue en attente — tout est à jour",
        }}
        disabledMenuKeys={{
          assistant: "Configurez un modèle IA",
          processes: "Configurez un modèle IA",
        }}
        onNavigateModule={onNavigateModule}
      />,
    );

    expect(screen.queryByTestId("cockpit-orientation-card-assistant")).toBeNull();
    expect(screen.queryByTestId("cockpit-orientation-card-processes")).toBeNull();
    expect(screen.queryByTestId("cockpit-orientation-card-spaces")).toBeNull();
    expect(screen.getByTestId("cockpit-decisions-empty-state").textContent).toContain(
      "Aucune décision ni revue en attente — tout est à jour",
    );
    expect(onNavigateModule).not.toHaveBeenCalled();
  });
});
