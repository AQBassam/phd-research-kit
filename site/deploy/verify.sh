#!/usr/bin/env bash
# Checks the deployed site:
#   bash deploy/verify.sh                                           # https://bahith.bassamailab.xyz
#   bash deploy/verify.sh http://127.0.0.1 bahith.bassamailab.xyz   # on the server, before TLS
set -uo pipefail
BASE="${1:-https://bahith.bassamailab.xyz}"
H=(); [ -n "${2:-}" ] && H=(-H "Host: $2")
failn=0
for u in / /css/style.css /version.json /assets/favicon.svg /assets/fonts/tajawal-arabic-400-normal.woff2 /assets/lab.svg /assets/og-image.jpg /assets/bahith-preview.webp /assets/bahith-preview-800.webp; do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "${H[@]}" "$BASE$u")
  echo "$code  $u"; [ "$code" = 200 ] || failn=$((failn+1))
done
curl -s -D - -o /dev/null --max-time 15 "${H[@]}" "$BASE/" | grep -qi "content-security-policy" || { echo "CSP مفقودة"; failn=$((failn+1)); }
echo "فاشل: $failn"; [ "$failn" -eq 0 ]
