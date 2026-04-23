#!/usr/bin/env bash
# =============================================================================
# Guardrail Gateway — Claude Code(CLI) 용 클라이언트 제거
#   · ~/.zshrc(또는 ~/.bash_profile) 에서 agentic-ai-gateway 블록 삭제
#   · ~/.config/agentic-ai-gateway/ 에 복사된 CA 파일 삭제
# =============================================================================
set -euo pipefail

BEGIN_MARKER="# >>> agentic-ai-gateway (claude-code) >>>"
END_MARKER="# <<< agentic-ai-gateway (claude-code) <<<"

# ── 대상 쉘 rc 파일 결정 (install 과 동일 로직) ───────────────────────────────
if [[ "${SHELL##*/}" == "zsh" ]]; then
  RC_FILE="$HOME/.zshrc"
elif [[ -f "$HOME/.bash_profile" ]]; then
  RC_FILE="$HOME/.bash_profile"
else
  RC_FILE="$HOME/.bashrc"
fi

echo "────────────────────────────────────────────────────────────────"
echo "  Claude Code(CLI) 용 Gateway 설정 제거"
echo "────────────────────────────────────────────────────────────────"
echo

# ── 1. rc 파일에서 블록 제거 ─────────────────────────────────────────────────
echo "[1/2] $RC_FILE 에서 환경변수 블록 제거..."
if [[ -f "$RC_FILE" ]] && grep -qF "$BEGIN_MARKER" "$RC_FILE"; then
  awk -v b="$BEGIN_MARKER" -v e="$END_MARKER" '
    $0 == b {skip=1; next}
    $0 == e {skip=0; next}
    !skip {print}
  ' "$RC_FILE" > "$RC_FILE.tmp"
  mv "$RC_FILE.tmp" "$RC_FILE"
  # 파일 끝 연속 공백 정리
  # macOS sed는 -i '' 가 필요
  sed -i '' -e :a -e '/^$/{$d;N;ba' -e '}' "$RC_FILE" 2>/dev/null || true
  echo "  ✅ 블록 제거 완료"
else
  echo "  ℹ️  블록이 없어 건너뜁니다 ($RC_FILE)"
fi
echo

# ── 2. 복사된 CA 파일 삭제 ───────────────────────────────────────────────────
CA_DEST_DIR="$HOME/.config/agentic-ai-gateway"
echo "[2/2] 저장된 CA 파일 삭제..."
if [[ -d "$CA_DEST_DIR" ]]; then
  rm -rf "$CA_DEST_DIR"
  echo "  ✅ $CA_DEST_DIR 제거 완료"
else
  echo "  ℹ️  $CA_DEST_DIR 가 이미 없습니다"
fi
echo

echo "🧹 제거 완료."
echo "   현재 셸에도 즉시 반영하려면:  exec \$SHELL -l"
echo "   (또는 새 터미널 창을 여세요)"
