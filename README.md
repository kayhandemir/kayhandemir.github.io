# UKGames website

Source of [ukgames.games](https://ukgames.games/), served by nginx on the Hostinger VPS (194.5.159.67).
This repository is the source and the backup. GitHub keeps a copy on kayhandemir.github.io (a user site can't be
switched off); every page opened there sends the visitor to the same page on ukgames.games. The old domain
ukgames.net is no longer used.

- English home: `/`, Turkish home: `/tr/`
- Legal pages: `/page/privacy-policy`, `/page/privacy-policy-tr`, `/page/terms`, `/page/terms-tr`
  (account deletion for Google Play: Bumper Brawl `/page/privacy-policy#delete-account`,
  ZigZag Mix `/page/zigzag-mix-data-deletion`, Color Blocks `/page/color-blocks-data-deletion`; Turkish pages end in `-tr`)
- `app-ads.txt` must stay in the root for AdMob.

## Editing

Texts and games are in `tools/build.py`, legal texts in `tools/content/`, styles in `assets/site.css`.
After editing, rebuild the HTML, publish it and commit the result:

```
python tools/build.py      # only rebuild
bash tools/deploy.sh       # rebuild and publish to ukgames.games (needs ~/.ssh/bumperbrawl_vps)
```

## Bumper Brawl web build

The game is played at `/bumperbrawl/play/` (the site's play buttons link there). Its files live outside the site
folder that `deploy.sh` replaces, in `/var/www/ukgames.games/games/bumperbrawl/play/`, and nginx serves them through
`/etc/nginx/snippets/bumperbrawl-play.conf` (included in the site's server block): the gzip `.unityweb` files go out
with `Content-Encoding: gzip`, the wasm as `application/wasm`, cached for a year (hashed names). To update it, upload a
Gzip + decompression fallback web build (the itch one) to `play_new`, `chown -R www-data:www-data` it, then swap:
`play` -> `play_old`, `play_new` -> `play`.

## Contact form

`tools/server/contact_server.py` runs on the VPS as `ukgames-contact.service` (127.0.0.1:8081, behind nginx at
`/api/contact`). It keeps messages in `/var/lib/ukgames-contact/messages.jsonl` for 90 days and emails them through
Gmail SMTP. The Gmail app password lives only on the server, in `/etc/ukgames-contact.env` (`SMTP_PASSWORD=`).
To update the handler: copy the file to `/opt/ukgames-contact/` and `systemctl restart ukgames-contact`.

## Live game stats

`tools/server/stats_server.py` runs on the VPS as `ukgames-stats.service` (127.0.0.1:8082, behind nginx at
`/api/event`, `/api/stats` and `/api/funnel`). Bumper Brawl posts anonymous events to `/api/event` (game opened with
its loading time and days since the device first played, a heartbeat every minute, game created, match started/ended,
and each player's steps into play once per launch; see `GameStats.cs` in the game). `/api/funnel` lists the last 14
days of steps, new and returning players (with D1 retention) and loading time, per platform. The home pages show the numbers in the
live ticker under the header (`site.js`), which stays hidden while `/api/stats` has nothing to show. Counters are in
`/var/lib/ukgames-stats/stats.db` (SQLite, per day in UTC and in total).
Google Analytics forwarding is optional: fill in `GA_MEASUREMENT_ID` and `GA_API_SECRET` in `/etc/ukgames-stats.env`
(GA4 > Admin > Data streams > Measurement Protocol API secrets) and restart the service; events arrive as `bb_*`.
To update the handler: copy the file to `/opt/ukgames-stats/` and `systemctl restart ukgames-stats`.

## Reviews and ratings

`tools/server/reviews_server.py` runs on the VPS as `ukgames-reviews.service` (127.0.0.1, on the first free port from
8083 that the install script found, kept as `REVIEWS_PORT` in `/etc/ukgames-reviews.env`; behind nginx at
`/api/reviews`). Every game card and the Bumper Brawl section show the average, the newest reviews and a form
(`site.js`); the blocks stay hidden while `/api/reviews` doesn't answer. Reviews are in
`/var/lib/ukgames-reviews/reviews.db` (SQLite). One review per visitor and game: a keyed hash of the IP and the game
recognises the visitor, and sending again replaces the old review. Reviews with links are turned away.
They show at once; `REVIEWS_MODERATION=hold` in `/etc/ukgames-reviews.env` keeps new ones hidden until shown.

Install or update it from a computer that can deploy the site (same SSH key as `deploy.sh`):

```
bash tools/server/install_reviews.sh
```

It copies `reviews_server.py`, creates and starts the service, and includes
`/etc/nginx/snippets/ukgames-reviews.conf` right before the `/api/contact` block of the site's nginx file (a copy of the
old file goes to `/var/backups/ukgames-nginx/`; if `nginx -t` fails it is put back). By hand, as root on the VPS:

```
mkdir -p /opt/ukgames-reviews /var/lib/ukgames-reviews
cp reviews_server.py /opt/ukgames-reviews/ && chown -R www-data:www-data /var/lib/ukgames-reviews
touch /etc/ukgames-reviews.env
cat > /etc/systemd/system/ukgames-reviews.service <<'UNIT'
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
UNIT
systemctl daemon-reload && systemctl enable --now ukgames-reviews
```

and in the site's nginx server block, next to `/api/contact`:

```
location = /api/reviews { proxy_pass http://127.0.0.1:<REVIEWS_PORT>; proxy_set_header X-Real-IP $remote_addr; client_max_body_size 16k; }
```

Then `nginx -t && systemctl reload nginx`. Manage reviews with
`sudo -u www-data python3 /opt/ukgames-reviews/reviews_server.py list|hide ID|show ID|delete ID`.
To update the handler: copy the file to `/opt/ukgames-reviews/` and `systemctl restart ukgames-reviews`.

## Trailers

Each game shows its YouTube trailer (ids in `tools/build.py`: `trailer` in `GAMES`, `BB_TRAILER`). Only the thumbnail
loads with the page; `site.js` puts in the youtube-nocookie player muted while the mouse rests on it and with sound
after a click or tap.

## Page caching

HTML pages are sent with `Cache-Control: no-cache`, so browsers ask the server before showing a page they kept
and a deploy shows at once (an unchanged page costs only a short 304 answer). Without it, browsers kept pages
for a while on their own guess and showed the version from before the last deploy. CSS, JS and images keep
their headers: their URLs carry a content hash (`?v=...`) and change with every edit.

    bash tools/server/html_no_cache.sh            # install, or write the same file again
    bash tools/server/html_no_cache.sh --remove   # take it out

The script writes `/etc/nginx/conf.d/ukgames-html-cache.conf`, tests and reloads nginx, then checks the live
headers; if anything fails it removes the file again.
