from __future__ import annotations

import re
import sys
from datetime import datetime, timezone

TARGET_DOMAINS = (
    "claude.ai",
    "anthropic.com",
    "chatgpt.com",
    "openai.com",
    "gemini.google.com",
    "aistudio.google.com",
    "generativelanguage.googleapis.com",
)

# 하드코딩된 이름 마스킹 (PoC 증거용)
#   첫 글자만 남기고 나머지를 * 로 치환
LITERAL_NAME_MASKS = {
    "홍길동": "홍**",
}

# PII 정규식 기반 마스킹
#   - 주민등록번호: 앞 2자리(YY) 유지, 나머지 마스킹
#       800101-0000000  →  80****-*******
#   - 휴대폰 번호: 통신사 3자리 유지, 이후 마스킹
#       010-1234-5678   →  010-***-****
PATTERN_MASKS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b(\d{2})\d{4}-\d{7}\b"), r"\1****-*******"),
    (re.compile(r"\b(01\d)-\d{3,4}-\d{4}\b"), r"\1-***-****"),
)


def apply_masking(raw: bytes) -> tuple[bytes, list[str]]:
    if not raw:
        return raw, []
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw, []

    matched: list[str] = []
    new_text = text

    for name, replacement in LITERAL_NAME_MASKS.items():
        if name in new_text:
            matched.append(name)
            new_text = new_text.replace(name, replacement)

    for pattern, replacement in PATTERN_MASKS:
        for m in pattern.finditer(new_text):
            matched.append(m.group(0))
        new_text = pattern.sub(replacement, new_text)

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
            mask_line = f"*** MASKED targets: {matched} ***"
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
