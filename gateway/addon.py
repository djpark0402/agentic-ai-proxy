from __future__ import annotations

import sys
from datetime import datetime, timezone

TARGET_DOMAINS = ("claude.ai", "anthropic.com")


def is_target_host(host: str) -> bool:
    if not host:
        return False
    hostname = host.split(":", 1)[0].lower()
    return any(
        hostname == domain or hostname.endswith("." + domain)
        for domain in TARGET_DOMAINS
    )


def _format_headers(headers) -> str:
    lines = [f"  {name}: {value}" for name, value in headers.items()]
    return "\n".join(lines) if lines else "  <none>"


def _format_body(raw: bytes) -> str:
    if not raw:
        return "<empty>"
    try:
        return raw.decode("utf-8", errors="replace")
    except Exception:
        return f"<binary {len(raw)} bytes>"


def _emit(msg: str) -> None:
    print(msg, flush=True)
    sys.stdout.flush()


class LoggingAddon:
    def request(self, flow) -> None:
        req = flow.request
        if not is_target_host(req.host):
            return

        timestamp = datetime.now(timezone.utc).isoformat()
        body_bytes = req.raw_content or b""
        sep = "=" * 80
        _emit(
            f"\n{sep}\n"
            f"[guardrail] {timestamp} REQUEST\n"
            f"  {req.method} {req.scheme}://{req.host}{req.path}\n"
            f"-- headers ({len(req.headers)}) --\n"
            f"{_format_headers(req.headers)}\n"
            f"-- body ({len(body_bytes)} bytes) --\n"
            f"{_format_body(body_bytes)}\n"
            f"{sep}"
        )

    def response(self, flow) -> None:
        req = flow.request
        if not is_target_host(req.host):
            return

        resp = flow.response
        timestamp = datetime.now(timezone.utc).isoformat()
        body_bytes = resp.raw_content or b""
        sep = "-" * 80
        _emit(
            f"\n{sep}\n"
            f"[guardrail] {timestamp} RESPONSE\n"
            f"  {resp.status_code} {resp.reason}  <-  {req.method} {req.scheme}://{req.host}{req.path}\n"
            f"-- headers ({len(resp.headers)}) --\n"
            f"{_format_headers(resp.headers)}\n"
            f"-- body ({len(body_bytes)} bytes) --\n"
            f"{_format_body(body_bytes)}\n"
            f"{sep}"
        )


addons = [LoggingAddon()]
