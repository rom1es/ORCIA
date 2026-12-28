import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  PlatformOnboardingChecklistCard,
  type OnboardingChecklistStepView,
} from "../features/cockpit/PlatformOnboardingChecklistCard";
import { DICTIONARIES } from "../i18n";

const MODELS_STEP: OnboardingChecklistStepView = {
  id: "models",
  number: 1,
  title: "Modèles IA",
  done: true,
  countLabel: "2 modèles actifs",
  settingsHref: "/admin?tab=models",
  wizardHref: "/wizards?step=models",
  ctaLabel: "Gérer les modèles",
};

const SAMPLE_STEPS: readonly OnboardingChecklistStepView[] = [
  MODELS_STEP,
  {
    id: "connectors",
    number: 2,
    title: "Connecteurs",
    done: false,
    countLabel: "0 connecteur configuré",
    settingsHref: "/admin?tab=connectors",
    wizardHref: "/wizards?step=connectors",
    ctaLabel: "Ajouter un connecteur",
  },
];

describe("PlatformOnboardingChecklistCard", () => {
  it("renders partial progress in French and routes to guided wizards and step settings", () => {
    const frCopy = DICTIONARIES.fr.featureCockpitGates.cockpit.onboardingChecklist;
    const onNavigateToRoute = vi.fn();

    render(
      <PlatformOnboardingChecklistCard
        isFr={true}
        completedSetupStepsCount={2}
        checklistSteps={SAMPLE_STEPS}
        onNavigateToRoute={onNavigateToRoute}
      />,
    );

    expect(screen.getByTestId("platform-onboarding-checklist")).toBeDefined();
    expect(screen.getByText(frCopy.title)).toBeDefined();
    expect(screen.getByText(frCopy.subtitle)).toBeDefined();
    expect(screen.getByTestId("onboarding-progress-badge").textContent).toBe("2/6");

    expect(screen.getByTestId("setup-step-card-models")).toBeDefined();
    expect(screen.getByText(frCopy.statusConfigured)).toBeDefined();
    expect(screen.getByText("2 modèles actifs")).toBeDefined();

    expect(screen.getByTestId("setup-step-card-connectors")).toBeDefined();
    expect(screen.getByText(frCopy.statusToConfigure)).toBeDefined();
    expect(screen.getByText("0 connecteur configuré")).toBeDefined();

    fireEvent.click(screen.getByTestId("open-guided-wizards-btn"));
    expect(onNavigateToRoute).toHaveBeenCalledWith("/wizards");

    fireEvent.click(screen.getByTestId("setup-cta-connectors"));
    expect(onNavigateToRoute).toHaveBeenCalledWith("/admin?tab=connectors");
  });

  it("renders 6/6 completion state in English and triggers configured step CTA", () => {
    const enCopy = DICTIONARIES.en.featureCockpitGates.cockpit.onboardingChecklist;
    const onNavigateToRoute = vi.fn();

    render(
      <PlatformOnboardingChecklistCard
        isFr={false}
        completedSetupStepsCount={6}
        checklistSteps={[{ ...MODELS_STEP, title: "AI Models", ctaLabel: "Manage models" }]}
        onNavigateToRoute={onNavigateToRoute}
      />,
    );

    expect(screen.getByText(enCopy.title)).toBeDefined();
    expect(screen.getByText(enCopy.subtitle)).toBeDefined();
    expect(screen.getByTestId("onboarding-progress-badge").textContent).toBe("6/6");
    expect(screen.getByText(enCopy.statusConfigured)).toBeDefined();

    fireEvent.click(screen.getByTestId("setup-cta-models"));
    expect(onNavigateToRoute).toHaveBeenCalledWith("/admin?tab=models");
  });
});
