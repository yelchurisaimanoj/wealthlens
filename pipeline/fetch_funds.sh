#!/usr/bin/env bash
# Fetch full NAV histories for fund codes listed in a file (one code per line).
# Usage: fetch_funds.sh <code-file> <out-dir>
set -u
OUT="${2:-/home/sandbox/wealthlens/pipeline/funds_raw}"
mkdir -p "$OUT"
fetch_one() {
  code="$1"; out="$2"
  f="$OUT/$code.json"
  if [ -s "$f" ] && head -c 30 "$f" | grep -q '"meta"'; then echo "ok(skip) $code"; return 0; fi
  for try in 1 2 3; do
    curl -sS --max-time 55 "https://api.mfapi.in/mf/$code" -o "$f" 2>/dev/null
    if [ -s "$f" ] && head -c 30 "$f" | grep -q '"meta"'; then echo "ok $code"; return 0; fi
    rm -f "$f"; sleep 2
  done
  echo "FAIL $code"; return 1
}
export -f fetch_one; export OUT
cat "$1" | xargs -P 12 -I{} bash -c 'fetch_one "$@"' _ {}
