#!/usr/bin/env bash
# curl 로 인증·인가 흐름을 확인한다. (서버 실행 중일 때)
# 사용법: ./scripts/auth_check.sh [BASE_URL]   기본값 http://localhost:8000
set -euo pipefail
BASE="${1:-http://localhost:8000}"
JAR="$(mktemp)"; trap 'rm -f "$JAR"' EXIT

status() { curl -s -o /dev/null -w "%{http_code} -> %{redirect_url}" "$@"; }

echo "1) 비로그인으로 보호 URL 직접 접근 (/memos)"
echo "   $(status "$BASE/memos")"
echo "2) 잘못된 비밀번호로 로그인"
echo "   $(status -c "$JAR" -d 'username=alice&password=wrong' "$BASE/login")  (401 기대)"
echo "3) 올바른 비밀번호로 로그인 → 세션 쿠키 저장"
echo "   $(status -c "$JAR" -b "$JAR" -d 'username=alice&password=alice1234' "$BASE/login")"
echo "4) 쿠키를 가지고 /memos 접근"
echo "   $(status -b "$JAR" "$BASE/memos")  (200 기대)"
echo "5) 로그아웃 후 다시 /memos 접근"
echo "   $(status -c "$JAR" -b "$JAR" -X POST "$BASE/logout")"
echo "   $(status -b "$JAR" "$BASE/memos")  (303 -> /login 기대)"
