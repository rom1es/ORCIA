"""Story 17.4 — Vertical HTTP -> PostgreSQL 18 Integration Tests for Connectors & RAG.

Verifies against a real `pgvector/pgvector:pg18` testcontainer:
1. Alembic revision `20261111_1704` (`upgrade head` -> `downgrade 20261111_1703` -> `upgrade head`).
2. Zero workspace pollution when managing enterprise connectors.
3. SSRF prevention (`422 ERR_UNSAFE_CONNECTOR_ENDPOINT_URL`) on cloud metadata IPs.
4. Read-only observer guard (`403 ERR_OBSERVER_MODE_READ_ONLY`).
5. AES-256-GCM cipher in PostgreSQL 18 with canary secret absence in JSON payloads.
6. User passthrough tokens (`PUT`, `GET`, `DELETE`) and FinOps profile.
7. RAG Referent dynamic health cycle (`ACTIVE` -> `PAUSED_REFERENT_RENEWAL_REQUIRED` -> `ACTIVE`).
"""

from __future__ import annotations

import base64
import subprocess
from collections.abc import Callable
from pathlib import Path
from uuid import UUID

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_kernel.ids import new_uuid7_str

REPO_ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def database_url(isolated_worker_pg18_env: SharedIntegrationTopology) -> str:
    return isolated_worker_pg18_env.async_database_url


@pytest.fixture
def app_client_factory(
    database_url: str, monkeypatch: pytest.MonkeyPatch
) -> Callable[[], AsyncClient]:
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("ORCIA_ENV_FILE", str(REPO_ROOT / ".orcia-run" / "does-not-exist.env"))
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-17-4-jwt-secret-0001")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-17-4-vault-key-0001")
    monkeypatch.setenv("ORCIA_ENABLE_PG_SESSION_MAKER", "1")
    monkeypatch.delenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", raising=False)
    from orcia_api.dependencies.core_and_lifespan import initialize_app_services
    from orcia_api.main import create_app

    def _build_client() -> AsyncClient:
        app = create_app()
        initialize_app_services(app)
        return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")

    return _build_client


