"""Consistency tests for canonical User Journeys in `docs/product/capabilities.yaml`."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

REPO_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = REPO_ROOT / "docs" / "product" / "capabilities.yaml"

EXPECTED_UJ_NUMBERS = list(range(1, 22))
EXPECTED_UJ_IDS = [f"UJ-{num}" for num in EXPECTED_UJ_NUMBERS]


def _load_registry_feature_ujs() -> tuple[set[str], dict[str, list[str]]]:
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    data: dict[str, Any] = yaml.load(REGISTRY_PATH.read_text(encoding="utf-8"), Loader=loader)
    all_ujs: set[str] = set()
    by_uj: dict[str, list[str]] = {}
    for cap in data.get("capabilities", []):
        if not isinstance(cap, dict):
            continue
        cap_id = str(cap.get("id", ""))
        ujs = cap.get("uj")
        if isinstance(ujs, list):
            for uj in ujs:
                if isinstance(uj, str):
                    all_ujs.add(uj)
                    if cap.get("kind") == "feature":
                        by_uj.setdefault(uj, []).append(cap_id)
    return all_ujs, by_uj


def test_capabilities_registry_user_journeys_cover_canonical_set() -> None:
    expected_set = set(EXPECTED_UJ_IDS)
    registry_all_ujs, feature_caps_by_uj = _load_registry_feature_ujs()

    unknown_ujs = sorted(registry_all_ujs - expected_set)
    ujs_without_feature_cap = [uj for uj in EXPECTED_UJ_IDS if not feature_caps_by_uj.get(uj)]

    assert not unknown_ujs, f"Unknown User Journeys in capabilities.yaml: {unknown_ujs}"
    assert not ujs_without_feature_cap, (
        f"User Journeys without a `kind: feature` capability: {ujs_without_feature_cap}"
    )
