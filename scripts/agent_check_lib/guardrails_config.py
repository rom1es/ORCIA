"""Project-overridable guardrails configuration loader with ORCIA-compatible defaults."""

from __future__ import annotations

import fnmatch
import tomllib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from scripts.agent_check_lib.changes import normalize_rel_posix_path
from scripts.agent_check_lib.tier1_risk import TIER1_DOMAIN_SPECS

_GLOB_CHARS = ("*", "?", "[")

DEFAULT_STACK = "python-ts"
DEFAULT_DIFF_COVER_MIN = 80
DEFAULT_TIER1_BRANCH_MIN = 80.0
DEFAULT_MAX_STORY_FILES = 15
DEFAULT_MAX_UNIT_TEST_S = 1.0
DEFAULT_MAX_MOCKS_PER_TEST = 10
DEFAULT_MAX_AGENTS_BYTES = 4096
DEFAULT_MAX_ALWAYS_ON_BYTES = 20480

DEFAULT_DIFF_EXCLUDES: tuple[str, ...] = (
    "packages/api-client/src/generated/*",
    "packages/api-client/openapi.json",
    "pnpm-lock.yaml",
    "uv.lock",
    "docs/site-catalog/*",
    "apps/web/dist/*",
)

DEFAULT_BARREL_HUB_MODULES: frozenset[str] = frozenset(
    {
        "orcia_kernel",
        "orcia_core",
        "orcia_connectors",
        "orcia_api",
        "orcia_api.main",
        "orcia_api._router_registry",
        "orcia_api.routers",
        "orcia_api.dependencies",
        "orcia_api.dependencies._core_providers",
        "orcia_api.dependencies._lazy_exports",
        "orcia_core.bootstrap",
        "orcia_core.bootstrap._lazy_exports",
        "orcia_core.gates",
        "orcia_core.orchestration",
        "orcia_core.orchestration._lazy_exports",
    }
)


def _default_tier1_specs() -> dict[str, tuple[str, ...]]:
    return {k: tuple(v) for k, v in TIER1_DOMAIN_SPECS.items()}


@dataclass(frozen=True, slots=True)
class GuardrailsConfig:
    """Overridable deterministic guardrails thresholds and project adapter selectors."""

    stack: str = DEFAULT_STACK
    diff_cover_min: int = DEFAULT_DIFF_COVER_MIN
    tier1_branch_min: float = DEFAULT_TIER1_BRANCH_MIN
    max_story_files: int = DEFAULT_MAX_STORY_FILES
    max_unit_test_s: float = DEFAULT_MAX_UNIT_TEST_S
    max_mocks_per_test: int = DEFAULT_MAX_MOCKS_PER_TEST
    max_agents_bytes: int = DEFAULT_MAX_AGENTS_BYTES
    max_always_on_bytes: int = DEFAULT_MAX_ALWAYS_ON_BYTES
    diff_excludes: tuple[str, ...] = DEFAULT_DIFF_EXCLUDES
    tier1_domain_specs: dict[str, tuple[str, ...]] = field(default_factory=_default_tier1_specs)
    barrel_hub_modules: frozenset[str] = DEFAULT_BARREL_HUB_MODULES

    @property
    def unit_test_budget_s(self) -> float:
        """Canonical alias for `max_unit_test_s` matching `bmod.toml` config questions."""
        return self.max_unit_test_s


def _coerce_int(raw: Any, default: int) -> int:
    if isinstance(raw, bool):
        return default
    if isinstance(raw, int):
        return raw
    if isinstance(raw, float):
        return int(raw)
    if isinstance(raw, str) and raw.strip():
        return int(float(raw.strip()))
    return default


def _coerce_float(raw: Any, default: float) -> float:
    if isinstance(raw, bool):
        return default
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str) and raw.strip():
        return float(raw.strip())
    return default


def _coerce_str_tuple(raw: Any, default: tuple[str, ...]) -> tuple[str, ...]:
    if isinstance(raw, (list, tuple)):
        return tuple(str(x).strip() for x in raw if str(x).strip())
    return default


def _coerce_domain_specs(
    raw: Any, default: dict[str, tuple[str, ...]]
) -> dict[str, tuple[str, ...]]:
    if not isinstance(raw, Mapping):
        return default
    out: dict[str, tuple[str, ...]] = {}
    for domain, patterns in raw.items():
        if isinstance(domain, str) and isinstance(patterns, (list, tuple)):
            out[domain] = tuple(str(p).strip() for p in patterns if str(p).strip())
    return out


def _normalize_layer_keys(layer: Mapping[str, Any]) -> dict[str, Any]:
    """Canonicalize legacy key aliases per layer so higher layers never mask lower ones."""
    normalized = dict(layer)
    if "unit_test_budget_s" in normalized:
        normalized.pop("max_unit_test_s", None)
    elif "max_unit_test_s" in normalized:
        normalized["unit_test_budget_s"] = normalized.pop("max_unit_test_s")
    return normalized


