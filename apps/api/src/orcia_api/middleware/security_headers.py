"""Pure ASGI security headers middleware for FastAPI (`AD-26`, `PREREQ-26.1`).

Applies baseline enforcing HTTP security headers (`Content-Security-Policy` without
`navigate-to`, `X-Frame-Options`, `X-Content-Type-Options`, and `Permissions-Policy`)
using `setdefault` so route-specific responses (e.g. future `/plugin-assets/*`) can
override headers without losing SSE streaming fidelity (`BaseHTTPMiddleware` avoided).
"""

from __future__ import annotations

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

DEFAULT_API_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
DEFAULT_PERMISSIONS_POLICY = (
    "accelerometer=(), camera=(), geolocation=(), gyroscope=(), "
    "magnetometer=(), microphone=(), payment=(), usb=()"
)
DEFAULT_SECURITY_HEADERS: tuple[tuple[str, str], ...] = (
    ("Content-Security-Policy", DEFAULT_API_CSP),
    ("X-Frame-Options", "DENY"),
    ("X-Content-Type-Options", "nosniff"),
    ("Permissions-Policy", DEFAULT_PERMISSIONS_POLICY),
)


class SecurityHeadersMiddleware:
    """ASGI middleware setting baseline enforcing HTTP security headers via `setdefault`."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_security_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for header_name, header_value in DEFAULT_SECURITY_HEADERS:
                    headers.setdefault(header_name, header_value)
            await send(message)

        await self.app(scope, receive, send_with_security_headers)


def build_plugin_asset_csp(*, nonce: str | None = None, allow_wasm: bool = False) -> str:
    """Build zero-egress CSP for `/plugin-assets/*` (no `navigate-to`, no `unsafe-eval`)."""
    script_parts = [f"'nonce-{nonce}'" if nonce else "'self'"]
    if allow_wasm:
        script_parts.append("'wasm-unsafe-eval'")
    script_src = " ".join(script_parts)
    return (
        f"default-src 'none'; script-src {script_src}; style-src 'unsafe-inline'; "
        "img-src data: blob:; font-src data:; connect-src 'none'; frame-src 'none'; "
        "child-src 'none'; worker-src 'none'; object-src 'none'; media-src 'none'; "
        "form-action 'none'; base-uri 'none'; sandbox allow-scripts;"
    )


__all__ = [
    "DEFAULT_API_CSP",
    "DEFAULT_PERMISSIONS_POLICY",
    "DEFAULT_SECURITY_HEADERS",
    "SecurityHeadersMiddleware",
    "build_plugin_asset_csp",
]
