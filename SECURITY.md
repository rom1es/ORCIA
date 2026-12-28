# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `0.1.x` | Yes |

## Reporting a Vulnerability

If you discover a security vulnerability in **ORCIA**, please do **not** open a public issue or pull request.

1. Submit a private report through **GitHub Security Advisories**:
   https://github.com/rom1es/ORCIA/security/advisories/new
2. Include a clear description of the issue, affected version/commit, reproduction steps or proof of concept, and potential impact.
3. Maintainers aim to acknowledge private reports within **72 hours**, confirm severity and scope, and coordinate a remediation timeline and public advisory once a fix is ready.

## Key Security Boundaries

ORCIA enforces defense-in-depth across the following trust boundaries:

- **Authentication & Sessions:** Exclusive Local (Argon2id + optional MFA via TOTP/Email OTP) or OIDC SSO authentication with `HttpOnly`, `Secure`, `SameSite=Strict` session cookies.
- **Authorization & Isolation:** Hierarchical 7-role RBAC/ABAC across Platform, Business Unit, Team, and Workspace scopes; strict server-side access checks on every route and data source.
- **Secret Management:** Connector credentials, PATs, and API keys are encrypted at rest (AES-256-GCM) with secret-canary scrubbing across logs, outbox events, and audit records.
- **SSRF & Outbound Network Guards:** AI model endpoints and external connectors validate target URIs to block unauthorized internal network access.
- **Bimodal Sandbox Isolation:** Untrusted scripts and deterministic validation gates run inside out-of-process sandboxes (Wasmtime Tier 1 / network-isolated containers Tier 2).
- **External Write Governance:** Writes to external systems (such as Jira or Confluence) are staged as drafts and require explicit human approval before execution.