def _extract_module_table(data: Mapping[str, Any], *, allow_top_level: bool) -> dict[str, Any]:
    modules = data.get("modules")
    if isinstance(modules, Mapping) and isinstance(modules.get("eng-guardrails"), Mapping):
        return _normalize_layer_keys(modules["eng-guardrails"])
    for key in ("eng-guardrails", "guardrails"):
        sub = data.get(key)
        if isinstance(sub, Mapping):
            return _normalize_layer_keys(sub)
    if allow_top_level:
        return _normalize_layer_keys({k: v for k, v in data.items() if k != "modules"})
    return {}


def _merge_adapter_layers(repo_root: Path, config_path: Path | None) -> dict[str, Any]:
    if config_path is not None:
        resolved = config_path if config_path.is_absolute() else (repo_root / config_path)
        if not resolved.is_file():
            raise FileNotFoundError(f"Guardrails config not found: {resolved}")
        data = tomllib.loads(resolved.read_text(encoding="utf-8"))
        return _extract_module_table(data, allow_top_level=True)

    merged: dict[str, Any] = {}
    layers: tuple[tuple[Path, bool], ...] = (
        (repo_root / "_bmad" / "config.toml", False),
        (repo_root / "_bmad" / "custom" / "config.toml", False),
        (repo_root / "_bmad" / "custom" / "eng-guardrails.toml", True),
    )
    for path, allow_top in layers:
        if not path.is_file():
            continue
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        layer_tbl = _extract_module_table(data, allow_top_level=allow_top)
        merged.update(layer_tbl)
    return merged


def has_configured_guardrails_key(
    repo_root: Path, key: str, *, config_path: Path | None = None
) -> bool:
    """Return True if `key` (or its canonical alias) is explicitly set in guardrails layers."""
    canonical = "unit_test_budget_s" if key == "max_unit_test_s" else key
    merged = _merge_adapter_layers(repo_root.resolve(), config_path)
    return canonical in merged


def load_guardrails_config(repo_root: Path, *, config_path: Path | None = None) -> GuardrailsConfig:
    """Load optional TOML project guardrails config, falling back to ORCIA defaults."""
    raw = _merge_adapter_layers(repo_root.resolve(), config_path)
    if not raw:
        return GuardrailsConfig()

    unit_budget_raw = raw.get("unit_test_budget_s")
    hub_raw = raw.get("barrel_hub_modules")
    parsed_hubs = (
        frozenset(str(x).strip() for x in hub_raw if str(x).strip())
        if isinstance(hub_raw, (list, tuple))
        else frozenset()
    )
    hub_modules = parsed_hubs if parsed_hubs else DEFAULT_BARREL_HUB_MODULES
    stack_val = raw.get("stack")
    stack = (
        str(stack_val).strip()
        if isinstance(stack_val, str) and stack_val.strip()
        else DEFAULT_STACK
    )

    return GuardrailsConfig(
        stack=stack,
        diff_cover_min=_coerce_int(raw.get("diff_cover_min"), DEFAULT_DIFF_COVER_MIN),
        tier1_branch_min=_coerce_float(raw.get("tier1_branch_min"), DEFAULT_TIER1_BRANCH_MIN),
        max_story_files=_coerce_int(raw.get("max_story_files"), DEFAULT_MAX_STORY_FILES),
        max_unit_test_s=_coerce_float(unit_budget_raw, DEFAULT_MAX_UNIT_TEST_S),
        max_mocks_per_test=_coerce_int(raw.get("max_mocks_per_test"), DEFAULT_MAX_MOCKS_PER_TEST),
        max_agents_bytes=_coerce_int(raw.get("max_agents_bytes"), DEFAULT_MAX_AGENTS_BYTES),
        max_always_on_bytes=_coerce_int(
            raw.get("max_always_on_bytes"), DEFAULT_MAX_ALWAYS_ON_BYTES
        ),
        diff_excludes=_coerce_str_tuple(raw.get("diff_excludes"), DEFAULT_DIFF_EXCLUDES),
        tier1_domain_specs=_coerce_domain_specs(
            raw.get("tier1_domain_specs"), _default_tier1_specs()
        ),
        barrel_hub_modules=hub_modules,
    )


def is_diff_excluded(path: str, excludes: Iterable[str]) -> bool:
    """Return True when repo-relative `path` matches any `diff_excludes` glob or prefix."""
    norm = normalize_rel_posix_path(path).rstrip("/")
    if not norm or norm == ".":
        return False
    for raw in excludes:
        pat = normalize_rel_posix_path(raw)
        if not pat or pat == ".":
            continue
        if pat.endswith(("/**", "/*", "/")):
            prefix = (
                pat[:-3] if pat.endswith("/**") else pat[:-2] if pat.endswith("/*") else pat
            ).rstrip("/")
            if not prefix:
                continue
            if any(ch in prefix for ch in _GLOB_CHARS):
                if fnmatch.fnmatchcase(norm, f"{prefix}/*"):
                    return True
            elif norm == prefix or norm.startswith(f"{prefix}/"):
                return True
            continue
        if fnmatch.fnmatchcase(norm, pat) or (
            not any(ch in pat for ch in _GLOB_CHARS) and norm.startswith(f"{pat}/")
        ):
            return True
    return False
