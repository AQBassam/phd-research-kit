#!/usr/bin/env bash
# Checks the deployed site:
#   bash deploy/verify.sh                                           # https://bahith.bassamailab.xyz
#   bash deploy/verify.sh http://127.0.0.1 bahith.bassamailab.xyz   # on the server, before TLS
set -uo pipefail
BASE="${1:-https://bahith.bassamailab.xyz}"
H=(); [ -n "${2:-}" ] && H=(-H "Host: $2")
failn=0
for u in / /en/ /css/style.css /css/changelog.css /version.json /guide/ /guide/guide.css /guide/guide.js /guide/en/ /guide/en/guide.css /guide/en/guide.js /guide/fonts/tajawal-arabic-400-normal.woff2 /changelog/ /llms.txt /llms-full.txt /assets/favicon.svg /assets/fonts/tajawal-arabic-400-normal.woff2 /assets/lab.svg /assets/share-card.jpg /assets/bahith-preview.webp /assets/bahith-preview-800.webp; do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "${H[@]}" "$BASE$u")
  echo "$code  $u"; [ "$code" = 200 ] || failn=$((failn+1))
done
curl -s -D - -o /dev/null --max-time 15 "${H[@]}" "$BASE/" | grep -qi "content-security-policy" || { echo "CSP مفقودة"; failn=$((failn+1)); }
# The guide must get its own CSP (script-src 'self'), or its search, menu and print button stop working.
curl -s -D - -o /dev/null --max-time 15 "${H[@]}" "$BASE/guide/" | grep -i "content-security-policy" | grep -q "script-src 'self'" \
  || { echo "CSP الدليل ليست المطلوبة (script-src 'self'): أضف كتلة location /guide/"; failn=$((failn+1)); }
curl -s -D - -o /dev/null --max-time 15 "${H[@]}" "$BASE/guide/en/" | grep -i "content-security-policy" | grep -q "script-src 'self'" \
  || { echo "CSP الدليل الإنجليزي ليست المطلوبة (script-src 'self'): يجب أن يقع /guide/en/ تحت كتلة location /guide/"; failn=$((failn+1)); }
# The version the server says must be the one this folder installs (when run from the built site folder).
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ -f "$HERE/version.json" ]; then
  want=$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' "$HERE/version.json" | head -1)
  got=$(curl -s --max-time 15 "${H[@]}" "$BASE/version.json" | sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' | head -1)
  [ "$want" = "$got" ] && echo "الإصدار $got" || { echo "الإصدار على الخادم $got والمتوقع $want"; failn=$((failn+1)); }
fi
echo "فاشل: $failn"; [ "$failn" -eq 0 ]
