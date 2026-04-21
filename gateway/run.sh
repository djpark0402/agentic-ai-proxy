#!/usr/bin/env bash
# ============================================================================
# Guardrail Gateway 실행 스크립트
#   · PAC 서버: http://localhost:8889/proxy.pac
#   · MITM 프록시: localhost:8888 (mitmdump)
#
# 최초 사용 시:
#   1) pip install -r gateway/requirements.txt
#   2) 본 스크립트 첫 실행 후 ~/.mitmproxy/mitmproxy-ca-cert.pem 를 OS/브라우저 신뢰 저장소에 설치
#   3) 시스템 프록시 → 자동 구성(PAC) URL에 http://localhost:8889/proxy.pac 지정
#   4) claude.ai 접속 → 프롬프트 입력 → 본 터미널 로그 확인
# ============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

cleanup() {
  if [[ -n "${PAC_PID:-}" ]] && kill -0 "$PAC_PID" 2>/dev/null; then
    kill "$PAC_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

cd "$REPO_ROOT"

python3 -m gateway.pac_server &
PAC_PID=$!

exec mitmdump -p 8888 -s gateway/addon.py
