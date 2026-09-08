#!/usr/bin/env bash
# 매주 금요일 주보용 차트 일괄 생성.
#   ./weekly.sh            # 이번 주 금요일 기준
#   ./weekly.sh 2026-09-11 # 날짜 직접 지정
set -euo pipefail
cd "$(dirname "$0")"

if [ $# -ge 1 ]; then
  DATE="$1"
elif date -v-fri +%F >/dev/null 2>&1; then
  DATE=$(date -v-fri +%F)          # macOS
else
  DATE=$(date -d 'last friday' +%F) # Linux
  [ "$(date +%u)" = "5" ] && DATE=$(date +%F)
fi

echo "주보 공표일: $DATE"
python3 build.py --date "$DATE"
echo
echo "PPT 에 붙일 PNG: $(pwd)/out"
