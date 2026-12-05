/** @uj UJ-6 | @cap CAP-032, CAP-033 */
import { captureMilestoneScreenshot, expect, test } from "./support/e2eCaptureFixture";
import { expectDbRowCount, expectDbRowExists } from "./support/dbAssertions";
import { watchUnexpectedPageAndApiErrors } from "./support/apiErrors";
import { resetDay0 } from "./support/day0";
import { createFirstAdminViaUi } from "./support/firstAdmin";
import { createBuAndTeamViaUi, createWorkspaceViaUi } from "./support/orgAndWorkspace";
import { apiGet, apiPost, reloadColdFromPg } from "./support/typedApiRequest";
import {
  resolveDefaultWorkspaceId,
  selectWorkspaceInSidebar,
} from "./support/workspaceAndCatalogHelpers";

/**
 * TEST-05 · 06 — Tri-modal gates (UJ-6, Epic 4, FR-6/FR-18/FR-19).
 *
 * Verifies end-to-end:
 * 1. Instantiating a real run and opening an adaptive human review
 *    (4-block briefing + chunking > 1,000 words + STAGED Jira action).
 * 2. Absence of demo button (`gates-open-human-review-btn`) and hiding of the empty state while
 *    a review is pending in the queue (`gates-pending-review-queue`).
 * 3. Explicit inspection of Block 4 (retained assumptions) highlighted in amber.
 * 4. Approval / co-editing of sections (`chunk-validation-card-*`).
 * 5. Triggering the anti-rubber-stamping guard (`< 15 s` on `> 1,000` words) both on the API side
 *    (`422 ERR_RUBBER_STAMPING_GUARD_TRIGGERED` without explicit confirmation) and in the UI modal.
 * 6. Explicit confirmation of assumptions -> Gate `PASS` + Jira action execution (`EXECUTED`)
 *    + empty state display with persistence of the validated review across a cold F5 reload and personal workspace isolation.
 */
