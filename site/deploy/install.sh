#!/usr/bin/env bash
# Installs the site on the server. Run from the extracted repository, inside site/:
#   sudo bash deploy/install.sh
# Options (environment): SITE_ROOT=/var/www/bahith  SKIP_NGINX=1 (testing only)
set -euo pipefail

SITE_ROOT="${SITE_ROOT:-/var/www/bahith}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
fail() { printf 'توقف: %s\n' "$*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || [ "${SKIP_NGINX:-0}" = 1 ] || fail "شغّل السكربت بـ sudo."
while read -r f; do [ -e "$HERE/$f" ] || fail "الملف ناقص: $f"; done < "$HERE/deploy/FILES"

VERSION=$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' "$HERE/version.json")
DEST="$SITE_ROOT/releases/$(date +%Y%m%d-%H%M%S)-v$VERSION"
mkdir -p "$DEST"
( cd "$HERE" && cp -a $(cat deploy/FILES) "$DEST/" )
find "$DEST" -type d -exec chmod 755 {} +
find "$DEST" -type f -exec chmod 644 {} +

PREV=""
[ -L "$SITE_ROOT/current" ] && PREV="$(readlink -f "$SITE_ROOT/current")"
ln -sfn "$DEST" "$SITE_ROOT/current.tmp"
mv -Tf "$SITE_ROOT/current.tmp" "$SITE_ROOT/current"
[ -n "$PREV" ] && echo "$PREV" > "$SITE_ROOT/.previous"
echo "current → $DEST"

if [ "${SKIP_NGINX:-0}" != 1 ]; then
  cp "$HERE/deploy/nginx/bahith-security-headers.conf" /etc/nginx/snippets/
  nginx -t || fail "nginx -t رفض الإعداد؛ لم تُعَد قراءته. للتراجع: sudo bash deploy/rollback.sh"
  systemctl reload nginx
  sleep 2  # reload is asynchronous; an immediate check can hit the old workers
fi
echo "تم. الإصدار $VERSION."
