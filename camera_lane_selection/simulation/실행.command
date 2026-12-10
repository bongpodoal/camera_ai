#!/usr/bin/env bash
# 최신화: 2026-12-10 18:38 — 더블클릭 실행
# 맥에서 더블클릭으로 시뮬레이터 실행 (터미널 창이 열리고 실행.sh 를 돌림). 옵션이 필요하면 터미널에서 bash 실행.sh --옵션
cd "$(dirname "$0")"
bash 실행.sh "$@"
st=$?
if [ $st -ne 0 ]; then echo; echo "오류로 끝남 (코드 $st). 위 메시지를 확인하세요."; fi
echo; read -n 1 -s -r -p "아무 키나 누르면 창을 닫습니다"
