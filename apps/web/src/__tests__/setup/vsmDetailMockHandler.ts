import { INITIAL_VSM_SPEC } from "../../features/processes/processStudioV2Data";
import { jsonResponse, problemResponse } from "./mockBackendState";

export function handleVsmDetailMockRoute(params: {
  readonly path: string;
  readonly method: string;
}): Response | null {
  const { path, method } = params;
  const vsmMatch = /^\/api\/v1\/vsm\/([^/]+)$/.exec(path);
  if (!vsmMatch || method !== "GET") return null;

  const vsmId = decodeURIComponent(vsmMatch[1] ?? "");
  if (
    vsmId !== "vsm-portal-core-idea-to-prod" &&
    vsmId !== "vsm-sdlc-idea-to-prod" &&
    vsmId !== INITIAL_VSM_SPEC.id
  ) {
    return problemResponse(
      404,
      "ERR_RESOURCE_NOT_FOUND",
      "Ressource introuvable",
      `La chaîne de valeur '${vsmId}' est absente.`,
      path,
    );
  }

  return jsonResponse({
    id: vsmId,
    slug: vsmId,
    title: INITIAL_VSM_SPEC.title,
    subtitle: INITIAL_VSM_SPEC.subtitle,
    source_note: "SDLC",
    guiding_principle: "Human in the loop",
    tools_note: "",
    pack_id: "orcia-pack-sdlc",
    knowledge_foundation: {
      title: INITIAL_VSM_SPEC.knowledge_base.title,
      summary: INITIAL_VSM_SPEC.knowledge_base.description,
    },
    phases: [],
    opportunities: {},
    agents_catalog: {},
    nodes: [],
  });
}
