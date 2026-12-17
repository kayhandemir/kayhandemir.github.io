#!/usr/bin/env python3
"""Player reviews and star ratings for the games on ukgames.games.

nginx passes /api/reviews here (127.0.0.1:8083).
    GET  /api/reviews  -> for every game: average, count, how many of each star, and the newest visible reviews
    POST /api/reviews  -> {game, name, rating 1-5, text (optional), lang, website (bot trap)}
One review per visitor and game: a second one from the same visitor replaces the first. The visitor is recognised by
a keyed hash of their IP address and the game; the address itself is never stored.

Reviews show at once. Set REVIEWS_MODERATION=hold in /etc/ukgames-reviews.env to keep new ones hidden until you show
them. Manage them on the server:
    python3 reviews_server.py list [game]     newest first, hidden ones marked
    python3 reviews_server.py hide ID
    python3 reviews_server.py show ID
    python3 reviews_server.py delete ID
Python standard library only.
"""

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
PORT = int(os.environ.get("REVIEWS_PORT", "8083"))
REVIEWS_DB = os.environ.get("REVIEWS_DB", "/var/lib/ukgames-reviews/reviews.db")
MODERATION = os.environ.get("REVIEWS_MODERATION", "off").strip().lower()  # "off" or "hold"
GAMES = ("zigzag-mix", "color-blocks", "bumperbrawl")  # the ids in tools/build.py
MAX_BODY_BYTES = 8 * 1024
MAX_NAME = 40
MAX_TEXT = 600
SHOWN_PER_GAME = 30
LIMIT_PER_HOUR = 6
# Reviews are for players, not for adverts: anything that looks like a link is turned away.
LINK_PATTERN = re.compile(r"https?://|www\.|\b[\w-]+\.(com|net|org|io|ru|xyz|top|info|biz|link|site|shop)\b", re.I)
CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")

_lock = threading.Lock()
_recent = {}  # ip -> timestamps of accepted reviews within the last hour
_cache = {"time": 0, "body": None}


def log(text):
    print(text, flush=True)


def connect():
    os.makedirs(os.path.dirname(REVIEWS_DB), exist_ok=True)
    db = sqlite3.connect(REVIEWS_DB, check_same_thread=False)
    db.execute("""CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT, game TEXT NOT NULL, voter TEXT NOT NULL, time INTEGER NOT NULL,
        name TEXT NOT NULL, rating INTEGER NOT NULL, text TEXT NOT NULL, lang TEXT NOT NULL,
        hidden INTEGER NOT NULL DEFAULT 0, UNIQUE (game, voter))""")
    db.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    db.commit()
    return db


DB = None
SECRET = b""


def load_secret(db):
    row = db.execute("SELECT value FROM meta WHERE key = 'secret'").fetchone()
    if row:
        return row[0].encode()
    value = secrets.token_hex(32)
    db.execute("INSERT INTO meta (key, value) VALUES ('secret', ?)", (value,))
    db.commit()
    return value.encode()


def voter_id(ip, game):
    return hmac.new(SECRET, f"{ip}|{game}".encode(), hashlib.sha256).hexdigest()[:32]


def is_rate_limited(ip):
    now = time.time()
    with _lock:
        times = [t for t in _recent.get(ip, []) if now - t < 3600]
        _recent[ip] = times
        if len(times) >= LIMIT_PER_HOUR:
            return True
        times.append(now)
        return False


def clean(value, limit):
    text = CONTROL_CHARS.sub("", str(value or "")).strip()
    return re.sub(r"[ \t]+", " ", text)[:limit]


def build_summary():
    games = {}
    with _lock:
        for game in GAMES:
            rows = DB.execute("SELECT rating, COUNT(*) FROM reviews WHERE game = ? AND hidden = 0 GROUP BY rating",
                              (game,)).fetchall()
            stars = {str(n): 0 for n in range(1, 6)}
            for rating, count in rows:
                stars[str(rating)] = count
            count = sum(stars.values())
            total = sum(int(k) * v for k, v in stars.items())
            latest = DB.execute(
                "SELECT name, rating, text, lang, time FROM reviews WHERE game = ? AND hidden = 0 "
                "ORDER BY (text != '') DESC, time DESC LIMIT ?", (game, SHOWN_PER_GAME)).fetchall()
            games[game] = {
                "count": count, "average": round(total / count, 1) if count else 0, "stars": stars,
                "reviews": [{"name": n, "rating": r, "text": t, "lang": l, "time": tm} for n, r, t, l, tm in latest],
            }
    return json.dumps({"games": games}, ensure_ascii=False).encode("utf-8")


