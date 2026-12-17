#!/usr/bin/env bash
# Builds the site and publishes it to ukgames.games (the Hostinger VPS). The previous version stays in
# /var/www/ukgames.games/previous until the next deploy, so a bad deploy can be undone by swapping the folders back.
set -euo pipefail
cd "$(dirname "$0")/.."

# The VPS moved to Lithuania on 2026-10-21. Each computer has its own key on it: bumperbrawl_vps where it exists,
# the default id_ed25519 otherwise (the laptop).
SERVER="root@145.223.90.99"
KEY="$HOME/.ssh/bumperbrawl_vps"
if [ ! -f "$KEY" ]; then KEY="$HOME/.ssh/id_ed25519"; fi
SITE_DIR="/var/www/ukgames.games"

python tools/build.py
# macOS tar packs its extended attributes (com.apple.provenance and the like), which the server's tar warns about
# for every file; leave them out there. Other tars (Git Bash on Windows) have none to pack.
TAR_FLAGS=()
if tar --version 2>/dev/null | grep -q bsdtar; then TAR_FLAGS=(--no-xattrs --no-mac-metadata); fi
export COPYFILE_DISABLE=1
tar ${TAR_FLAGS[@]+"${TAR_FLAGS[@]}"} --exclude=.git --exclude=tools --exclude=README.md --exclude=CNAME --exclude=.nojekyll -czf - . |
  ssh -i "$KEY" "$SERVER" "set -e
    rm -rf $SITE_DIR/incoming && mkdir -p $SITE_DIR/incoming
    tar -xzf - -C $SITE_DIR/incoming
    chown -R www-data:www-data $SITE_DIR/incoming
    rm -rf $SITE_DIR/previous
    if [ -d $SITE_DIR/html ]; then mv $SITE_DIR/html $SITE_DIR/previous; fi
    mv $SITE_DIR/incoming $SITE_DIR/html"
echo "Published to https://ukgames.games"
