from __future__ import annotations

import logging
from datetime import datetime, timezone

TARGET_DOMAINS = ("claude.ai", "anthropic.com")
MAX_BODY_PREVIEW = 2048

logger = logging.getLogger("guardrail-gateway")


def is_target_host(host: str) -> bool:
    if not host:
        return False
    hostname = host.split(":", 1)[0].lower()
    return any(
        hostname == domain or hostname.endswith("." + domain)
        for domain in TARGET_DOMAINS
    )


def _format_body_preview(raw: bytes) -> str:
    if not raw:
        return "<empty>"
    try:
        text = raw.decode("utf-8", errors="replace")
    except Exception:
        return f"<binary {len(raw)} bytes>"
    if len(text) > MAX_BODY_PREVIEW:
        return text[:MAX_BODY_PREVIEW] + f"...<truncated {len(text) - MAX_BODY_PREVIEW} chars>"
    return text


def request(flow) -> None:
    req = flow.request
    if not is_target_host(req.host):
        return

    timestamp = datetime.now(timezone.utc).isoformat()
    content_type = req.headers.get("content-type", "")
    body_preview = _format_body_preview(req.raw_content or b"")

    logger.info(
        "[guardrail] %s %s %s://%s%s content-type=%s\n--- body ---\n%s\n--- end ---",
        timestamp,
        req.method,
        req.scheme,
        req.host,
        req.path,
        content_type,
        body_preview,
    )


addons = [type("LoggingAddon", (), {"request": staticmethod(request)})()]