@pytest.mark.asyncio
async def test_connectors_passthrough_and_rag_referent_postgres18(
    database_url: str,
    app_client_factory: Callable[[], AsyncClient],
) -> None:
    headers_admin = {"X-Orcia-Persona": "karim"}
    headers_observer = {
        "X-Orcia-Persona": "sarah",
        "X-Orcia-Access-Mode": "READ_ONLY_OBSERVER",
    }
    engine = create_async_engine(database_url)
    user_admin_id = UUID(new_uuid7_str())
    ws_id = UUID(new_uuid7_str())

    async with engine.begin() as conn:
        await conn.execute(sa.text("DELETE FROM workspace_datasources"))
        await conn.execute(sa.text("DELETE FROM user_connector_passthrough_tokens"))
        await conn.execute(sa.text("DELETE FROM enterprise_connectors"))
        await conn.execute(sa.text("DELETE FROM workspaces"))
        await conn.execute(sa.text("DELETE FROM iam_accounts"))
        await conn.execute(sa.text("DELETE FROM users"))

        # Root org unit
        root_ou = (
            await conn.execute(
                sa.text("SELECT id FROM org_units WHERE unit_type = 'ENTERPRISE' LIMIT 1")
            )
        ).scalar()
        if root_ou is None:
            root_ou = UUID(new_uuid7_str())
            await conn.execute(
                sa.text(
                    "INSERT INTO org_units (id, slug, name, unit_type, parent_id) "
                    "VALUES (:id, 'orcia-root', 'ORCIA Enterprise', 'ENTERPRISE', NULL)"
                ),
                {"id": root_ou},
            )

        # Admin user
        await conn.execute(
            sa.text(
                "INSERT INTO users ("
                "  id, email, display_name, auth_mode, human_profile_archetype, "
                "  platform_role, primary_org_unit_id, is_active"
                ") VALUES ("
                "  :id, 'karim.admin@orcia.io', 'Karim Admin', 'LOCAL', 'SECOPS', "
                "  'PLATFORM_ADMIN', :ou_id, TRUE"
                ")"
            ),
            {"id": user_admin_id, "ou_id": root_ou},
        )

        # Workspace
        await conn.execute(
            sa.text(
                "INSERT INTO workspaces (id, slug, name, owner_org_unit_id) "
                "VALUES (:id, 'test-rag-ws', 'Test RAG WS', :ou_id)"
            ),
            {"id": ws_id, "ou_id": root_ou},
        )

    async with app_client_factory() as client:
        # 1. SSRF Guard test (422 ERR_UNSAFE_CONNECTOR_ENDPOINT_URL on cloud metadata)
        ssrf_res = await client.post(
            "/api/v1/settings/connectors",
            headers=headers_admin,
            json={
                "name": "Cloud Metadata Exploit",
                "connector_kind": "JIRA",
                "base_url": "http://169.254.169.254/latest/meta-data",
                "auth_mode": "OAUTH2_PASSTHROUGH",
            },
        )
        assert ssrf_res.status_code == 422
        assert ssrf_res.json()["error_code"] == "ERR_UNSAFE_CONNECTOR_ENDPOINT_URL"

        # 2. Observer Mode Guard test (403 ERR_OBSERVER_MODE_READ_ONLY)
        obs_res = await client.post(
            "/api/v1/settings/connectors",
            headers=headers_observer,
            json={
                "name": "Jira Corp Internal",
                "connector_kind": "JIRA",
                "base_url": "https://jira.corp.internal/rest/api",
                "auth_mode": "PERSONAL_ACCESS_TOKEN",
            },
        )
        assert obs_res.status_code == 403
        assert obs_res.json()["error_code"] == "ERR_OBSERVER_MODE_READ_ONLY"

        # 3. Create Connector with canary secret & verify 0 workspace pollution
        async with engine.connect() as conn:
            ws_count_before = (
                await conn.execute(sa.text("SELECT count(*) FROM workspaces"))
            ).scalar()

        canary_secret = "CANARY_SECRET_SUPER_CONFIDENTIAL_12345"  # pragma: allowlist secret
        create_res = await client.post(
            "/api/v1/settings/connectors",
            headers=headers_admin,
            json={
                "name": "Jira Corp Internal",
                "connector_kind": "JIRA",
                "base_url": "https://jira.corp.internal/rest/api",
                "auth_mode": "PERSONAL_ACCESS_TOKEN",
                "admin_secret_value": canary_secret,
                "enabled": True,
            },
        )
        assert create_res.status_code == 201, create_res.text
        conn_data = create_res.json()
        connector_id = conn_data["id"]

        # Secret is NEVER leaked in JSON response
        assert canary_secret not in create_res.text
        assert conn_data["admin_secret_status"]["configured"] is True
        assert conn_data["admin_secret_status"]["fingerprint"].startswith("sha256:")

        # Verify zero workspace pollution
        async with engine.connect() as conn:
            ws_count_after = (
                await conn.execute(sa.text("SELECT count(*) FROM workspaces"))
            ).scalar()
            assert ws_count_after == ws_count_before

            # Verify PostgreSQL 18 AES-256-GCM ciphertext
            db_conn = (
                await conn.execute(
                    sa.text(
                        "SELECT encrypted_admin_secret, admin_secret_fingerprint "
                        "FROM enterprise_connectors WHERE id = :id"
                    ),
                    {"id": UUID(connector_id)},
                )
            ).one()
            assert ":" in db_conn[0]
            assert canary_secret not in db_conn[0]
            assert db_conn[1] == conn_data["admin_secret_status"]["fingerprint"]

        # 4. User account profile & Passthrough token lifecycle
        prof_res = await client.get("/api/v1/users/me/account-profile", headers=headers_admin)
        assert prof_res.status_code == 200, prof_res.text
        profile = prof_res.json()
        assert profile["email"] == "karim.admin@orcia.io"
        assert "roles" in profile
        assert "teams" in profile

        # Observer cannot store token
        obs_token_res = await client.put(
            f"/api/v1/users/me/passthrough-tokens/{connector_id}",
            headers=headers_observer,
            json={"secret_value": "OBSERVER_TOKEN"},  # pragma: allowlist secret
        )
        assert obs_token_res.status_code == 403

        # Upsert personal passthrough token
        canary_user_token = "CANARY_USER_TOKEN_PAT_9876543210"  # pragma: allowlist secret
        put_token_res = await client.put(
            f"/api/v1/users/me/passthrough-tokens/{connector_id}",
            headers=headers_admin,
            json={
                "secret_value": canary_user_token,
                "external_author_login": "karim_jira",
            },
        )
        assert put_token_res.status_code == 200, put_token_res.text
        token_data = put_token_res.json()
        assert canary_user_token not in put_token_res.text
        assert token_data["connected"] is True
        assert token_data["external_author_login"] == "karim_jira"
        assert token_data["secret_status"]["configured"] is True

        # Verify token in DB
        async with engine.connect() as conn:
            db_tok = (
                await conn.execute(
                    sa.text(
                        "SELECT encrypted_token, external_author_login, status "
                        "FROM user_connector_passthrough_tokens "
                        "WHERE connector_id = :cid AND user_id = :uid"
                    ),
                    {"cid": UUID(connector_id), "uid": "karim.admin@orcia.io"},
                )
            ).one()
            assert ":" in db_tok[0]
            assert canary_user_token not in db_tok[0]
            assert db_tok[1] == "karim_jira"
            assert db_tok[2] == "ACTIVE"

        # List tokens
        tokens_list_res = await client.get(
            "/api/v1/users/me/passthrough-tokens", headers=headers_admin
        )
        assert tokens_list_res.status_code == 200
        active_tokens = tokens_list_res.json()["items"]
        assert len(active_tokens) == 1
        assert active_tokens[0]["connected"] is True
        assert active_tokens[0]["external_author_login"] == "karim_jira"

        # 5. Workspace Datasources & Dynamic RAG Health Cycle
        # Seed active GLOBAL embedding model required by AD-24 for WORK_TRACKER sources
        emb_res = await client.post(
            "/api/v1/settings/ai-models/mappings",
            headers=headers_admin,
            json={
                "scope_level": "GLOBAL",
                "display_name": "Story 17.4 Embeddings",
                "inference_tier": "simple",
                "effort": "balanced",
                "provider_slug": "openai",
                "model_family": "OpenAI",
                "model_name": "text-embedding-3-small",
                "endpoint_uri": "https://api.openai.com/v1",
                "auth_mode": "none_local",
                "protocol_mode": "openai_compatible",
                "usage": "embedding",
            },
        )
        assert emb_res.status_code in (200, 201), emb_res.text

        # 5a. Service Account Mode -> ACTIVE
        ds_sa_res = await client.post(
            f"/api/v1/workspaces/{ws_id}/datasources",
            headers=headers_admin,
            json={
                "alias": "jira-crawler-sa",
                "scheme": "jira",
                "uri": "https://jira.corp.internal/crawler",
                "connector_id": connector_id,
                "sync_identity_mode": "SERVICE_ACCOUNT",
                "service_account_id": "sa-jira-crawler",
            },
        )
        assert ds_sa_res.status_code == 201, ds_sa_res.text
        ds_sa = ds_sa_res.json()
        assert ds_sa["sync_status"] == "ACTIVE"
        assert ds_sa["service_account_id"] == "sa-jira-crawler"

        # 5b. Referent User Mode with active token -> ACTIVE
        ds_ref_res = await client.post(
            f"/api/v1/workspaces/{ws_id}/datasources",
            headers=headers_admin,
            json={
                "alias": "jira-team-ref",
                "scheme": "jira",
                "uri": "https://jira.corp.internal/team-ref",
                "connector_id": connector_id,
                "sync_identity_mode": "TEAM_REFERENT_USER",
                "referent_user_id": "karim.admin@orcia.io",
            },
        )
        assert ds_ref_res.status_code == 201, ds_ref_res.text
        ds_ref = ds_ref_res.json()
        assert ds_ref["sync_status"] == "ACTIVE"
        assert ds_ref["referent_user_id"] == "karim.admin@orcia.io"

        # 5b-bis. SOURCE_CODE with codegraph_enabled + TEAM_REFERENT_USER -> ACTIVE & READY
        ds_code_ref_res = await client.post(
            f"/api/v1/workspaces/{ws_id}/datasources",
            headers=headers_admin,
            json={
                "alias": "git-code-team-ref",
                "scheme": "git",
                "uri": "https://github.com/orcia/code-team-ref.git",
                "source_nature": "SOURCE_CODE",
                "connector_id": connector_id,
                "sync_identity_mode": "TEAM_REFERENT_USER",
                "referent_user_id": "karim.admin@orcia.io",
                "codegraph_enabled": True,
                "codegraph_auth_mode": "SERVICE_ACCOUNT",
            },
        )
        assert ds_code_ref_res.status_code == 201, ds_code_ref_res.text
        ds_code_ref = ds_code_ref_res.json()
        assert ds_code_ref["sync_status"] == "ACTIVE"
        assert ds_code_ref["codegraph_status"] == "INDEXING"

        # 5c. Revoke passthrough token -> Referent Datasource drops to PAUSED
        del_tok_res = await client.delete(
            f"/api/v1/users/me/passthrough-tokens/{connector_id}", headers=headers_admin
        )
        assert del_tok_res.status_code == 200
        assert del_tok_res.json()["revoked"] is True

        # Re-check datasources health dynamically
        list_ds_res = await client.get(
            f"/api/v1/workspaces/{ws_id}/datasources", headers=headers_admin
        )
        assert list_ds_res.status_code == 200
        ds_items = {d["id"]: d for d in list_ds_res.json()["items"]}

        # Service Account remains ACTIVE
        assert ds_items[ds_sa["id"]]["sync_status"] == "ACTIVE"

        # Referent datasource is now PAUSED
        paused_item = ds_items[ds_ref["id"]]
        assert paused_item["sync_status"] == "PAUSED_REFERENT_RENEWAL_REQUIRED"
        assert paused_item["sync_status_reason"] == "REFERENT_TOKEN_MISSING"

        # INV-4: SOURCE_CODE referent datasource also projects PAUSED codegraph_status (never READY)
        paused_code_item = ds_items[ds_code_ref["id"]]
        assert paused_code_item["sync_status"] == "PAUSED_REFERENT_RENEWAL_REQUIRED"
        assert paused_code_item["codegraph_status"] == "PAUSED_REFERENT_RENEWAL_REQUIRED"
        assert paused_code_item["codegraph_status_reason"] == "REFERENT_TOKEN_MISSING"

        # 5d. Renew Referent inline via PATCH (or reinstate token)
        # Re-upsert token
        await client.put(
            f"/api/v1/users/me/passthrough-tokens/{connector_id}",
            headers=headers_admin,
            json={"secret_value": "NEW_CANARY_TOKEN"},  # pragma: allowlist secret
        )

        # Datasource auto-recovers to ACTIVE
        list_ds_recheck = await client.get(
            f"/api/v1/workspaces/{ws_id}/datasources", headers=headers_admin
        )
        assert list_ds_recheck.status_code == 200
        recheck_items = {d["id"]: d for d in list_ds_recheck.json()["items"]}
        assert recheck_items[ds_ref["id"]]["sync_status"] == "ACTIVE"
        assert recheck_items[ds_code_ref["id"]]["sync_status"] == "ACTIVE"
        assert recheck_items[ds_code_ref["id"]]["codegraph_status"] == "INDEXING"

    await engine.dispose()


