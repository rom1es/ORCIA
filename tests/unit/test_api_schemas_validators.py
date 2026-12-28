"""Unit tests for executable helpers, defaults, and coverage visibility in `orcia_api.schemas`."""

from __future__ import annotations

import os
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from pydantic import ValidationError

from orcia_api.schemas._shell_locales import get_shell_scope_copy
from orcia_api.schemas.settings_and_studio import (
    DelegateGrantRequest,
    EvaluateResourceAccessRequest,
    OutboxReplayRequest,
    PatchPlatformSettingRequest,
    _default_delegate_verbs,
)
from orcia_api.schemas.shell import HumanProfileBadge, build_default_shell_navigation

pytestmark = pytest.mark.story("AD17-02")
REPO_ROOT = Path(__file__).resolve().parents[2]


def test_shell_locales_and_navigation_builder_behavior() -> None:
    """Exercise executable branch paths in `_shell_locales.py` and `shell.py`."""
    fr_copy = get_shell_scope_copy()
    assert fr_copy["scope_global"] == "Plateforme Globale ORCIA"
    assert get_shell_scope_copy("fr")["scope_ws"] == "Workspace Solution ORCIA Core"

    en_copy = get_shell_scope_copy("EN-US")
    assert en_copy["scope_global"] == "ORCIA Global Platform"
    assert get_shell_scope_copy("de")["scope_team"] == fr_copy["scope_team"]

    nav = build_default_shell_navigation(
        "a" * 32,
        enabled_modules={"finops": False, "bootstrap": False},
    )
    assert nav.active_scope_id == "scope-ws-orcia"
    assert len(nav.scopes) == 4
    assert len(nav.modules) == 8
    enabled_by_key = {m.key: m.enabled for m in nav.modules}
    assert enabled_by_key["finops"] is False
    assert enabled_by_key["bootstrap"] is False
    assert enabled_by_key["cockpit"] is True
    assert nav.human_profile.archetype_key == "TECH_LEAD"

    custom_profile = HumanProfileBadge(
        archetype_key="ARCHITECT",
        display_name="Architecte",
        access_mode="READ_ONLY_OBSERVER",
    )
    nav_custom = build_default_shell_navigation("b" * 32, human_profile=custom_profile)
    assert nav_custom.human_profile.archetype_key == "ARCHITECT"

    with pytest.raises(ValidationError):
        build_default_shell_navigation("short-trace")


def test_settings_and_studio_schema_defaults_and_bounds() -> None:
    """Exercise default factories and field bounds in `settings_and_studio.py`."""
    assert _default_delegate_verbs() == ["read", "execute"]

    grant = DelegateGrantRequest()
    assert grant.verbs == ["read", "execute"]
    assert grant.effect == "ALLOW"
    with pytest.raises(ValidationError):
        DelegateGrantRequest(unexpected_field=True)  # type: ignore[call-arg]

    eval_req = EvaluateResourceAccessRequest()
    assert eval_req.roles == ["CONTRIBUTOR"]

    patch_req = PatchPlatformSettingRequest()
    assert patch_req.value_jsonb == {"default_tier": "medium"}

    replay_default = OutboxReplayRequest()
    assert replay_default.max_events == 100
    assert replay_default.dry_run is True
    with pytest.raises(ValidationError):
        OutboxReplayRequest(max_events=0)
    with pytest.raises(ValidationError):
        OutboxReplayRequest(max_events=501)


def test_pyproject_exposes_executable_api_schemas_in_coverage_xml(tmp_path: Path) -> None:
    """REQ-05: `orcia_api/schemas/*` omit is removed and executable helpers appear in XML."""
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    omit_patterns: list[str] = pyproject["tool"]["coverage"]["run"]["omit"]
    assert "apps/api/src/orcia_api/schemas/*" not in omit_patterns
    assert "apps/api/src/orcia_api/schemas/e2e_test_hooks.py" in omit_patterns

    cov_file = tmp_path / ".coverage.schemas"
    xml_path = tmp_path / "schemas_cov.xml"
    clean_env = dict(os.environ)
    clean_env.pop("COVERAGE_PROCESS_START", None)
    clean_env["COVERAGE_FILE"] = str(cov_file)
    script = """
import sys
from pathlib import Path
import coverage
from orcia_api.schemas._shell_locales import get_shell_scope_copy
from orcia_api.schemas.settings_and_studio import (
    DelegateGrantRequest,
    EvaluateResourceAccessRequest,
    PatchPlatformSettingRequest,
    _default_delegate_verbs,
)
from orcia_api.schemas.shell import build_default_shell_navigation

repo_root = Path(sys.argv[1])
schema_dir = repo_root / "apps" / "api" / "src" / "orcia_api" / "schemas"
cov = coverage.Coverage(
    data_file=sys.argv[2],
    config_file=str(repo_root / "pyproject.toml"),
    source=[str(schema_dir)],
)
cov.start()
try:
    get_shell_scope_copy("en")
    build_default_shell_navigation("c" * 32)
    _default_delegate_verbs()
    DelegateGrantRequest()
    EvaluateResourceAccessRequest()
    PatchPlatformSettingRequest()
finally:
    cov.stop()
    cov.save()
assert "apps/api/src/orcia_api/schemas/e2e_test_hooks.py" in (cov.config.run_omit or [])
cov.xml_report(
    morfs=[
        str(schema_dir / "_shell_locales.py"),
        str(schema_dir / "shell.py"),
        str(schema_dir / "settings_and_studio.py"),
    ],
    outfile=sys.argv[3],
)
"""
    subprocess.run(
        [sys.executable, "-c", script, str(REPO_ROOT), str(cov_file), str(xml_path)],
        cwd=REPO_ROOT,
        env=clean_env,
        check=True,
        capture_output=True,
        text=True,
    )
    root = ET.parse(xml_path).getroot()
    measured = {
        cls.attrib["filename"].replace("\\", "/"): float(cls.attrib.get("line-rate", "0"))
        for cls in root.findall(".//class")
        if "filename" in cls.attrib
    }

    for expected_name in (
        "_shell_locales.py",
        "shell.py",
        "settings_and_studio.py",
    ):
        matches = [
            rate
            for fn, rate in measured.items()
            if fn == expected_name or fn.endswith(f"/{expected_name}")
        ]
        assert matches, f"Expected {expected_name} in coverage XML, got {sorted(measured)}"
        assert matches[0] > 0.0
