import { buildOpenApiMockResponse } from "./generatedOpenApiMocks";
import { backendState } from "./mockBackendState";
import { epic31MockStore } from "./vitestEpic31MockState";

const MOCK_INSTALLED_BUSINESS_PACKS = [
  {
    pack_key: "orcia-pack-sdlc",
    pack_slug: "sdlc",
    title: "Ingénierie Logicielle & Cycle de Vie Produit",
    title_en: "Software Engineering & Product Lifecycle",
    version: "1.0.0",
    domain_name: "INGÉNIERIE LOGICIELLE & PRODUIT",
    description:
      "Connecteurs Git, Jira, Confluence et Nexus, processus guidés de spécification et réalisation, revues croisées et suivi de cohérence documentaire.",
    description_en:
      "Git, Jira, Confluence, and Nexus connectors, guided specification and delivery processes, cross-checked reviews, and documentation consistency tracking.",
    workflows_count: 4,
    agents_count: 6,
    is_system_pack: true,
  },
  {
    pack_key: "orcia-pack-builder",
    pack_slug: "pack-builder",
    title: "Atelier de Création & Gouvernance de Packs Métiers",
    title_en: "Business Pack Authoring & Governance Studio",
    version: "1.0.0",
    domain_name: "GOUVERNANCE & MÉTHODOLOGIE",
    description:
      "Conception guidée de nouveaux Packs métiers, simulation d'impact avant évolution, certification des règles métiers et génération de fiches d'aide.",
    description_en:
      "Guided creation of new Business Packs, impact simulation before evolution, business rule certification, and help article generation.",
    workflows_count: 5,
    agents_count: 4,
    is_system_pack: true,
  },
];

export function seedVitestActivePacks(packKeys: readonly string[]): void {
  const prev = backendState.platformSetupState ?? {};
  backendState.platformSetupState = {
    ...prev,
    packs: packKeys.map((packKey) => ({ packKey, status: "PUBLISHED" })),
  };
  const hasSdlc = packKeys.includes("orcia-pack-sdlc") || packKeys.includes("sdlc");
  if (hasSdlc) {
    for (const wsState of Object.values(epic31MockStore.wsStateMap)) {
      wsState.sdlc = {
        ...(wsState.sdlc ?? { priority_order: 2, slot_bindings: [] }),
        is_active: true,
      };
    }
  }
}

export function handleInstalledPacksRoute(params: {
  readonly path: string;
  readonly method: string;
}): Response | null {
  if (params.path === "/api/v1/pack-builder/installed-packs" && params.method === "GET") {
    return buildOpenApiMockResponse("GET /api/v1/pack-builder/installed-packs", {
      packs: MOCK_INSTALLED_BUSINESS_PACKS,
    });
  }
  return null;
}
