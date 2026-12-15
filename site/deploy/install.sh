#!/usr/bin/env bash
# Installs the site on the server. Run inside the folder of the built site, the release file
# bahith-site-v<version>.tar.gz (tools/build_site.py makes it; the Release workflow attaches it):
#   tar xzf bahith-site-v1.9.0.tar.gz && cd bahith-site-v1.9.0 && sudo bash deploy/install.sh
# The repository's site/ folder alone is not enough: the guide, changelog and llms files are built.
# Options (environment): SITE_ROOT=/var/www/bahith  SKIP_NGINX=1 (testing only)
set -euo pipefail

SITE_ROOT="${SITE_ROOT:-/var/www/bahith}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
fail() { printf 'توقف: %s\n' "$*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || [ "${SKIP_NGINX:-0}" = 1 ] || fail "شغّل السكربت بـ sudo."
while read -r f; do [ -e "$HERE/$f" ] || fail "الملف ناقص: $f (شغّل السكربت من مجلد الموقع المبني، لا من site/ في المستودع)"; done < "$HERE/deploy/FILES"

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
  cp "$HERE/deploy/nginx/bahith-security-headers.conf" "$HERE/deploy/nginx/bahith-guide-headers.conf" /etc/nginx/snippets/
  grep -q 'bahith-guide-headers' /etc/nginx/sites-available/bahith.bassamailab.xyz 2>/dev/null \
    || echo "تنبيه: كتلة location /guide/ غير موجودة في إعداد nginx؛ انسخها من deploy/nginx/bahith.bassamailab.xyz.conf (انظر DEPLOY.md)." >&2
  nginx -t || fail "nginx -t رفض الإعداد؛ لم تُعَد قراءته. للتراجع: sudo bash deploy/rollback.sh"
  systemctl reload nginx
  sleep 2  # reload is asynchronous; an immediate check can hit the old workers
fi
echo "تم. الإصدار $VERSION."
