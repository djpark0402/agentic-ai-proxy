#!/usr/bin/env bash
# =============================================================================
# Guardrail Gateway — 클라이언트 1회 설치 스크립트 (macOS)
#   · CA 공개 인증서를 시스템 키체인에 trustRoot 로 등록
#   · 모든 활성 네트워크 인터페이스에 PAC URL 설정
#
# 사용법:
#   ./install-client.sh
#   ./install-client.sh /path/to/mitmproxy-ca-cert.pem
#   ./install-client.sh /path/to/cert.pem http://10.47.18.79:54078/proxy.pac
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# CA 경로 탐색 순서:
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
      echo "$candidate"; return
    fi
  done
  echo "$SCRIPT_DIR/mitmproxy-ca-cert.pem"   # 없을 때 기본값 (에러 메시지용)
}

CA_CERT_PATH="$(find_ca_cert "${1:-}")"
PAC_URL="${2:-http://10.47.18.79:54078/proxy.pac}"

# ------ 1. CA 파일 존재 확인 -------------------------------------------------
if [[ ! -f "$CA_CERT_PATH" ]]; then
  echo "❌ CA 인증서를 찾을 수 없습니다: $CA_CERT_PATH"
  echo "   서버에서 다음으로 추출 후 이 경로에 두세요:"
  echo "     docker compose -f docker/docker-compose.yml exec mitmdump \\"
  echo "       cat /home/gateway/.mitmproxy/mitmproxy-ca-cert.pem \\"
  echo "       > mitmproxy-ca-cert.pem"
  exit 1
fi

echo "────────────────────────────────────────────────────────────────"
echo "  Guardrail Gateway 클라이언트 설치"
echo "────────────────────────────────────────────────────────────────"
echo "  CA 인증서: $CA_CERT_PATH"
echo "  PAC URL : $PAC_URL"
echo "────────────────────────────────────────────────────────────────"
echo

# ------ 2. CA 를 시스템 키체인에 등록 ----------------------------------------
echo "[1/2] CA 인증서를 시스템 키체인에 등록..."
if security find-certificate -c mitmproxy /Library/Keychains/System.keychain \
     >/dev/null 2>&1; then
  echo "  ℹ️  이미 등록된 mitmproxy CA 가 있습니다. 기존 값을 갱신합니다."
  sudo security delete-certificate -c mitmproxy /Library/Keychains/System.keychain \
    2>/dev/null || true
fi
sudo security add-trusted-cert -d -r trustRoot \
  -k /Library/Keychains/System.keychain \
  "$CA_CERT_PATH"
echo "  ✅ CA 등록 완료"
echo

# ------ 3. 모든 네트워크 서비스에 PAC URL 설정 --------------------------------
echo "[2/2] 모든 네트워크 인터페이스에 PAC URL 적용..."
while IFS= read -r service; do
  # 헤더 라인 / 빈 줄 / 비활성화(*) 라인 스킵
  [[ -z "$service" || "$service" == *"denotes"* || "$service" == "*"* ]] && continue
  echo "  → $service"
  sudo networksetup -setautoproxyurl "$service" "$PAC_URL" 2>/dev/null || true
  sudo networksetup -setautoproxystate "$service" on 2>/dev/null || true
done < <(networksetup -listallnetworkservices)
echo "  ✅ 프록시 설정 완료"
echo

# ------ 4. 검증 -------------------------------------------------------------
echo "────────────────────────────────────────────────────────────────"
echo "  검증 결과"
echo "────────────────────────────────────────────────────────────────"
if scutil --proxy | grep -q "ProxyAutoConfigEnable : 1"; then
  echo "✅ ProxyAutoConfigEnable : 1"
  scutil --proxy | grep "ProxyAutoConfigURLString" || true
else
  echo "⚠️  scutil --proxy 에 ProxyAutoConfigEnable 이 보이지 않습니다."
  echo "   (현재 활성 인터페이스 기준이라, 네트워크 전환 후 재확인 필요)"
fi
echo
echo "🎉 설치 완료. 브라우저에서 https://claude.ai 접속 시 Gateway 경유됩니다."
echo "   제거: ./docker/uninstall-client.sh"
