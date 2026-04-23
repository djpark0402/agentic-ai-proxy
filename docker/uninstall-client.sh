#!/usr/bin/env bash
# =============================================================================
# Guardrail Gateway — 클라이언트 제거 스크립트 (macOS)
#   · 시스템 키체인의 mitmproxy CA 제거
#   · 모든 네트워크 인터페이스의 자동 프록시 비활성화
# =============================================================================
set -euo pipefail

echo "────────────────────────────────────────────────────────────────"
echo "  Guardrail Gateway 클라이언트 제거"
echo "────────────────────────────────────────────────────────────────"
echo

# ------ 1. 모든 네트워크 서비스의 자동 프록시 비활성화 -------------------------
echo "[1/2] 모든 네트워크 인터페이스의 자동 프록시 비활성화..."
while IFS= read -r service; do
  [[ -z "$service" || "$service" == *"denotes"* || "$service" == "*"* ]] && continue
  echo "  → $service"
  sudo networksetup -setautoproxystate "$service" off 2>/dev/null || true
done < <(networksetup -listallnetworkservices)
echo "  ✅ 프록시 비활성화 완료"
echo

# ------ 2. 시스템 키체인에서 CA 삭제 ------------------------------------------
echo "[2/2] 시스템 키체인에서 mitmproxy CA 삭제..."
if security find-certificate -c mitmproxy /Library/Keychains/System.keychain \
     >/dev/null 2>&1; then
  sudo security delete-certificate -c mitmproxy /Library/Keychains/System.keychain
  echo "  ✅ CA 삭제 완료"
else
  echo "  ℹ️  키체인에 mitmproxy CA 가 없어 건너뜁니다."
fi
echo
echo "🧹 제거 완료. 브라우저가 claude.ai 와 직접 HTTPS 통신합니다."
