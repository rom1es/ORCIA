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
 * TEST-05 · 06 — Gates tri-modales (UJ-6, Epic 4, FR-6/FR-18/FR-19).
 *
 * Vérifie bout en bout :
 * 1. Ouverture d'une revue humaine adaptative (Briefing 4 blocs + découpage + action Jira STAGED).
 * 2. Inspection explicite du Bloc 4 (`Hypothèses Retenues`) encadré en ambre.
 * 3. Validation / co-édition des sections (`chunk-validation-card-*`).
 * 4. Déclenchement du garde-fou anti-rubber-stamping (`< 15 s` sur `> 1 000` mots) tant côté API
 *    (`422 ERR_RUBBER_STAMPING_GUARD_TRIGGERED` sans confirmation explicite) que côté modale UI.
 * 5. Confirmation explicite des hypothèses -> Gate `PASS` + exécution de l'action Jira (`EXECUTED`)
 *    et survie de l'état au rafraîchissement (`F5` après purge du stockage navigateur).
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
    await page.goto(`/spaces/${encodeURIComponent(ws.id)}/reviews`);
    await expect(page.getByTestId("gates-adaptive-human-review-section")).toBeVisible({
      timeout: 30000,
    });

    // 1. Préparer la revue humaine (4 blocs + sections > 1 000 mots + action Jira STAGED)
    await page.getByTestId("gates-open-human-review-btn").click();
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

    // 2. Tant que le Bloc 4 et les sections sont en attente, le bouton de finalisation est désactivé
    await expect(page.getByTestId("review-briefing-block-4")).toHaveAttribute(
      "data-amber-highlighted",
      "true",
    );
    await expect(page.getByTestId("finalize-human-gate-btn")).toBeDisabled();

    // 3. Inspecter le Bloc 4 (Hypothèses Retenues) et valider/co-éditer chaque découpage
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

    // 4. Vérifier que le garde-fou API rejette une finalisation < 15 s sans confirmation explicite
    const refreshRes = await apiPost<{ access_token?: string }>(page, "/api/v1/auth/refresh");
    expect(refreshRes.status()).toBe(200);
    const { access_token: adminToken } = await refreshRes.json();
    expect(adminToken).toBeTruthy();
    const listRes = await apiGet<{ evaluations: Array<{ id: string }> }>(
      page,
      `/api/v1/gates/human/evaluations?workspace_id=${encodeURIComponent(ws.id)}`,
      { token: adminToken },
    );
    expect(listRes.ok()).toBeTruthy();
    const listBody = await listRes.json();
    const evalId = listBody.evaluations[listBody.evaluations.length - 1]?.id ?? "";
    expect(evalId).toBeTruthy();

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

    // 5. Cliquer sur Finaliser dans l'UI (< 15 s sur > 1 000 mots) -> ouvre la modale de garde-fou
    await expect(page.getByTestId("finalize-human-gate-btn")).toBeEnabled();
    await page.getByTestId("finalize-human-gate-btn").click();
    const guardModal = page.getByTestId("anti-rubber-stamping-guard-modal");
    await expect(guardModal).toBeVisible();
    await expect(page.getByTestId("rubber-stamp-confirm-submit-btn")).toBeDisabled();

    // 6. Cocher la confirmation explicite et soumettre -> Gate PASS + Jira EXECUTED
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

    // 7. Survie au F5 à froid après éviction RAM + purge du stockage navigateur
    await reloadColdFromPg(page);
    await expect(page.getByTestId("gates-adaptive-human-review-section")).toBeVisible({
      timeout: 30000,
    });
    await expect(page.getByTestId("gates-human-evaluation-status-badge")).toHaveAttribute(
      "data-status",
      "PASS",
      { timeout: 20000 },
    );
    // Verify personal-workspace isolation on /spaces/$personalWsId/reviews
    const personalWsId = await resolveDefaultWorkspaceId(page);
    if (personalWsId && personalWsId !== ws.id) {
      await selectWorkspaceInSidebar(page, { workspaceId: personalWsId, workspaceName: "Mon espace" });
      await page.goto(`/spaces/${encodeURIComponent(personalWsId)}/reviews`);
      await expect(page.getByTestId("gates-adaptive-human-review-section")).toBeVisible({
        timeout: 20000,
      });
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
