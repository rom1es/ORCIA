"""Pure hexagonal `PiiScrubberPort` contract (`AD-10`, `AD-19`, `AD-26`, `PREREQ-26.2`).

Bridges `orcia_core.agents` and `orcia_core.gates.pii_scrubber` via a pure-stdlib Protocol
so `orcia_core.agents` never imports `orcia_core.gates` directly (`lint-imports = 0`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class PiiTokenVaultBackendPort(Protocol):
    """Optional Redis-compatible key-value backend for `PiiReversibleScrubber` (`NFR-SEC-2`)."""

    def setex(self, name: str, time: int, value: str) -> Any:
        """Store JSON token map under `name` with TTL `time` seconds."""
        ...

    def get(self, name: str) -> str | bytes | None:
        """Retrieve JSON token map stored under `name`."""
        ...


@dataclass(frozen=True, slots=True)
class PiiScrubResult:
    """Result of reversible PII scrubbing on a text or structured payload (`NFR-SEC-2`)."""

    run_id: str
    scrubbed_text: str
    token_to_original: dict[str, str] = field(default_factory=dict)
    redacted_count: int = 0


@runtime_checkable
class PiiScrubberPort(Protocol):
    """Hexagonal port for reversible `run_id`-scoped PII pseudonymization (`AD-10`, `AD-26`)."""

    def get_token_map(self, run_id: str) -> dict[str, str]:
        """Return `{token: original_value}` map for `run_id`."""
        ...

    def scrub_text(
        self,
        run_id: str,
        text: str,
        *,
        custom_entities: tuple[str, ...] = (),
    ) -> PiiScrubResult:
        """Replace PII in `text` with deterministic `[PII_*]` tokens scoped to `run_id`."""
        ...

    def scrub_payload(
        self,
        run_id: str,
        payload: dict[str, Any],
        *,
        custom_entities: tuple[str, ...] = (),
    ) -> tuple[dict[str, Any], dict[str, str], int]:
        """Recursively scrub all string values in `payload` using deterministic tokens."""
        ...

    def rehydrate_text(self, run_id: str, scrubbed_text: str) -> str:
        """Restore original PII values in `scrubbed_text` from the `run_id` vault."""
        ...

    def rehydrate_payload(self, run_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Recursively restore original PII values in `payload` from the `run_id` vault."""
        ...


__all__ = [
    "PiiScrubResult",
    "PiiScrubberPort",
    "PiiTokenVaultBackendPort",
]