def summary():
    now = time.time()
    if _cache["body"] is None or now - _cache["time"] > 30:
        _cache["body"] = build_summary()
        _cache["time"] = now
    return _cache["body"]


def save(game, voter, name, rating, text, lang):
    """Stores the review; returns "new" or "updated"."""
    hidden = 1 if MODERATION == "hold" else 0
    with _lock:
        existed = DB.execute("SELECT 1 FROM reviews WHERE game = ? AND voter = ?", (game, voter)).fetchone()
        DB.execute(
            "INSERT INTO reviews (game, voter, time, name, rating, text, lang, hidden) VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (game, voter) DO UPDATE SET time = excluded.time, name = excluded.name, "
            "rating = excluded.rating, text = excluded.text, lang = excluded.lang, hidden = excluded.hidden",
            (game, voter, int(time.time()), name, rating, text, lang, hidden))
        DB.commit()
    _cache["body"] = None
    return "updated" if existed else "new"


class Handler(BaseHTTPRequestHandler):
    server_version = "ukgames-reviews"

    def log_message(self, fmt, *args):
        pass  # nginx keeps the access log

    def reply(self, status, body, cache_seconds=0):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", f"public, max-age={cache_seconds}" if cache_seconds else "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] != "/api/reviews":
            return self.reply(404, {"ok": False, "error": "not_found"})
        try:
            return self.reply(200, summary(), cache_seconds=30)
        except sqlite3.Error as ex:
            log(f"read failed: {ex}")
            return self.reply(500, {"ok": False, "error": "server"})

    def do_POST(self):
        if self.path.split("?")[0] != "/api/reviews":
            return self.reply(404, {"ok": False, "error": "not_found"})
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BODY_BYTES:
            return self.reply(413, {"ok": False, "error": "too_large"})
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8", errors="replace"))
        except ValueError:
            return self.reply(400, {"ok": False, "error": "invalid"})
        if not isinstance(data, dict):
            return self.reply(400, {"ok": False, "error": "invalid"})

        # Honeypot: people never see this field; bots fill in every field. Pretend it worked.
        if str(data.get("website", "")).strip():
            return self.reply(200, {"ok": True, "result": "new"})

        game = str(data.get("game", ""))
        name = clean(data.get("name"), MAX_NAME)
        text = clean(data.get("text"), MAX_TEXT)
        lang = "tr" if str(data.get("lang", "")) == "tr" else "en"
        try:
            rating = int(data.get("rating"))
        except (TypeError, ValueError):
            rating = 0
        if game not in GAMES or not name or not 1 <= rating <= 5:
            return self.reply(400, {"ok": False, "error": "invalid"})
        if LINK_PATTERN.search(name) or LINK_PATTERN.search(text):
            return self.reply(400, {"ok": False, "error": "links"})

        ip = self.headers.get("X-Real-IP") or self.client_address[0]
        if is_rate_limited(ip):
            return self.reply(429, {"ok": False, "error": "rate_limited"})
        try:
            result = save(game, voter_id(ip, game), name, rating, text, lang)
        except sqlite3.Error as ex:
            log(f"store failed: {ex}")
            return self.reply(500, {"ok": False, "error": "server"})
        log(f"{result} review for {game}: {rating} stars")
        return self.reply(200, {"ok": True, "result": "held" if MODERATION == "hold" else result})


def admin(args):
    command = args[0]
    if command == "list":
        query = "SELECT id, game, time, rating, hidden, name, text FROM reviews"
        params = ()
        if len(args) > 1:
            query += " WHERE game = ?"
            params = (args[1],)
        for rid, game, tm, rating, hidden, name, text in DB.execute(query + " ORDER BY time DESC", params):
            when = time.strftime("%Y-%m-%d %H:%M", time.gmtime(tm))
            mark = " [hidden]" if hidden else ""
            print(f"#{rid} {when} {game} {'*' * rating}{mark} {name}: {text}")
        return 0
    if command in ("hide", "show", "delete") and len(args) == 2:
        rid = int(args[1].lstrip("#"))
        if command == "delete":
            changed = DB.execute("DELETE FROM reviews WHERE id = ?", (rid,)).rowcount
        else:
            changed = DB.execute("UPDATE reviews SET hidden = ? WHERE id = ?", (1 if command == "hide" else 0, rid)).rowcount
        DB.commit()
        print(f"{command}: {'done' if changed else 'no review #' + str(rid)}")
        return 0 if changed else 1
    print(__doc__)
    return 2


def main():
    global DB, SECRET
    DB = connect()
    SECRET = load_secret(DB)
    if len(sys.argv) > 1:
        return admin(sys.argv[1:])
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    log(f"reviews server on {HOST}:{PORT}, moderation {MODERATION}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
