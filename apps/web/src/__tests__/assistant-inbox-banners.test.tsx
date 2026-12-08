import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AssistantNoEmbeddingBanner } from "../features/inbox/AssistantNoEmbeddingBanner";
import { AssistantReindexingBanner } from "../features/inbox/AssistantReindexingBanner";
import { DICTIONARIES } from "../i18n";

describe("AssistantReindexingBanner", () => {
  it("renders active reindexing progress with clamped bar width across PENDING and IN_PROGRESS", () => {
    const frLabels = DICTIONARIES.fr.assistantRagNotice;
    const { rerender } = render(
      <AssistantReindexingBanner status="PENDING" progressPercentage={0} labels={frLabels} />,
    );

    const notice = screen.getByTestId("assistant-rag-inactive-notice");
    expect(notice.getAttribute("role")).toBe("status");
    expect(screen.getByText(`${frLabels.reindexingTitle} (0%)`)).toBeDefined();
    expect(screen.getByText(frLabels.reindexingDescription)).toBeDefined();
    expect(
      (screen.getByTestId("assistant-reindexing-progress-bar") as HTMLDivElement).style.width,
    ).toBe("5%");

    rerender(
      <AssistantReindexingBanner
        status="IN_PROGRESS"
        progressPercentage={64}
        labels={DICTIONARIES.en.assistantRagNotice}
      />,
    );
    expect(screen.getByText(`${DICTIONARIES.en.assistantRagNotice.reindexingTitle} (64%)`)).toBeDefined();
    expect(
      (screen.getByTestId("assistant-reindexing-progress-bar") as HTMLDivElement).style.width,
    ).toBe("64%");

    rerender(
      <AssistantReindexingBanner
        status="IN_PROGRESS"
        progressPercentage={140}
        labels={frLabels}
      />,
    );
    expect(
      (screen.getByTestId("assistant-reindexing-progress-bar") as HTMLDivElement).style.width,
    ).toBe("100%");
  });

  it("renders FAILED state with admin actions when authorized and falls back to guidance otherwise", () => {
    const frLabels = DICTIONARIES.fr.assistantRagNotice;
    const onRelaunch = vi.fn();
    const onConfigure = vi.fn();

    const { rerender } = render(
      <AssistantReindexingBanner
        status="FAILED"
        progressPercentage={30}
        errorMessage="Vector store connection refused"
        labels={frLabels}
        canConfigureAiModels={true}
        onRelaunch={onRelaunch}
        onConfigure={onConfigure}
      />,
    );

    expect(screen.getByText(frLabels.reindexFailedTitle)).toBeDefined();
    expect(screen.getByText("Vector store connection refused")).toBeDefined();

    fireEvent.click(screen.getByTestId("assistant-relaunch-reindex-btn"));
    expect(onRelaunch).toHaveBeenCalledTimes(1);

    const configureLink = screen.getByTestId("assistant-configure-embedding-link");
    expect(configureLink.getAttribute("href")).toBe("/admin?tab=models");
    fireEvent.click(configureLink);
    expect(onConfigure).toHaveBeenCalledTimes(1);

    rerender(
      <AssistantReindexingBanner
        status="FAILED"
        progressPercentage={30}
        errorMessage={null}
        labels={DICTIONARIES.en.assistantRagNotice}
        canConfigureAiModels={false}
      />,
    );

    expect(
      screen.getByText(DICTIONARIES.en.assistantRagNotice.reindexFailedDescription),
    ).toBeDefined();
    expect(screen.queryByTestId("assistant-relaunch-reindex-btn")).toBeNull();
    expect(screen.queryByTestId("assistant-configure-embedding-link")).toBeNull();
    expect(screen.getByTestId("assistant-rag-admin-guidance").textContent).toBe(
      DICTIONARIES.en.assistantRagNotice.contactAdminGuidance,
    );
  });
});

describe("AssistantNoEmbeddingBanner", () => {
  it("renders admin configure link when permitted and admin guidance when restricted", () => {
    const frLabels = DICTIONARIES.fr.assistantRagNotice;
    const enLabels = DICTIONARIES.en.assistantRagNotice;
    const onConfigure = vi.fn();

    const { rerender } = render(
      <AssistantNoEmbeddingBanner
        title={frLabels.noEmbeddingTitle}
        description={frLabels.noEmbeddingDescription}
        configureCta={frLabels.configureEmbeddingCta}
        adminContactGuidance={frLabels.contactAdminGuidance}
        canConfigureAiModels={true}
        onConfigure={onConfigure}
      />,
    );

    const notice = screen.getByTestId("assistant-rag-inactive-notice");
    expect(notice.getAttribute("role")).toBe("status");
    expect(notice.getAttribute("title")).toBe(frLabels.noEmbeddingDescription);
    expect(screen.getByText(frLabels.noEmbeddingTitle)).toBeDefined();

    const link = screen.getByTestId("assistant-configure-embedding-link");
    expect(link.getAttribute("href")).toBe("/admin?tab=models");
    fireEvent.click(link);
    expect(onConfigure).toHaveBeenCalledTimes(1);

    rerender(
      <AssistantNoEmbeddingBanner
        title={enLabels.noEmbeddingTitle}
        description={enLabels.noEmbeddingDescription}
        configureCta={enLabels.configureEmbeddingCta}
        adminContactGuidance={enLabels.contactAdminGuidance}
        canConfigureAiModels={false}
        onConfigure={onConfigure}
      />,
    );

    expect(screen.queryByTestId("assistant-configure-embedding-link")).toBeNull();
    expect(screen.getByTestId("assistant-rag-admin-guidance").textContent).toBe(
      enLabels.contactAdminGuidance,
    );
  });
});