test.describe("TEST-05 · 06 — Gates : briefing de revue et anti-rubber-stamping", () => {
  test("inspection du Bloc 4, approbation par découpage, garde-fou < 15 s, action Jira et survie F5", async ({
    page,
  }, testInfo) => {
    test.skip(testInfo.project.name !== "desktop-cockpit", "parcours complet : bureau");
    resetDay0();
    await createFirstAdminViaUi(page);
    await createBuAndTeamViaUi(page);
    const ws = await createWorkspaceViaUi(page, "Espace Gates E2E", "ws-gates-e2e");

    const unexpectedErrors = watchUnexpectedPageAndApiErrors(page, {
      allowedApiStatuses: [{ pathIncludes: "/finalize", status: 422 }],
    });
    const fallbackUuid404s: string[] = [];
    page.on("response", (res) => {
      if (
        res.status() === 404 &&
        res.url().includes("0192c4e0-0000-7000-8000-000000000201")
      ) {
        fallbackUuid404s.push(`${res.status()} ${res.url()}`);
      }
    });

    // 1. Instantiate a real run, fetch step_execution_id from the blackboard,
    //    and prepare a human evaluation (> 1,000 words) + a STAGED Jira action linked to the real run_id.
    const refreshRes = await apiPost<{ access_token?: string }>(page, "/api/v1/auth/refresh");
    expect(refreshRes.status()).toBe(200);
    const { access_token: adminToken } = await refreshRes.json();
    expect(adminToken).toBeTruthy();

    const instantiateRes = await apiPost<{ run: { id: string } }>(
      page,
      "/api/v1/orchestration/runs/instantiate",
      {
        token: adminToken,
        data: {
          workflow_uri: "orcia://workflows/claims-engineering-delivery",
          workspace_id: ws.id,
        },
      },
    );
    expect(instantiateRes.status()).toBeLessThan(400);
    const runId = (await instantiateRes.json()).run.id;
    expect(runId).toBeTruthy();

    const bbRes = await apiGet<{
      step_executions: Array<{ id: string; step_key: string }>;
    }>(page, `/api/v1/orchestration/runs/${encodeURIComponent(runId)}/blackboard`, {
      token: adminToken,
    });
    expect(bbRes.status()).toBe(200);
    const realStep = (await bbRes.json()).step_executions[0];
    expect(realStep?.id).toBeTruthy();
    const stepExecId = realStep?.id ?? "";
    const stepKey = realStep?.step_key ?? "frame-architecture-intent";

    const longArchSection = Array.from({ length: 600 }, (_, i) => `architecture_${i}`).join(" ");
    const longSecSection = Array.from({ length: 600 }, (_, i) => `security_${i}`).join(" ");
    const evalRes = await apiPost<{ evaluation: { id: string; status: string } }>(
      page,
      "/api/v1/gates/human/evaluate",
      {
        token: adminToken,
        data: {
          workspace_id: ws.id,
          run_id: runId,
          step_execution_id: stepExecId,
          step_key: stepKey,
          policy: "mandatory_full",
          deterministic_status: "PASS",
          agentic_score: 0.94,
          ontology_conflicts: 0,
          stale_warnings: 0,
          artifact_payload: {
            sections: [
              {
                chunk_key: "sec-architecture",
                title: "Section 1 — Architecture & Frontières",
                content: longArchSection,
              },
              {
                chunk_key: "sec-security-jira",
                title: "Section 2 — Sécurité & Actions Jira",
                content: longSecSection,
              },
            ],
          },
        },
      },
    );
    expect(evalRes.status()).toBe(200);
    const evalId = (await evalRes.json()).evaluation.id;
    expect(evalId).toBeTruthy();

    const jiraStageRes = await apiPost<{ staged_action: { staged_action_id: string; status: string } }>(
      page,
      "/api/v1/jira/actions/stage",
      {
        token: adminToken,
        data: {
          workspace_id: ws.id,
          run_id: runId,
          step_execution_id: stepExecId,
          project_alias: "jira:product",
          action_type: "transition_issue",
          issue_key: "PAYBUILD-402",
          target_transition: "IN_REVIEW",
          summary: "Transition revue architecture sur exécution réelle",
          fields_payload: { pr_url: "https://git.local/pr/402" },
        },
      },
    );
    expect(jiraStageRes.status()).toBe(200);

    // 2. Open /spaces/$wsId/reviews: no demo button, empty state hidden, pending queue active
    await page.goto(`/spaces/${encodeURIComponent(ws.id)}/reviews`);
    await expect(page.getByTestId("gates-adaptive-human-review-section")).toBeVisible({
      timeout: 30000,
    });
    const removedDemoBtnTestId = ["gates", "open", "human", "review", "btn"].join("-");
    await expect(page.getByTestId(removedDemoBtnTestId)).toHaveCount(0);
    await expect(page.getByTestId("gates-empty-state-panel")).toHaveCount(0);
    await expect(page.getByTestId("gates-pending-review-queue")).toBeVisible();
    await expect(page.getByTestId("review-briefing-grid")).toBeVisible();
    await expect(page.getByTestId("gates-human-evaluation-status-badge")).toHaveAttribute(
      "data-status",
      "PENDING_HUMAN_REVIEW",
    );
    await expect(page.getByTestId("gates-human-evaluation-status-badge")).toContainText(
      "Validation humaine requise",
    );
    await expect(page.getByTestId("gates-staged-jira-status-badge")).toHaveAttribute(
      "data-status",
      "STAGED",
    );
    await expect(page.getByTestId("gates-staged-jira-status-badge")).toContainText(
      "Préparée (en attente)",
    );

    // 3. While Block 4 and sections are pending, the finalize button is disabled
    await expect(page.getByTestId("review-briefing-block-4")).toHaveAttribute(
      "data-amber-highlighted",
      "true",
    );
    await expect(page.getByTestId("finalize-human-gate-btn")).toBeDisabled();

    // 4. Inspect Block 4 (Assumptions Retained) and approve/co-edit each chunk
    await page.getByTestId("inspect-hypotheses-btn").click();
    await expect(page.getByTestId("review-briefing-block-4")).toHaveAttribute(
      "data-amber-highlighted",
      "false",
    );

    await page.getByTestId("chunk-approve-btn-sec-architecture").click();
    await expect(page.getByTestId("chunk-status-badge-sec-architecture")).toHaveAttribute(
      "data-status",
      "APPROVED",
    );
    await expect(page.getByTestId("chunk-status-badge-sec-architecture")).toHaveText("Approuvé");

    await page.getByTestId("chunk-coedit-btn-sec-security-jira").click();
    await expect(page.getByTestId("chunk-status-badge-sec-security-jira")).toHaveAttribute(
      "data-status",
      "CO_EDITED",
    );
    await expect(page.getByTestId("chunk-status-badge-sec-security-jira")).toHaveText("Co-édité");

    // 5. Verify that the API guard rejects finalization < 15 s without explicit confirmation
    const prematureRes = await apiPost<{ error_code?: string }>(
      page,
      `/api/v1/gates/human/${evalId}/finalize`,
      {
        token: adminToken,
        data: {
          review_duration_ms: 2100,
          explicit_hypotheses_confirmation: false,
        },
      },
    );
    expect(prematureRes.status()).toBe(422);
    const prematureProblem = await prematureRes.json();
    expect(prematureProblem.error_code).toBe("ERR_RUBBER_STAMPING_GUARD_TRIGGERED");

    // 6. Click Finalize in the UI (< 15 s on > 1,000 words) -> opens the guard modal
    await expect(page.getByTestId("finalize-human-gate-btn")).toBeEnabled();
    await page.getByTestId("finalize-human-gate-btn").click();
    const guardModal = page.getByTestId("anti-rubber-stamping-guard-modal");
    await expect(guardModal).toBeVisible();
    await expect(page.getByTestId("rubber-stamp-confirm-submit-btn")).toBeDisabled();

    // 7. Check explicit confirmation and submit -> Gate PASS + Jira EXECUTED + empty state visible
    await page.getByTestId("rubber-stamp-confirm-checkbox").check();
    await expect(page.getByTestId("rubber-stamp-confirm-submit-btn")).toBeEnabled();
    await page.getByTestId("rubber-stamp-confirm-submit-btn").click();

    await expect(page.getByTestId("gates-human-evaluation-status-badge")).toHaveAttribute(
      "data-status",
      "PASS",
    );
    await expect(page.getByTestId("gates-human-evaluation-status-badge")).toContainText("Validé");
    await expect(page.getByTestId("gates-staged-jira-status-badge")).toHaveAttribute(
      "data-status",
      "EXECUTED",
    );
    await expect(page.getByTestId("gates-staged-jira-status-badge")).toContainText("Exécutée");
    await expect(page.getByTestId("gates-empty-state-panel")).toBeVisible();

    // 8. Cold F5 survival after RAM eviction + browser storage purge
    await reloadColdFromPg(page);
    await expect(page.getByTestId("gates-adaptive-human-review-section")).toBeVisible({
      timeout: 30000,
    });
    await expect(page.getByTestId("gates-human-evaluation-status-badge")).toHaveAttribute(
      "data-status",
      "PASS",
      { timeout: 20000 },
    );
    await expect(page.getByTestId("gates-empty-state-panel")).toBeVisible();

    // Verify personal-workspace isolation on /spaces/$personalWsId/reviews
    const personalWsId = await resolveDefaultWorkspaceId(page);
    if (personalWsId && personalWsId !== ws.id) {
      await selectWorkspaceInSidebar(page, { workspaceId: personalWsId, workspaceName: "Mon espace" });
      await page.goto(`/spaces/${encodeURIComponent(personalWsId)}/reviews`);
      await expect(page.getByTestId("gates-adaptive-human-review-section")).toBeVisible({
        timeout: 20000,
      });
      await expect(page.getByTestId("gates-empty-state-panel")).toBeVisible();
      await expect(page.getByTestId("gates-human-evaluation-status-badge")).toHaveCount(0);
    }

    await selectWorkspaceInSidebar(page, { workspaceId: ws.id, workspaceName: ws.name });
    await page.goto(`/spaces/${encodeURIComponent(ws.id)}/reviews`);
    await expect(page.getByTestId("gates-human-evaluation-status-badge")).toHaveAttribute(
      "data-status",
      "PASS",
      { timeout: 20000 },
    );
    await expect(page.getByTestId("gates-human-evaluation-status-badge")).toContainText("Validé");
    await expect(page.getByTestId("gates-staged-jira-status-badge")).toHaveAttribute(
      "data-status",
      "EXECUTED",
    );
    await expect(page.getByTestId("gates-staged-jira-status-badge")).toContainText("Exécutée");
    await captureMilestoneScreenshot(page, testInfo, "gates-hitl-drawer");
    expectDbRowExists(
      "SELECT id, gate_type, status FROM gate_evaluations WHERE id::text = :eval_id AND gate_type = 'HUMAN' AND status = 'PASS'",
      { eval_id: evalId },
      "évaluation humaine PASS persistée dans gate_evaluations PG18",
    );
    expectDbRowCount(
      "SELECT COUNT(*)::int AS count FROM chunk_approvals WHERE gate_evaluation_id::text = :eval_id AND status IN ('APPROVED', 'CO_EDITED')",
      { eval_id: evalId },
      2,
      "approbations de découpages persistées dans chunk_approvals PG18",
    );
    expect(fallbackUuid404s, fallbackUuid404s.join("\n")).toEqual([]);
    expect(unexpectedErrors, unexpectedErrors.join("\n")).toEqual([]);
  });
});
