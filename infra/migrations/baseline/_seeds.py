"""Idempotent baseline seed statements for the initial schema."""

from __future__ import annotations

SEED_STATEMENTS: tuple[str, ...] = (
    """
    INSERT INTO connector_schemes (id, scheme, display_name, pack_name, is_active)
    VALUES
        (
            '0192c4e0-0000-7000-8000-00000000c001',
            'orcia',
            'ORCIA Native URI',
            'orcia-core',
            TRUE
        ),
        (
            '0192c4e0-0000-7000-8000-00000000c002',
            'db',
            'Relational Database Connector',
            'orcia-core',
            TRUE
        ),
        (
            '0192c4e0-0000-7000-8000-00000000c003',
            'mcp',
            'Model Context Protocol Connector',
            'orcia-core',
            TRUE
        ),
        (
            '0192c4e0-0000-7000-8000-00000000c004',
            'git',
            'Git Repository Connector',
            'orcia-pack-sdlc',
            TRUE
        ),
        (
            '0192c4e0-0000-7000-8000-00000000c005',
            'jira',
            'Jira Issue Tracker Connector',
            'orcia-pack-sdlc',
            TRUE
        ),
        (
            '0192c4e0-0000-7000-8000-00000000c006',
            'confluence',
            'Confluence Wiki Connector',
            'orcia-pack-sdlc',
            TRUE
        ),
        (
            '0192c4e0-0000-7000-8000-00000000c007',
            'nexus',
            'Nexus Artifact Repository Connector',
            'orcia-pack-sdlc',
            TRUE
        ),
        (
            '0192c4e0-0000-7000-8000-00000000c008',
            'pack',
            'Pack Déclaratif ORCIA (orcia://packs/)',
            'core',
            TRUE
        ),
        (
            '0192c4e0-0000-7000-8000-00000000c009',
            'github',
            'GitHub Repository Connector',
            'orcia-pack-sdlc',
            TRUE
        )
    ON CONFLICT (scheme) DO UPDATE
    SET display_name = EXCLUDED.display_name,
        pack_name = EXCLUDED.pack_name,
        is_active = EXCLUDED.is_active;
    """,
    """
    INSERT INTO platform_auth_settings (
        singleton_key,
        auth_mode,
        two_factor_mode,
        oidc_scopes,
        boot_epoch
    )
    VALUES (
        'GLOBAL',
        'LOCAL',
        'NONE',
        'openid profile email',
        gen_random_uuid()
    )
    ON CONFLICT (singleton_key) DO NOTHING;
    """,
)
