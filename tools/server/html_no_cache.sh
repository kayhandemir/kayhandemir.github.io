#!/usr/bin/env bash
# Makes browsers check for a new copy of every HTML page each time it is opened, so a deploy shows at once.
#
# Without a Cache-Control header, browsers keep a page for a while on their own guess (a tenth of its age),
# so visitors could see the page from before the last deploy. Pages now get "Cache-Control: no-cache": the
# browser still keeps them, but asks the server first; an unchanged page costs only a short 304 answer.
# CSS, JS and images are untouched (their URLs carry a content hash, ?v=..., so they change with every edit).
#
#   bash tools/server/html_no_cache.sh            # install (run again any time; it rewrites the same file)
#   bash tools/server/html_no_cache.sh --remove   # take it out again
#
# It writes /etc/nginx/conf.d/ukgames-html-cache.conf (http level: a map on the response's Content-Type and
# an "expires" that is off for everything but HTML), tests nginx, reloads it and checks the live headers.
# If the test or the check fails, the file is removed and nginx is reloaded as it was.
set -euo pipefail
SERVER="root@145.223.90.99"
KEY="$HOME/.ssh/bumperbrawl_vps"
if [ ! -f "$KEY" ]; then KEY="$HOME/.ssh/id_ed25519"; fi
MODE="${1:-install}"

ssh -i "$KEY" "$SERVER" MODE="$MODE" bash -s <<'REMOTE'
set -euo pipefail
CONF=/etc/nginx/conf.d/ukgames-html-cache.conf

if [ "$MODE" = "--remove" ]; then
  rm -f "$CONF"; nginx -t && systemctl reload nginx; echo "Removed $CONF"; exit 0
fi

# conf.d must be read inside the http block (Ubuntu's default nginx.conf does this).
CFG=$(nginx -T 2>/dev/null)  # read once: "nginx -T | grep -q" can fail under pipefail when grep stops early
if ! grep -qE '^\s*include\s+/etc/nginx/conf\.d/\*\.conf;' <<<"$CFG"; then
  echo "nginx.conf does not include /etc/nginx/conf.d/*.conf; nothing changed." >&2; exit 1
fi

echo "== Cache settings already in the nginx config (for reference):"
grep -nE '^\s*(expires|add_header\s+Cache-Control)' <<<"$CFG" | grep -v ukg_expires || echo "   none"

cat > "$CONF" <<'EOF'
# ukgames.games: HTML pages are revalidated on every visit (Cache-Control: no-cache), so a deploy shows at once.
# Everything else keeps its current headers ("off" leaves them alone). Written by tools/server/html_no_cache.sh.
map $sent_http_content_type $ukg_expires {
    default       off;
    ~^text/html   -1;
}
expires $ukg_expires;
EOF

undo() { rm -f "$CONF"; nginx -t 2>/dev/null && systemctl reload nginx; echo "Rolled back: $CONF removed." >&2; exit 1; }
nginx -t || undo
systemctl reload nginx
sleep 1

echo "== Live headers:"
fail=0
for path in / /tr/ /guide/maps /page/privacy-policy /bumperbrawl/press/; do
  cc=$(curl -s -o /dev/null -D - "https://ukgames.games$path" | tr -d '\r' | grep -i '^cache-control:' || true)
  printf "   %-22s %s\n" "$path" "${cc:-(none)}"
  case "$cc" in *no-cache*) ;; *) fail=1 ;; esac
done
css=$(curl -s https://ukgames.games/ | grep -o '/assets/site\.css?v=[a-z0-9]*' | head -1)
cc=$(curl -s -o /dev/null -D - "https://ukgames.games$css" | tr -d '\r' | grep -i '^cache-control:' || true)
printf "   %-22s %s\n" "site.css" "${cc:-(none, as before)}"
case "$cc" in *no-cache*) fail=1 ;; esac
api=$(curl -s -o /dev/null -w '%{http_code}' https://ukgames.games/api/reviews)
printf "   %-22s %s\n" "/api/reviews" "HTTP $api"
[ "$api" = "200" ] || fail=1

[ "$fail" = 0 ] || undo
echo "Done: HTML pages are revalidated on every visit."
REMOTE
