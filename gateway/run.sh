#!/usr/bin/env bash
# ============================================================================
# Guardrail Gateway 실행 스크립트
#   · PAC 서버: http://localhost:8889/proxy.pac
#   · MITM 프록시: localhost:8888 (mitmdump)
#
# 최초 사용 시:
#   1) python3 -m venv gateway/.venv
#   2) gateway/.venv/bin/pip install -r gateway/requirements.txt
#   3) 본 스크립트 첫 실행 후 ~/.mitmproxy/mitmproxy-ca-cert.pem 를 OS/브라우저 신뢰 저장소에 설치
#   4) 시스템 프록시 → 자동 구성(PAC) URL에 http://localhost:8889/proxy.pac 지정
#   5) claude.ai 접속 → 프롬프트 입력 → 본 터미널 로그 확인
# ============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
VENV_BIN="$SCRIPT_DIR/.venv/bin"

if [[ ! -x "$VENV_BIN/mitmdump" ]]; then
  echo "[gateway] mitmdump를 찾을 수 없습니다. venv 셋업 필요:" >&2
  echo "    python3 -m venv gateway/.venv" >&2
  echo "    gateway/.venv/bin/pip install -r gateway/requirements.txt" >&2
  exit 1
fi

PAC_PID=""

cleanup() {
  if [[ -n "$PAC_PID" ]] && kill -0 "$PAC_PID" 2>/dev/null; then
    kill "$PAC_PID" 2>/dev/null || true
    wait "$PAC_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

# 이전 실행에서 남은 pac_server(8889)가 있으면 정리
if existing_pid=$(lsof -tiTCP:8889 -sTCP:LISTEN 2>/dev/null); then
  echo "[gateway] 포트 8889 점유 프로세스 감지 (PID $existing_pid) → 종료"
  kill "$existing_pid" 2>/dev/null || true
  sleep 1
fi

cd "$REPO_ROOT"

"$VENV_BIN/python" -m gateway.pac_server &
PAC_PID=$!

# mitmdump는 foreground 실행 — Ctrl+C 시 trap이 pac_server를 정리할 수 있도록
# exec를 쓰지 않는다 (exec은 쉘 트랩을 대체해 orphan이 남는다)
"$VENV_BIN/mitmdump" -p 8888 -s gateway/addon.py || true
