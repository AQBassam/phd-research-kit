#!/usr/bin/env bash
# Returns "current" to the previous release:  sudo bash deploy/rollback.sh
set -euo pipefail
SITE_ROOT="${SITE_ROOT:-/var/www/bahith}"
TARGET="$(cat "$SITE_ROOT/.previous" 2>/dev/null || true)"
[ -n "$TARGET" ] && [ -f "$TARGET/index.html" ] || { echo "لا يوجد إصدار سابق صالح."; exit 1; }
ln -sfn "$TARGET" "$SITE_ROOT/current.tmp"
mv -Tf "$SITE_ROOT/current.tmp" "$SITE_ROOT/current"
[ "${SKIP_NGINX:-0}" = 1 ] || systemctl reload nginx
echo "current → $TARGET"
