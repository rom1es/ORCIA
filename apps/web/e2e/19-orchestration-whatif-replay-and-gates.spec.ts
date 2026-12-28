/** @uj UJ-1, UJ-2, UJ-3, UJ-6 | @cap CAP-020, CAP-021, CAP-024, CAP-030, CAP-031, CAP-032, CAP-033 */
import { expect, test } from "./support/e2eCaptureFixture";
import { resetDay0 } from "./support/day0";
import { expectDbRowCount, expectDbRowExists } from "./support/dbAssertions";
import { bootstrapAdminSession, getBearerTokenFromSession } from "./support/authAndOrgHelpers";
import { assertMaxOneDialogCloseOrCancelButton } from "./support/layoutGeometryAssertions";
import { createOrgAndWorkspaceWithId } from "./support/workspaceAndCatalogHelpers";
import {
  openCockpitPage,
  openGatesPage,
  reloadClearingStorage,
} from "./support/processAndAssistantHelpers";
import { apiGet, apiPost } from "./support/typedApiRequest";

test.describe("Orchestration durable, contestation amont avec simulation d'impact, reprise et validations croisées", () => {
  test.beforeEach(() => {
    resetDay0();
  });

  test("Instanciation depuis le cockpit, ancrage humain, contestation amont avec reprise et survie F5", async ({
    page,
  }) => {
    await bootstrapAdminSession(page);
    const ws = await createOrgAndWorkspaceWithId(page, {
      name: "Espace Orchestration Durable",
      slug: "ws-orch-durable",
    });
    expect(ws.uiWorkspaceId).toBeTruthy();

    await openCockpitPage(page);
    await expect(page.getByTestId("cockpit-calm-orientation-panel")).toBeVisible({ timeout: 15000 });
    await expect(page.getByTestId("cockpit-activity-feed-section")).toBeVisible({ timeout: 15000 });
    await expect(page.getByTestId("sidebar-platform-mode")).toBeVisible();
    await expect(page.getByTestId(`sidebar-space-item-${ws.uiWorkspaceId}`)).toBeVisible({
      timeout: 15000,
    });
    await expect(page.getByTestId(`sidebar-space-item-${ws.uiWorkspaceId}`)).toContainText(
      "Espace Orchestration Durable",
    );
    const launchToken = await getBearerTokenFromSession(page);
    const instantiateRes = await apiPost<{ run: { id: string } }>(
      page,
      "/api/v1/orchestration/runs/instantiate",
      {
        token: launchToken,
        data: {
          workflow_uri: "orcia://workflows/claims-engineering-delivery",
          workspace_id: ws.uiWorkspaceId,
        },
      },
    );
    expect(instantiateRes.status()).toBeLessThan(400);
    await reloadClearingStorage(page);
    await expect(page.getByTestId("cockpit-human-led-governance-section")).toBeVisible({
      timeout: 15000,
    });

    const anchorCard = page.getByTestId("cockpit-human-led-anchor-card");
    await expect(anchorCard).toBeVisible({ timeout: 15000 });
    const anchorContent =
      "Invariants stricts d'architecture hexagonale, contrat OpenAPI 3.1 et séparation des contextes.";
    await page.getByTestId("cockpit-human-anchor-textarea").fill(anchorContent);
    const signBtn = page.getByTestId("human-anchor-submit-human_architecture_intent");
    await expect(signBtn).toBeEnabled();
    await signBtn.click();
    await expect(anchorCard).toHaveCount(0, {
      timeout: 15000,
    });

    const challengeReason = "Révision du périmètre contractuel amont suite au cadrage produit.";
    const reasonInput = page.getByTestId("upstream-challenge-reason-input");
    await expect(reasonInput).toBeVisible({ timeout: 15000 });
    const [previewRes] = await Promise.all([
      page.waitForResponse(
        (res) =>
          res.url().includes("/challenge/preview") && res.request().method() === "POST",
        { timeout: 15000 },
      ),
      reasonInput.fill(challengeReason),
    ]);
    expect(previewRes.status()).toBe(200);
    await expect(page.getByTestId("what-if-impact-preview-panel")).toBeVisible({ timeout: 10000 });
    await expect(page.getByTestId("what-if-translated-summary")).toContainText(challengeReason);
    await expect(page.getByTestId("what-if-invalidated-steps")).toContainText(/\S+/);
    await expect(page.getByTestId("what-if-invalidated-sections")).toContainText(/\S+/);

    const [submitRes] = await Promise.all([
      page.waitForResponse(
        (res) => res.url().endsWith("/challenge") && res.request().method() === "POST",
        { timeout: 15000 },
      ),
      page.getByTestId("upstream-challenge-submit-btn").click(),
    ]);
    expect(submitRes.status()).toBe(200);
    await expect(page.getByTestId("upstream-challenge-feedback")).toBeVisible({ timeout: 10000 });

    const [replayRes] = await Promise.all([
      page.waitForResponse(
        (res) => res.url().includes("/replay") && res.request().method() === "POST",
        { timeout: 15000 },
      ),
      page.getByTestId("upstream-replay-trigger-btn").click(),
    ]);
    expect(replayRes.status()).toBe(200);
    await expect(page.getByTestId("upstream-replay-feedback")).toBeVisible({ timeout: 10000 });
    await expect(page.getByTestId("upstream-replay-stale-warning-banner")).toContainText(
      "Alerte d'obsolescence",
      { timeout: 10000 },
    );

    await reloadClearingStorage(page);
    await expect(page.getByTestId("cockpit-block-decisions")).toBeVisible({ timeout: 30000 });
    await expect(page.getByTestId("cockpit-human-led-anchor-card")).toHaveCount(0);
    await expect(page.getByTestId("cockpit-open-upstream-challenge-modal-btn")).toBeVisible({
      timeout: 15000,
    });

    expectDbRowCount(
      "SELECT COUNT(*)::int AS count FROM workflow_runs",
      undefined,
      1,
      "Exécution instanciée persistée dans workflow_runs PG18",
    );
    expectDbRowCount(
      "SELECT COUNT(*)::int AS count FROM step_executions",
      undefined,
      1,
      "Étapes d'exécution persistées dans step_executions PG18",
    );
    expectDbRowCount(
      "SELECT COUNT(*)::int AS count FROM blackboard_snapshots",
      undefined,
      1,
      "Instantanés blackboard persistés dans blackboard_snapshots PG18",
    );
    expectDbRowExists(
      "SELECT id::text AS id, step_key, branch_status FROM blackboard_snapshots WHERE step_key = :step_key AND branch_status = 'ACTIVE'",
      { step_key: "frame-architecture-intent" },
      "Snapshot actif frame-architecture-intent persisté dans blackboard_snapshots PG18",
    );
    expectDbRowCount(
      "SELECT COUNT(*)::int AS count FROM run_lock_manifests",
      undefined,
      1,
      "Verrou de version persisté dans run_lock_manifests PG18",
    );
    expectDbRowCount(
      "SELECT COUNT(*)::int AS count FROM upstream_challenges",
      undefined,
      1,
      "Contestation amont persistée dans upstream_challenges PG18",
    );
    expectDbRowExists(
      "SELECT id::text AS id, target_upstream_step_key, status, challenge_reason FROM upstream_challenges WHERE target_upstream_step_key = :step_key AND challenge_reason = :reason AND status = 'REPLAYED' AND POSITION(:reason IN translated_summary) > 0 AND jsonb_array_length(invalidated_steps_jsonb) >= 1 AND jsonb_array_length(invalidated_sections_jsonb) >= 1",
      { step_key: "frame-architecture-intent", reason: challengeReason },
      "Artefact d'impact What-If et statut REPLAYED persistés dans upstream_challenges PG18",
    );
    expectDbRowExists(
      "SELECT id::text AS id, section_key FROM human_anchor_signatures WHERE section_key = :section_key AND content_text = :content_text",
      { section_key: "human_architecture_intent", content_text: anchorContent },
      "Signature d'ancrage humain persistée dans human_anchor_signatures PG18",
    );
  });

  test("Validation déterministe sandbox, validation agentique orthogonale, revue humaine par découpage et survie F5", async ({
    page,
  }) => {
    await bootstrapAdminSession(page);
    const ws = await createOrgAndWorkspaceWithId(page, {
      name: "Espace Gates Orthogonales",
      slug: "ws-gates-ortho",
    });
    const token = await getBearerTokenFromSession(page);

    const instantiateRes = await apiPost<{ run: { id: string } }>(
      page,
      "/api/v1/orchestration/runs/instantiate",
      {
        token,
        data: {
          workflow_uri: "orcia://workflows/claims-engineering-delivery",
          workspace_id: ws.pgWorkspaceId,
        },
      },
    );
    expect(instantiateRes.status()).toBeLessThan(400);
    const runId = (await instantiateRes.json()).run.id;
    expect(runId).toBeTruthy();

    const bbRes = await apiGet<{
      step_executions: Array<{ id: string; step_key: string }>;
    }>(page, `/api/v1/orchestration/runs/${encodeURIComponent(runId)}/blackboard`, {
      token,
    });
    expect(bbRes.status()).toBe(200);
    const realStep = (await bbRes.json()).step_executions[0];
    expect(realStep?.id).toBeTruthy();
    const stepExecId = realStep?.id ?? "";
    const stepKey = realStep?.step_key ?? "frame-architecture-intent";

    const detRes = await apiPost<{
      evaluation: { gate_type: string; status: string };
    }>(page, "/api/v1/gates/deterministic/evaluate", {
      token,
      data: {
        workspace_id: ws.pgWorkspaceId,
        run_id: runId,
        step_execution_id: stepExecId,
        step_key: stepKey,
        artifact_payload: { artifact: "Contrat OpenAPI 3.1 et schéma PG18 validés." },
        required_sections: ["artifact"],
      },
    });
    expect(detRes.status()).toBe(200);
    const detBody = await detRes.json();
    expect(detBody.evaluation.gate_type).toBe("DETERMINISTIC");
    expect(detBody.evaluation.status).toBe("PASS");

    const agenticRes = await apiPost<{
      routed_model_family: string;
      evaluation: { gate_type: string };
    }>(page, "/api/v1/gates/agentic/evaluate", {
      token,
      data: {
        workspace_id: ws.pgWorkspaceId,
        run_id: runId,
        step_execution_id: stepExecId,
        step_key: stepKey,
        executor_model_family: "openai",
        evaluator_model_family: "anthropic",
        evaluator_model_id: "claude-3-5-sonnet",
        candidate_artifact: { summary: "Architecture modulaire validée avec citations." },
      },
    });
    expect(agenticRes.status()).toBe(200);
    const agenticBody = await agenticRes.json();
    expect(agenticBody.routed_model_family).not.toBe("openai");
    expect(agenticBody.evaluation.gate_type).toBe("AGENTIC");

    const longArchSection = Array.from({ length: 600 }, (_, i) => `architecture_${i}`).join(" ");
    const longSecSection = Array.from({ length: 600 }, (_, i) => `security_${i}`).join(" ");
    const humanEvalRes = await apiPost<{ evaluation: { id: string; status: string } }>(
      page,
      "/api/v1/gates/human/evaluate",
      {
        token,
        data: {
          workspace_id: ws.pgWorkspaceId,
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
    expect(humanEvalRes.status()).toBe(200);

    const jiraStageRes = await apiPost<{ staged_action: { staged_action_id: string } }>(
      page,
      "/api/v1/jira/actions/stage",
      {
        token,
        data: {
          workspace_id: ws.pgWorkspaceId,
          run_id: runId,
          step_execution_id: stepExecId,
          project_alias: "jira:product",
          action_type: "transition_issue",
          issue_key: "PAYBUILD-403",
          target_transition: "IN_REVIEW",
          summary: "Transition revue orthogonale sur exécution réelle",
          fields_payload: { pr_url: "https://git.local/pr/403" },
        },
      },
    );
    expect(jiraStageRes.status()).toBe(200);

    await openGatesPage(page, ws.uiWorkspaceId);
    const removedDemoBtnTestId = ["gates", "open", "human", "review", "btn"].join("-");
    await expect(page.getByTestId(removedDemoBtnTestId)).toHaveCount(0);
    await expect(page.getByTestId("gates-empty-state-panel")).toHaveCount(0);
    await expect(page.getByTestId("gates-pending-review-queue")).toBeVisible();
    await expect(page.getByTestId("review-briefing-grid")).toBeVisible({ timeout: 15000 });
    await expect(page.getByTestId("chunk-validation-workspace")).toBeVisible({ timeout: 15000 });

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
    await page.getByTestId("chunk-coedit-btn-sec-security-jira").click();
    await expect(page.getByTestId("chunk-status-badge-sec-security-jira")).toHaveAttribute(
      "data-status",
      "CO_EDITED",
    );

    await page.getByTestId("finalize-human-gate-btn").click();
    await expect(page.getByTestId("anti-rubber-stamping-guard-modal")).toBeVisible({
      timeout: 10000,
    });
    await assertMaxOneDialogCloseOrCancelButton(page);
    await page.getByTestId("rubber-stamp-confirm-checkbox").check();
    await page.getByTestId("rubber-stamp-confirm-submit-btn").click();

    await expect(page.getByTestId("gates-human-evaluation-status-badge")).toHaveAttribute(
      "data-status",
      "PASS",
      { timeout: 15000 },
    );
    await expect(page.getByTestId("gates-human-evaluation-status-badge")).toContainText("Validé");
    await expect(page.getByTestId("gates-staged-jira-status-badge")).toHaveAttribute(
      "data-status",
      "EXECUTED",
    );
    await expect(page.getByTestId("gates-staged-jira-status-badge")).toContainText("Exécutée");
    await expect(page.getByTestId("gates-empty-state-panel")).toBeVisible();

    await reloadClearingStorage(page);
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
    await expect(page.getByTestId("gates-empty-state-panel")).toBeVisible();

    expectDbRowCount(
      "SELECT COUNT(*)::int AS count FROM gate_evaluations WHERE gate_type IN ('DETERMINISTIC', 'AGENTIC', 'HUMAN')",
      undefined,
      3,
      "Évaluations déterministe, agentique et humaine persistées dans gate_evaluations PG18",
    );
    expectDbRowCount(
      "SELECT COUNT(*)::int AS count FROM chunk_approvals WHERE status IN ('APPROVED', 'CO_EDITED')",
      undefined,
      2,
      "Décisions par découpage persistées dans chunk_approvals PG18",
    );
  });
});