@pytest.mark.asyncio
async def test_alembic_321_github_connector_ssh_deploy_keys_and_probe_postgres18(
    database_url: str,
    app_client_factory: Callable[[], AsyncClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify Alembic 20261212_321 reversibility + PG18 GITHUB, Ed25519 keys & Git probe."""
    alembic_bin = str(REPO_ROOT / ".venv/bin/alembic")
    env = {
        "PATH": "/usr/bin:/bin",
        "DATABASE_URL": database_url,
        "ORCIA_ENV_FILE": str(REPO_ROOT / ".orcia-run" / "does-not-exist.env"),
    }
    heads_out = subprocess.run(
        [alembic_bin, "-c", "infra/migrations/alembic.ini", "heads"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    assert len([line for line in heads_out.splitlines() if line.strip()]) == 1
    history_out = subprocess.run(
        [alembic_bin, "-c", "infra/migrations/alembic.ini", "history"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "0001_initial_schema" in history_out

    subprocess.run(
        [alembic_bin, "-c", "infra/migrations/alembic.ini", "downgrade", "base"],
        cwd=REPO_ROOT,
        env=env,
        check=True,
    )
    engine = create_async_engine(database_url)

    async def _col_names(table: str) -> set[str]:
        async with engine.connect() as conn:
            rows = (
                await conn.execute(
                    sa.text(
                        "SELECT column_name FROM information_schema.columns WHERE table_name = :tbl"
                    ),
                    {"tbl": table},
                )
            ).scalars()
            return set(rows.all())

    async def _constraint_defs() -> str:
        async with engine.connect() as conn:
            rows = (
                await conn.execute(
                    sa.text(
                        "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
                        "WHERE conrelid = 'enterprise_connectors'::regclass AND contype = 'c'"
                    )
                )
            ).scalars()
            return "\n".join(rows.all())

    try:
        async with engine.connect() as conn:
            ent_reg = (
                await conn.execute(sa.text("SELECT to_regclass('public.enterprise_connectors')"))
            ).scalar()
            ws_ds_reg = (
                await conn.execute(sa.text("SELECT to_regclass('public.workspace_datasources')"))
            ).scalar()
            scheme_reg = (
                await conn.execute(sa.text("SELECT to_regclass('public.connector_schemes')"))
            ).scalar()
            ver_cnt = (await conn.execute(sa.text("SELECT COUNT(*) FROM alembic_version"))).scalar()
            assert ent_reg is None
            assert ws_ds_reg is None
            assert scheme_reg is None
            assert ver_cnt == 0

        subprocess.run(
            [alembic_bin, "-c", "infra/migrations/alembic.ini", "upgrade", "head"],
            cwd=REPO_ROOT,
            env=env,
            check=True,
        )

        async with engine.begin() as conn:
            ec_cols_up = await _col_names("enterprise_connectors")
            ds_cols_up = await _col_names("workspace_datasources")
            for expected_col in (
                "encrypted_ssh_private_key",
                "ssh_public_key",
                "ssh_key_fingerprint",
                "ssh_key_updated_at",
            ):
                assert expected_col in ec_cols_up
                assert expected_col in ds_cols_up

            constraints = await _constraint_defs()
            assert "GITHUB" in constraints
            assert "SSH_DEPLOY_KEY" in constraints
            gh_scheme_row = (
                await conn.execute(
                    sa.text(
                        "SELECT id::text, is_active FROM connector_schemes WHERE scheme = 'github'"
                    )
                )
            ).one()
            assert gh_scheme_row[0] == "0192c4e0-0000-7000-8000-00000000c009"
            assert gh_scheme_row[1] is True

            await conn.execute(sa.text("DELETE FROM workspace_datasources"))
            await conn.execute(sa.text("DELETE FROM enterprise_connectors"))
            await conn.execute(sa.text("DELETE FROM workspaces"))
            await conn.execute(sa.text("DELETE FROM users"))
            root_ou = (
                await conn.execute(
                    sa.text("SELECT id FROM org_units WHERE unit_type = 'ENTERPRISE' LIMIT 1")
                )
            ).scalar()
            if root_ou is None:
                root_ou = UUID(new_uuid7_str())
                await conn.execute(
                    sa.text(
                        "INSERT INTO org_units (id, slug, name, unit_type, parent_id) "
                        "VALUES (:id, 'orcia-root', 'ORCIA Enterprise', 'ENTERPRISE', NULL)"
                    ),
                    {"id": root_ou},
                )
            user_admin_id = UUID(new_uuid7_str())
            ws_id = UUID(new_uuid7_str())
            await conn.execute(
                sa.text(
                    "INSERT INTO users ("
                    "  id, email, display_name, auth_mode, human_profile_archetype, "
                    "  platform_role, primary_org_unit_id, is_active"
                    ") VALUES ("
                    "  :id, 'karim.admin@orcia.io', 'Karim Admin', 'LOCAL', 'SECOPS', "
                    "  'PLATFORM_ADMIN', :ou_id, TRUE"
                    ")"
                ),
                {"id": user_admin_id, "ou_id": root_ou},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO workspaces (id, slug, name, owner_org_unit_id) "
                    "VALUES (:id, 'test-github-ws', 'Test GitHub WS', :ou_id)"
                ),
                {"id": ws_id, "ou_id": root_ou},
            )

        recorded_envs: list[dict[str, str]] = []
        fake_sha = "0123456789abcdef0123456789abcdef01234567"  # pragma: allowlist secret

        async def _fake_git_runner(
            _argv: list[str], runner_env: dict[str, str], _timeout: float
        ) -> tuple[int, str, str]:
            recorded_envs.append(dict(runner_env))
            return (0, f"{fake_sha}\trefs/heads/main\n", "")

        monkeypatch.setattr("orcia_connectors.git_probe._default_git_runner", _fake_git_runner)

        headers_admin = {"X-Orcia-Persona": "karim"}
        async with app_client_factory() as client:
            bad_gh = await client.post(
                "/api/v1/settings/connectors",
                headers=headers_admin,
                json={
                    "name": "Bad GitHub",
                    "connector_kind": "GITHUB",
                    "base_url": "",
                    "auth_mode": "SERVICE_SECRET",
                },
            )
            assert bad_gh.status_code == 422

            gh_res = await client.post(
                "/api/v1/settings/connectors",
                headers=headers_admin,
                json={
                    "name": "GitHub Org",
                    "connector_kind": "GITHUB",
                    "base_url": "",
                    "auth_mode": "SSH_DEPLOY_KEY",
                },
            )
            assert gh_res.status_code == 201, gh_res.text
            gh_conn = gh_res.json()
            assert gh_conn["connector_kind"] == "GITHUB"
            assert gh_conn["base_url"] == "https://github.com"

            ssh_res = await client.post(
                f"/api/v1/settings/connectors/{gh_conn['id']}/ssh-key",
                headers=headers_admin,
            )
            assert ssh_res.status_code == 200, ssh_res.text
            ssh_data = ssh_res.json()
            assert ssh_data["ssh_public_key"].startswith("ssh-ed25519 ")
            assert ssh_data["ssh_key_fingerprint"].startswith("SHA256:")
            assert "PRIVATE KEY" not in ssh_res.text

            list_conns_res = await client.get("/api/v1/settings/connectors", headers=headers_admin)
            assert list_conns_res.status_code == 200
            assert "PRIVATE KEY" not in list_conns_res.text
            listed_gh = next(c for c in list_conns_res.json()["items"] if c["id"] == gh_conn["id"])
            assert listed_gh["ssh_public_key"] == ssh_data["ssh_public_key"]
            assert listed_gh["ssh_key_fingerprint"] == ssh_data["ssh_key_fingerprint"]

            async with engine.connect() as conn:
                row = (
                    await conn.execute(
                        sa.text(
                            "SELECT encrypted_ssh_private_key, ssh_public_key, ssh_key_fingerprint "
                            "FROM enterprise_connectors WHERE id = :id"
                        ),
                        {"id": UUID(gh_conn["id"])},
                    )
                ).one()
                assert ":" in row[0]
                assert "OPENSSH PRIVATE KEY" not in row[0]
                assert row[1] == ssh_data["ssh_public_key"]
                assert row[2] == ssh_data["ssh_key_fingerprint"]

            probe_res = await client.post(
                f"/api/v1/settings/connectors/{gh_conn['id']}/probe",
                headers=headers_admin,
                json={"repository_uri": "git@github.com:orcia/core.git"},
            )
            assert probe_res.status_code == 200, probe_res.text
            probe_data = probe_res.json()
            assert probe_data["reachable"] is True
            assert probe_data["status_code"] == "OK"
            assert probe_data["normalized_uri"] == "ssh://git@github.com/orcia/core.git"
            assert probe_data["head_sha"] == fake_sha
            assert "GIT_SSH_COMMAND" in recorded_envs[-1]

            # PAT connector create + probe
            canary_pat = "ghp_PG18CANARYPAT1234567890"  # pragma: allowlist secret
            pat_conn_res = await client.post(
                "/api/v1/settings/connectors",
                headers=headers_admin,
                json={
                    "name": "GitHub PAT",
                    "connector_kind": "GITHUB",
                    "base_url": "",
                    "auth_mode": "PERSONAL_ACCESS_TOKEN",
                    "admin_secret_value": canary_pat,
                },
            )
            assert pat_conn_res.status_code == 201, pat_conn_res.text
            pat_conn = pat_conn_res.json()
            pat_probe_res = await client.post(
                f"/api/v1/settings/connectors/{pat_conn['id']}/probe",
                headers=headers_admin,
                json={"repository_uri": "https://github.com/orcia/core.git"},
            )
            assert pat_probe_res.status_code == 200, pat_probe_res.text
            expected_b64 = base64.b64encode(f"x-access-token:{canary_pat}".encode()).decode("ascii")
            assert recorded_envs[-1]["GIT_CONFIG_VALUE_0"] == f"Authorization: Basic {expected_b64}"

            ds_res = await client.post(
                f"/api/v1/workspaces/{ws_id}/datasources",
                headers=headers_admin,
                json={
                    "alias": "orcia-github-repo",
                    "scheme": "github",
                    "uri": "git@github.com:orcia/core.git",
                    "connector_id": gh_conn["id"],
                },
            )
            assert ds_res.status_code == 201, ds_res.text
            ds_id = ds_res.json()["id"]

            ds_ssh_res = await client.post(
                f"/api/v1/workspaces/{ws_id}/datasources/{ds_id}/ssh-key",
                headers=headers_admin,
            )
            assert ds_ssh_res.status_code == 200, ds_ssh_res.text
            ds_ssh_data = ds_ssh_res.json()
            assert ds_ssh_data["ssh_public_key"].startswith("ssh-ed25519 ")
            assert "PRIVATE KEY" not in ds_ssh_res.text

            list_ds_res = await client.get(
                f"/api/v1/workspaces/{ws_id}/datasources", headers=headers_admin
            )
            assert list_ds_res.status_code == 200
            assert "PRIVATE KEY" not in list_ds_res.text
            listed_ds = next(d for d in list_ds_res.json()["items"] if d["id"] == ds_id)
            assert listed_ds["ssh_public_key"] == ds_ssh_data["ssh_public_key"]
            assert listed_ds["ssh_key_fingerprint"] == ds_ssh_data["ssh_key_fingerprint"]

            ds_probe_res = await client.post(
                f"/api/v1/workspaces/{ws_id}/datasources/{ds_id}/probe",
                headers=headers_admin,
            )
            assert ds_probe_res.status_code == 200, ds_probe_res.text
            assert ds_probe_res.json()["reachable"] is True
            assert "GIT_SSH_COMMAND" in recorded_envs[-1]

            # Linked datasource without own SSH key inherits connector SSH key
            # and TEAM_REFERENT_USER passthrough token.
            ref_tok = "ghp_REFERENTCANARYTOKEN1234"  # pragma: allowlist secret
            put_ref_tok = await client.put(
                f"/api/v1/users/me/passthrough-tokens/{gh_conn['id']}",
                headers=headers_admin,
                json={"secret_value": ref_tok, "external_author_login": "karim"},
            )
            assert put_ref_tok.status_code == 200, put_ref_tok.text
            inh_ds_res = await client.post(
                f"/api/v1/workspaces/{ws_id}/datasources",
                headers=headers_admin,
                json={
                    "alias": "orcia-github-inherited",
                    "scheme": "github",
                    "uri": "https://github.com/orcia/inherited.git",
                    "connector_id": gh_conn["id"],
                    "sync_identity_mode": "TEAM_REFERENT_USER",
                    "referent_user_id": "karim.admin@orcia.io",
                },
            )
            assert inh_ds_res.status_code == 201, inh_ds_res.text
            inh_probe = await client.post(
                f"/api/v1/workspaces/{ws_id}/datasources/{inh_ds_res.json()['id']}/probe",
                headers=headers_admin,
            )
            assert inh_probe.status_code == 200, inh_probe.text
            assert inh_probe.json()["reachable"] is True
            assert "GIT_SSH_COMMAND" in recorded_envs[-1]
            inh_b64 = base64.b64encode(f"x-access-token:{ref_tok}".encode()).decode("ascii")
            assert recorded_envs[-1]["GIT_CONFIG_VALUE_0"] == f"Authorization: Basic {inh_b64}"

            # PATCH checks: SERVICE_SECRET -> 422, base_url="" -> https://github.com,
            # and host change preserves secrets.
            bad_patch = await client.patch(
                f"/api/v1/settings/connectors/{gh_conn['id']}",
                headers=headers_admin,
                json={"auth_mode": "SERVICE_SECRET"},
            )
            assert bad_patch.status_code == 422

            empty_patch = await client.patch(
                f"/api/v1/settings/connectors/{gh_conn['id']}",
                headers=headers_admin,
                json={"base_url": ""},
            )
            assert empty_patch.status_code == 200
            assert empty_patch.json()["base_url"] == "https://github.com"

            rebound_patch = await client.patch(
                f"/api/v1/settings/connectors/{gh_conn['id']}",
                headers=headers_admin,
                json={"base_url": "https://github.internal"},
            )
            assert rebound_patch.status_code == 200
            assert rebound_patch.json()["base_url"] == "https://github.internal"
            rebound_probe = await client.post(
                f"/api/v1/settings/connectors/{gh_conn['id']}/probe",
                headers=headers_admin,
                json={"repository_uri": "https://github.internal/orcia/core.git"},
            )
            assert rebound_probe.status_code == 200, rebound_probe.text
            assert "GIT_SSH_COMMAND" in recorded_envs[-1]
            assert recorded_envs[-1]["GIT_CONFIG_VALUE_0"] == f"Authorization: Basic {inh_b64}"

        # Populated-row downgrade -> upgrade cycle
        subprocess.run(
            [alembic_bin, "-c", "infra/migrations/alembic.ini", "downgrade", "base"],
            cwd=REPO_ROOT,
            env=env,
            check=True,
        )
        assert "ssh_public_key" not in await _col_names("enterprise_connectors")
        assert "ssh_public_key" not in await _col_names("workspace_datasources")
        subprocess.run(
            [alembic_bin, "-c", "infra/migrations/alembic.ini", "upgrade", "head"],
            cwd=REPO_ROOT,
            env=env,
            check=True,
        )
        assert "ssh_public_key" in await _col_names("enterprise_connectors")
        assert "ssh_public_key" in await _col_names("workspace_datasources")
    finally:
        await engine.dispose()
