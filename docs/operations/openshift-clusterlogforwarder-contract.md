# OpenShift Logging Platform Integration Contract (`OPS-OPENSHIFT-LOGGING-01`)

- **Contract ID**: `OPS-OPENSHIFT-LOGGING-01`
- **Architecture References**: `AD-9`, `AD-12`, `AD-19`, `AD-23` (`AD-23.8`), `FR-28`, `NFR-OBS-1`, `NFR-SEC-1`, `NFR-SEC-4`, `Story 7.0c`
- **Target Platform**: OpenShift Container Platform (`SCC restricted`), OpenShift Logging (`ClusterLogForwarder` `5.9+` / `6.0`), enterprise Elasticsearch / OpenSearch, OpenTelemetry Collector / Tempo.

---

## 1. Overview & 12-Factor Principles

ORCIA containers (`api`, `worker-orchestration`, `worker-indexing`, `trigger-dispatcher`, `sandbox-runner`, `web`) run under the **OpenShift SCC `restricted`** profile:
- Arbitrary non-root UID/GID dynamically assigned by OpenShift (`runAsNonRoot: true`, with no hardcoded `runAsUser` or `fsGroup` in manifests).
- Read-only root filesystem (`readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`).
- No technical log files or local state are written to disk: **100% of logs** are emitted as **single-line JSON (ECS schema)** to `stdout`, with only temporary directories mounted on in-memory `tmpfs` (`emptyDir` on `/tmp`).
- The `livenessProbe` (`GET /api/v1/health`) and `readinessProbe` (`GET /ready`) endpoints respond in `< 100 ms` without heavy SQL queries, and HTTP `< 400` probe responses are filtered out by `HealthProbeLogFilter` to avoid indexing noise.

---

## 2. The 4 Platform Contractual Commitments (`Story 7.0c` / `AD-23.8`)

### Commitment 1 — Enabling `structuredTypeKey` on `ClusterLogForwarder`
The OpenShift Platform team enables native JSON parsing on the `ClusterLogForwarder` pipeline (`logging.openshift.io/v1` / `observability.openshift.io/v1`) for pods in the ORCIA namespace so ECS attributes emitted on `stdout` (`timestamp`, `level`, `logger`, `message`, `service`, `env`, `version`, `trace_id`, `span_id`, `workspace_id`, `run_id`, `step_id`, `ctx`, `exception`) are preserved without plain-text re-wrapping.

```yaml
apiVersion: observability.openshift.io/v1
kind: ClusterLogForwarder
metadata:
  name: orcia-app-logs-forwarder
  namespace: openshift-logging
spec:
  outputs:
    - name: enterprise-elasticsearch
      type: elasticsearch
      elasticsearch:
        url: https://opensearch-logs.openshift-logging.svc:9200
        index: app-orcia-prod
        structuredTypeKey: orcia.ecs
```

### Commitment 2 — Scoped Read-Only Service Account / API Key for `LogSinkQueryPort`
The Platform team provisions a dedicated Elasticsearch/OpenSearch service account or API key for ORCIA:
- **Least-privilege principle**: **read-only** permissions (`read`, `view_index_metadata`) strictly scoped to the ORCIA namespace index pattern (`ORCIA_LOG_SINK_INDEX`, e.g. `app-orcia-*`), with no write, delete, or cluster administration permissions.
- **Secure transport**: the token/key is injected outside Git via an OpenShift `Secret` (`orcia-runtime-secrets-template` / ExternalSecrets) and resolved through `SecretProviderPort` (`SecretRef`) in `LogSinkQueryPort`.

### Commitment 3 — Controlled Egress `NetworkPolicy`
The ORCIA namespace `NetworkPolicy` (`infra/k8s/base/networkpolicy-sandbox-runner.yaml` and `infra/k8s/base/networkpolicy-runtime-egress.yaml`) enforces strict isolation:
1. **`orcia-sandbox-runner-isolation`**: `egress: []` (no outbound network traffic allowed from `sandbox-runner`, zero Podman-in-Pod / nested containers, ingress restricted to `api` and `worker-orchestration` on TCP port `8096`).
2. **`orcia-runtime-controlled-egress`**: explicitly allows outbound traffic from `api` and workers to:
   - Enterprise Elasticsearch / OpenSearch (`TCP 9200`) for `LogSinkQueryPort`,
   - Enterprise OpenTelemetry Collector / Tempo (`TCP 4317` gRPC / `TCP 4318` HTTP OTLP) for distributed traces (`OTEL_EXPORTER_OTLP_ENDPOINT`),
   - The internal data plane (PostgreSQL 18 `5432`, Redis `6379`, SeaweedFS `9000`, `sandbox-runner` `8096`, DNS `53`).

### Commitment 4 — Mandatory Pre-Emission Secret Masking (`NFR-SEC-4`)
Because `stdout` logs traverse the platform network toward the centralized log sink:
- No plaintext secret may ever leave the pod: the `structlog` pipeline (`mask_secrets_processor`, `scrub_sensitive_text`, `scrub_sensitive_dict`) systematically masks `Authorization: Bearer ...` / `Basic ...` headers, JWTs (`eyJ...`), API keys (`sk-...`), PATs (`ghp_...`, `pat_...`), `SecretRef(...)`, `ORCIA_BOOTSTRAP_TOKEN`, sensitive fields (`password`, `secret`, `token`, `api_key`, etc.), exceptions, and values registered via `register_sensitive_secret_value()` before writing to `stdout`.
- Sensitive deployment variables never appear in plaintext in `infra/k8s/base/configmap.yaml` or `secret-template.yaml`.
