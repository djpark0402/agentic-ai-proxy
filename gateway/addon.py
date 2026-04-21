from __future__ import annotations

import sys
from datetime import datetime, timezone

TARGET_DOMAINS = ("claude.ai", "anthropic.com")

# PoC: 하드코딩된 마스킹 타겟. 실제 트래픽은 JSON 인코딩에 따라
# 한글이 그대로 오거나(application/json; charset=utf-8) JSON 유니코드
# 이스케이프 형태(\uXXXX)로 올 수 있어 두 형태 모두 매칭한다.
MASK_TARGETS = (
    "안녕하세요",
    "\\uc548\\ub155\\ud558\\uc138\\uc694",
)
MASK_PLACEHOLDER = "***MASKED***"


def apply_masking(raw: bytes) -> tuple[bytes, list[str]]:
    if not raw:
        return raw, []
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw, []

    matched: list[str] = []
    new_text = text
    for target in MASK_TARGETS:
        if target in new_text:
            matched.append(target)
            new_text = new_text.replace(target, MASK_PLACEHOLDER)

    if not matched:
        return raw, []
    return new_text.encode("utf-8"), matched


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
        original_body = req.raw_content or b""
        masked_body, matched = apply_masking(original_body)

        if matched:
            req.set_content(masked_body)
            body_bytes = masked_body
            mask_line = f"*** MASKED targets: {matched} → '{MASK_PLACEHOLDER}' ***"
        else:
            body_bytes = original_body
            mask_line = "(no masking applied)"

        sep = "=" * 80
        _emit(
            f"\n{sep}\n"
            f"[guardrail] {timestamp} REQUEST\n"
            f"  {req.method} {req.scheme}://{req.host}{req.path}\n"
            f"  {mask_line}\n"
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
