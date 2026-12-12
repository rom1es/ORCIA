"""Shared AI Model Discovery Types & Ollama Tags Parser (`Story 19.2`, `Story 26.6a`)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

ModelUsageHint = Literal["chat", "embedding", "unknown"]
MAX_PAGINATED_MODELS = 1000
GEMINI_DISCOVERY_PAGE_SIZE = 1000
MAX_GEMINI_DISCOVERY_PAGES = 5


@dataclass(frozen=True, slots=True)
class DiscoveredModel:
    """Standardized representation of a discovered model returned by a provider."""

    id: str
    display_name: str | None = None
    description: str | None = None
    usage_hint: ModelUsageHint = "unknown"
    owned_by: str | None = None
    supports_tools: bool = False


def parse_ollama_tags_response(body: dict[str, Any]) -> list[DiscoveredModel]:
    """Parse Ollama `/api/tags` payload into normalized models (`ACTION_ITEM-26.4`)."""
    models: list[DiscoveredModel] = []
    for item in body.get("models", []):
        mname = str(item.get("name") or item.get("model") or "")
        if not mname:
            continue
        models.append(
            DiscoveredModel(
                id=mname, display_name=mname, usage_hint="unknown", supports_tools=False
            )
        )
    return sorted(models, key=lambda m: m.id.lower())


def build_openai_discovered_models(
    raw_items: list[dict[str, Any]],
    *,
    endpoint_uri: str,
    provider_slug: str | None,
    detector: Callable[..., bool],
) -> list[DiscoveredModel]:
    """Normalize OpenAI-compatible `/v1/models` payload entries deterministically."""
    models = [
        DiscoveredModel(
            id=str(item.get("id") or ""),
            display_name=str(item.get("id") or ""),
            owned_by=item.get("owned_by"),
            usage_hint="unknown",
            supports_tools=detector(
                item,
                protocol_mode="openai_compatible",
                endpoint_uri=endpoint_uri,
                provider_slug=provider_slug,
                usage_hint="unknown",
                model_id=str(item.get("id") or ""),
            ),
        )
        for item in raw_items
        if str(item.get("id") or "")
    ]
    return sorted(models, key=lambda m: m.id.lower())


__all__ = [
    "DiscoveredModel",
    "GEMINI_DISCOVERY_PAGE_SIZE",
    "MAX_GEMINI_DISCOVERY_PAGES",
    "MAX_PAGINATED_MODELS",
    "ModelUsageHint",
    "build_openai_discovered_models",
    "parse_ollama_tags_response",
]
