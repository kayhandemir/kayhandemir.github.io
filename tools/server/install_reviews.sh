#!/usr/bin/env bash
# Installs (or updates) the reviews service on the VPS and points nginx's /api/reviews at it.
# Run from any computer that can deploy the site (same SSH key as deploy.sh):  bash tools/server/install_reviews.sh
# Safe to run again: it only copies the new reviews_server.py and restarts the service once it is installed.
# If nginx doesn't accept the change, the nginx file is put back as it was and nothing else in nginx changes.
set -euo pipefail
cd "$(dirname "$0")/../.."

# Same server and key as tools/deploy.sh.
SERVER="root@145.223.90.99"
KEY="$HOME/.ssh/bumperbrawl_vps"
if [ ! -f "$KEY" ]; then KEY="$HOME/.ssh/id_ed25519"; fi

echo "Copying reviews_server.py to the server..."
scp -q -i "$KEY" tools/server/reviews_server.py "$SERVER:/tmp/reviews_server.py"

ssh -i "$KEY" "$SERVER" 'bash -s' <<'REMOTE'
set -euo pipefail
UNIT=/etc/systemd/system/ukgames-reviews.service
SNIPPET=/etc/nginx/snippets/ukgames-reviews.conf

# 1. The program and its data folder (the service runs as www-data, like the site).
install -d /opt/ukgames-reviews
install -m 644 /tmp/reviews_server.py /opt/ukgames-reviews/reviews_server.py
rm -f /tmp/reviews_server.py
install -d -o www-data -g www-data /var/lib/ukgames-reviews
if [ ! -f /etc/ukgames-reviews.env ]; then
  printf '# REVIEWS_MODERATION=hold keeps new reviews hidden until you show them.\n' > /etc/ukgames-reviews.env
fi

# 2. The port: picked once from 8083-8099 (the first one nothing listens on) and kept in the env file.
PORT=$(sed -n 's/^REVIEWS_PORT=\([0-9]*\)$/\1/p' /etc/ukgames-reviews.env | tail -1)
if [ -z "$PORT" ]; then
  if [ -f "$UNIT" ]; then
    PORT=8083  # installed before the port was kept in the env file
  else
    LISTENING=$(ss -ltnH | awk '{print $4}')
    for p in $(seq 8083 8099); do
      if ! grep -qE "[:.]$p\$" <<< "$LISTENING"; then PORT=$p; break; fi
    done
    if [ -z "$PORT" ]; then
      echo "Ports 8083-8099 are all in use; stopping without changes to the service." >&2
      exit 1
    fi
  fi
  printf 'REVIEWS_PORT=%s\n' "$PORT" >> /etc/ukgames-reviews.env
fi
echo "Reviews service port: $PORT"

# 3. The systemd service (created once).
if [ ! -f "$UNIT" ]; then
  cat > "$UNIT" <<'SERVICE'
[Unit]
Description=ukgames.games reviews
After=network.target

[Service]
User=www-data
EnvironmentFile=/etc/ukgames-reviews.env
ExecStart=/usr/bin/python3 /opt/ukgames-reviews/reviews_server.py
Restart=always

[Install]
WantedBy=multi-user.target
SERVICE
  systemctl daemon-reload
  systemctl enable ukgames-reviews
fi
systemctl restart ukgames-reviews
sleep 1
if ! curl -fsS "http://127.0.0.1:$PORT/api/reviews" > /dev/null; then
  echo "The reviews service didn't answer. Its last log lines:" >&2
  journalctl -u ukgames-reviews -n 20 --no-pager >&2
  exit 1
fi
echo "Reviews service is running."

# 4. nginx: /api/reviews goes to the service. The location block lives in its own snippet, included right before
#    the /api/contact block in the site's server block.
cat > "$SNIPPET" <<NGINX
location = /api/reviews {
    proxy_pass http://127.0.0.1:$PORT;
    proxy_set_header X-Real-IP \$remote_addr;
    client_max_body_size 16k;
}
NGINX
# Backups go outside the folders nginx reads: a copy inside sites-enabled is loaded as a second site. The first
# version of this script left one there; move it out.
BACKUP_DIR=/var/backups/ukgames-nginx
install -d "$BACKUP_DIR"
for old in /etc/nginx/sites-enabled/*.before-reviews /etc/nginx/conf.d/*.before-reviews; do
  if [ -e "$old" ]; then mv "$old" "$BACKUP_DIR/"; echo "Moved the old backup $old to $BACKUP_DIR."; fi
done
if grep -rqs 'ukgames-reviews.conf' /etc/nginx/sites-enabled /etc/nginx/conf.d; then
  echo "nginx already includes the reviews block."
  nginx -t
else
  CONF=$(grep -rlE 'location[^{]*/api/contact' /etc/nginx/sites-enabled /etc/nginx/conf.d 2>/dev/null | head -1 || true)
  if [ -z "$CONF" ]; then
    rm -f "$SNIPPET"
    echo "Couldn't find the nginx file with the /api/contact block; nginx is unchanged." >&2
    exit 1
  fi
  CONF=$(readlink -f "$CONF")
  BACKUP="$BACKUP_DIR/$(basename "$CONF").$(date +%Y%m%d-%H%M%S)"
  cp "$CONF" "$BACKUP"
  python3 - "$CONF" <<'PY'
import re
import sys
path = sys.argv[1]
lines = open(path).read().split("\n")
out = []
for line in lines:
    if re.search(r"location[^{]*/api/contact", line):
        out.append(re.match(r"\s*", line).group(0) + "include /etc/nginx/snippets/ukgames-reviews.conf;")
    out.append(line)
open(path, "w").write("\n".join(out))
PY
  if ! nginx -t; then
    cp "$BACKUP" "$CONF"
    rm -f "$SNIPPET"
    echo "nginx didn't accept the change; $CONF is back as it was." >&2
    exit 1
  fi
  echo "Added the reviews block to $CONF (the old file is $BACKUP)."
fi
systemctl reload nginx
REMOTE

echo "Checking https://ukgames.games/api/reviews ..."
if curl -fsS https://ukgames.games/api/reviews > /dev/null; then
  echo "Done: reviews are live on ukgames.games."
else
  echo "The site doesn't answer on /api/reviews yet; see the messages above." >&2
  exit 1
fi
