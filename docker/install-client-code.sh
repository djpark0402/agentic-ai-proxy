#!/usr/bin/env bash
# =============================================================================
# Guardrail Gateway — Claude Code(CLI) 용 클라이언트 설치 (macOS)
#   · Node.js CLI 가 시스템 프록시를 자동 감지하지 않으므로, 환경변수로 지정
#   · 사설 CA 를 Node.js 가 신뢰하도록 NODE_EXTRA_CA_CERTS 설정
#   · ~/.zshrc(또는 ~/.bash_profile) 에 블록 형태로 추가 (제거 스크립트와 대칭)
#
# 사용법:
#   ./install-client-code.sh
#   ./install-client-code.sh /path/to/mitmproxy-ca-cert.pem
#   ./install-client-code.sh /path/to/cert.pem http://10.47.18.79:54079
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ── CA 경로 탐색 ─────────────────────────────────────────────────────────────
#   ① 명령 인자로 받은 경로
#   ② 스크립트와 같은 폴더
#   ③ 스크립트의 상위 폴더 (repo 루트 배치용)
find_ca_cert() {
  if [[ -n "${1:-}" ]]; then
    echo "$1"; return
  fi
  for candidate in \
      "$SCRIPT_DIR/mitmproxy-ca-cert.pem" \
      "$SCRIPT_DIR/../mitmproxy-ca-cert.pem"; do
    if [[ -f "$candidate" ]]; then
      (cd "$(dirname "$candidate")" && echo "$(pwd)/$(basename "$candidate")")
      return
    fi
  done
  echo "$SCRIPT_DIR/mitmproxy-ca-cert.pem"
}

CA_SRC="$(find_ca_cert "${1:-}")"
PROXY_URL="${2:-http://10.47.18.79:54079}"

# ── CA 파일 존재 확인 ────────────────────────────────────────────────────────
if [[ ! -f "$CA_SRC" ]]; then
  echo "❌ CA 인증서를 찾을 수 없습니다: $CA_SRC"
  echo "   서버에서 다음으로 추출 후 repo 루트 또는 docker/ 에 두세요:"
  echo "     docker compose -f docker/docker-compose.yml exec mitmdump \\"
  echo "       cat /home/gateway/.mitmproxy/mitmproxy-ca-cert.pem \\"
  echo "       > mitmproxy-ca-cert.pem"
  exit 1
fi

# ── 안정적 경로에 CA 복사 (repo 위치가 바뀌어도 env var 가 안 깨지도록) ─────
CA_DEST_DIR="$HOME/.config/agentic-ai-gateway"
CA_DEST="$CA_DEST_DIR/mitmproxy-ca-cert.pem"
mkdir -p "$CA_DEST_DIR"
cp "$CA_SRC" "$CA_DEST"
chmod 644 "$CA_DEST"

# ── 대상 쉘 rc 파일 결정 ──────────────────────────────────────────────────────
if [[ "${SHELL##*/}" == "zsh" ]]; then
  RC_FILE="$HOME/.zshrc"
elif [[ -f "$HOME/.bash_profile" ]]; then
  RC_FILE="$HOME/.bash_profile"
else
  RC_FILE="$HOME/.bashrc"
fi
[[ -f "$RC_FILE" ]] || touch "$RC_FILE"

# ── 기존 블록 제거 (idempotent) ──────────────────────────────────────────────
BEGIN_MARKER="# >>> agentic-ai-gateway (claude-code) >>>"
END_MARKER="# <<< agentic-ai-gateway (claude-code) <<<"

if grep -qF "$BEGIN_MARKER" "$RC_FILE"; then
  echo "ℹ️  기존 블록 감지 → 제거 후 재작성"
  # 임시 파일로 블록 외 내용 보존
  awk -v b="$BEGIN_MARKER" -v e="$END_MARKER" '
    $0 == b {skip=1; next}
    $0 == e {skip=0; next}
    !skip {print}
  ' "$RC_FILE" > "$RC_FILE.tmp"
  mv "$RC_FILE.tmp" "$RC_FILE"
fi

# ── 새 블록 추가 ─────────────────────────────────────────────────────────────
cat >> "$RC_FILE" <<EOF

$BEGIN_MARKER
# 자동 생성 — 제거하려면 ./uninstall-client-code.sh 실행
export HTTPS_PROXY="$PROXY_URL"
export HTTP_PROXY="$PROXY_URL"
export NO_PROXY="localhost,127.0.0.1,.local,169.254.0.0/16"
export NODE_EXTRA_CA_CERTS="$CA_DEST"
$END_MARKER
EOF

echo "────────────────────────────────────────────────────────────────"
echo "  Claude Code(CLI) 용 Gateway 설정 완료"
echo "────────────────────────────────────────────────────────────────"
echo "  쉘 설정 파일 : $RC_FILE"
echo "  CA 저장 경로 : $CA_DEST"
echo "  프록시 URL  : $PROXY_URL"
echo "────────────────────────────────────────────────────────────────"
echo
echo "🔄 현재 셸에도 즉시 적용하려면:"
echo "    source \"$RC_FILE\""
echo
echo "🔍 적용 확인 (source 후):"
echo "    echo \$HTTPS_PROXY"
echo "    echo \$NODE_EXTRA_CA_CERTS"
echo
echo "🧪 테스트 (Gateway 경유 여부 확인):"
echo "    curl -s --proxy \$HTTPS_PROXY https://api.anthropic.com -o /dev/null -w '%{http_code}\\n'"
echo "    # 서버 로그에 api.anthropic.com 요청이 찍히면 성공"
echo
echo "🧹 제거: ./docker/uninstall-client-code.sh"
