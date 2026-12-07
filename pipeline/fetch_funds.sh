#!/usr/bin/env bash
# Fetch NAV histories for fund codes listed in a file (one code per line).
# mfapi's full-history endpoint can lag its /latest endpoint, so for every code
# we check /latest first: a cached history is reused only when its newest date
# matches; after any refetch the /latest row is merged in if it is newer still.
# Usage: fetch_funds.sh <code-file> <out-dir>
set -u
OUT="${2:-$(dirname $(readlink -f $0))/funds_raw}"
mkdir -p "$OUT"
norm() { echo "$1" | sed 's/\([0-9]\{2\}\)-\([0-9]\{2\}\)-\([0-9]\{4\}\)/\3\2\1/'; }
merge_latest() {
  # $1=file $2=latest-date(DD-MM-YYYY) $3=latest-nav : prepend if newer
  python3 - "$1" "$2" "$3" <<'PY'
import json,sys
p,d,n=sys.argv[1],sys.argv[2],sys.argv[3]
j=json.load(open(p))
conv=lambda s:'-'.join([s[6:10],s[3:5],s[0:2]])
if not j.get('data') or conv(j['data'][0]['date'])<conv(d):
    j['data']=[{'date':d,'nav':n}]+j.get('data',[])
    json.dump(j,open(p,'w'))
    print('merged')
PY
}
fetch_one() {
  code="$1"
  f="$OUT/$code.json"
  lj=$(curl -sS --max-time 20 "https://api.mfapi.in/mf/$code/latest" 2>/dev/null)
  ld=$(echo "$lj" | grep -o '"date":"[0-9-]*"' | head -1 | grep -o '[0-9-]*')
  ln=$(echo "$lj" | grep -o '"nav":"[0-9.]*"' | head -1 | grep -o '[0-9.]*')
  if [ -s "$f" ] && head -c 30 "$f" | grep -q '"meta"'; then
    cur=$(grep -o '"date":"[0-9-]*"' "$f" | head -1 | grep -o '[0-9-]*')
    if [ -n "$cur" ] && [ -n "$ld" ] && [ "$(norm "$cur")" = "$(norm "$ld")" ]; then
      echo "ok(fresh) $code"; return 0
    fi
  fi
  for try in 1 2 3; do
    curl -sS --max-time 55 "https://api.mfapi.in/mf/$code" -o "$f.tmp" 2>/dev/null
    if [ -s "$f.tmp" ] && head -c 30 "$f.tmp" | grep -q '"meta"'; then
      mv "$f.tmp" "$f"
      if [ -n "$ld" ] && [ -n "$ln" ]; then merge_latest "$f" "$ld" "$ln" >/dev/null; fi
      echo "ok $code"; return 0
    fi
    rm -f "$f.tmp"; sleep 2
  done
  # keep any existing cache: slightly stale beats absent (compute drops only >10d stale)
  if [ -s "$f" ]; then echo "ok(cache-kept) $code"; return 0; fi
  echo "FAIL $code"; return 1
}
export -f fetch_one norm merge_latest; export OUT
cat "$1" | xargs -P 12 -I{} bash -c 'fetch_one "$@"' _ {}
