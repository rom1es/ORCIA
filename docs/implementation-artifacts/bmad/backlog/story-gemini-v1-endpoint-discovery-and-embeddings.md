---
id: 7
type: story
title: "Support Gemini /v1 endpoint in AI Models Hub discovery, embeddings, and connection probes"
parent: backlog
covers: [CAP-076, CAP-190]
invariants: [AD-19, AD-21, AD-24]
context:
  - docs/architecture/ARCHITECTURE-SPINE.md
  - docs/product/capabilities-index.md
  - docs/implementation-artifacts/bmad/backlog/analysis-gemini-v1-endpoint-discovery-and-embeddings.md
after: []
refined: true
hitl: false
risk: medium
---

# Support Gemini /v1 endpoint in AI Models Hub discovery, embeddings, and connection probes

## Description

Entering `https://generativelanguage.googleapis.com/v1` in the AI Models Hub must succeed end-to-end across model discovery, 1024-dimension embeddings, and connection tests without duplicating `/v1beta`. Existing behavior for `/v1beta`, `/v1beta/openai`, and bare-host Gemini endpoints must remain intact.

## Requirements

- **REQ-01 — Gemini v1 model discovery:** WHEN an administrator discovers models on a Gemini `/v1` endpoint, the discovery service shall query `/v1/models` with `x-goog-api-key`.
- **REQ-02 — Gemini v1beta and bare-host compatibility:** WHEN an administrator discovers models on a bare Gemini host or `/v1beta` endpoint, the discovery service shall query `/v1beta/models` without duplicating segments.
- **REQ-03 — Gemini native discovery fallback:** WHEN a discovery request targets a native Gemini endpoint without `/openai`, the discovery router shall select the Gemini native dialect.
- **REQ-04 — Gemini v1 embeddings:** WHEN the embedding adapter embeds text on a Gemini `/v1` endpoint, the adapter shall post to `/v1/models/<model>:batchEmbedContents` requesting 1024 dimensions.
- **REQ-05 — Gemini v1 connection probes:** WHEN an administrator tests a Gemini `/v1` chat or embedding model, the connection tester shall probe `/v1/models/<model>` without inserting `/v1beta`.
- **REQ-06 — Mode B toggle state:** WHEN the user enters a native Gemini `/v1` or `/v1beta` URL, the AI Models Hub shall mark Mode B pressed.
- **REQ-07 — Discovery 404 and SSRF rejection:** IF a Gemini discovery endpoint returns HTTP 404 or fails SSRF validation, THEN the API shall return the canonical RFC 9457 error.

## Invariants & Boundaries

- Binding invariants: `AD-19` (hexagonal DAG, zero SDKs in ports), `AD-21` (DNS-pinned SSRF guard), `AD-24` (0-token discovery, real probes, 1024-dim embeddings).
- Must not change: `/v1beta` default for bare Gemini hosts, `/v1beta/openai` OpenAI-compatible routing, Anthropic/OpenAI/Ollama discovery and embeddings, and strict 1024-dim finite-float vector validation.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 | `endpoint_uri="https://generativelanguage.googleapis.com/v1"`, `protocol_mode="gemini_native"` | `GET /v1/models` with `x-goog-api-key` returns parsed models | Unit test (`HTTPX MockTransport`) |
| REQ-02 | `endpoint_uri="https://generativelanguage.googleapis.com"` or `.../v1beta` | `GET /v1beta/models` with zero duplicate version path | Unit test (`HTTPX MockTransport`) |
| REQ-03 | `endpoint_uri="https://generativelanguage.googleapis.com/v1"`, default `protocol_mode` | Routed to Gemini native discovery with `x-goog-api-key` | Unit test (`HTTPX MockTransport`) |
| REQ-04 | `HttpxGeminiNativeEmbeddingAdapter` on `.../v1` | `POST /v1/models/<model>:batchEmbedContents` with `outputDimensionality=1024` | Unit test (`HTTPX MockTransport`) |
| REQ-05 | Chat and embedding connection test on `.../v1` | Probes `.../v1/models/<model>:generateContent` and `:batchEmbedContents` | Unit test (`HTTPX MockTransport`) |
| REQ-06 | Enter `https://generativelanguage.googleapis.com/v1` in AI Models Hub modal | Mode B button `aria-pressed="true"` | Frontend unit test (Vitest) |
| REQ-07 | Upstream returns `404` or SSRF-blocked host | Canonical RFC 9457 error (`ERR_MODEL_DISCOVERY_NOT_SUPPORTED` / `422`) | Unit test |

Verify: Running the scoped Python and Vitest AI Models Hub suites passes with zero regressions across `/v1`, `/v1beta`, and `/v1beta/openai`.

## References

- architecture — `docs/architecture/ARCHITECTURE-SPINE.md` (`AD-19`, `AD-21`, `AD-24`)
- capabilities — `docs/product/capabilities-index.md` (`CAP-076`, `CAP-190`)
- analysis — `docs/implementation-artifacts/bmad/backlog/analysis-gemini-v1-endpoint-discovery-and-embeddings.md`

## Notes

- Open question: Whether `build_gemini_native_request_body()` should omit or retry without `generationConfig.thinkingConfig` when targeting `/v1` if strict `/v1` models reject `thinkingConfig` with HTTP 400.
- Assumption: Google's Gemini Interactions API remains `/v1beta`-only; `/v1` models requiring Interactions API are out of scope unless `/v1beta/interactions` override is explicitly requested.
