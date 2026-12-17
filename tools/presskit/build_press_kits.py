"""Builds the press kit pages served at ukgames.games/<game>/press/.

Each kit is a static folder: index.html, the files (trailer, key art, screenshots, logo), small JPEG
thumbnails for the page and two zips (everything, images only). The folders are uploaded to
/var/www/ukgames.games/games/<game>/press on the VPS, outside the html folder that deploy.sh replaces.

    python tools/presskit/build_press_kits.py [game ...]     # default: all games, output in OUT

Needs ffmpeg/ffprobe on PATH and Pillow.
"""
import html
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image

OUT = Path(r"D:/GitHubProjeler/BumperBrawl/Builds/PressKit")
SRC = OUT / "_sources"  # per-game source files gathered for the kits (Play listing images, trailers)
EMAIL = "studioukgames@gmail.com"
YOUTUBE = "https://www.youtube.com/@playukgames"
SITE = "https://ukgames.games"

BB_STORE = Path(r"D:/GitHubProjeler/BumperBrawl/Builds/StoreAssets")

GAMES = {
    "bumperbrawl": {
        "name": "Bumper Brawl",
        "file_prefix": "BumperBrawl",
        "summary": "A chaotic 3D car arena game. Smash rival jeeps, grab mystery boxes and be the last one standing. "
                   "Desktop and mobile, online multiplayer, 17 languages.",
        "facts": [
            ("Developer", "UK Games (Uğur Kayhandemir), Türkiye"),
            ("Genre", "Car combat, arena, online multiplayer"),
            ("Platforms", "Android (Google Play), web browser"),
            ("Price", "Free to play"),
            ("Content", "4 modes, 8 maps, 13 weapons"),
        ],
        "links": [
            ("Play in the browser", SITE + "/bumperbrawl/play/"),
            ("Google Play", "https://play.google.com/store/apps/details?id=com.ukgames.bumperbrawl"),
            ("itch.io", "https://kayhandemir.itch.io/bumper-brawl"),
            ("Trailer on YouTube", "https://youtu.be/0aRNEckwSUw"),
        ],
        "logo": "img/logo.png",
        "trailer": BB_STORE / "YouTube/trailer/BumperBrawl_Trailer_v2.mp4",
        "trailer_web": BB_STORE / "YouTube/trailer/BumperBrawl_Trailer_v2_preview720.mp4",
        "sections": [
            ("Key art and covers", [
                ("img/poster_1920x1080.png", "Key art"),
                ("img/poster_3840x2160.png", "Key art, 4K"),
                ("img/poster_boom_1920x1080.png", "Key art, explosion"),
                ("img/cover_landscape_1920x1080.png", "Cover, landscape"),
                ("img/cover_portrait_800x1200.png", "Cover, portrait"),
                ("img/cover_square_800x800.png", "Cover, square"),
                ("img/itch_cover_630x500.png", "Cover, small"),
            ]),
            ("Screenshots", [
                (("img/screenshots/01_smash.png", BB_STORE / "Play/01_smash.png"), "Smash your rivals"),
                (("img/screenshots/02_weapons.png", BB_STORE / "Play/02_weapons.png"), "Mystery box weapons"),
                (("img/screenshots/03_ram.png", BB_STORE / "Play/03_ram.png"), "Ramming in Downtown"),
                (("img/screenshots/04_blades.png", BB_STORE / "Play/04_blades.png"), "Spinning blades"),
                (("img/screenshots/05_shield.png", BB_STORE / "Play/05_shield.png"), "Shield and spikes"),
                (("img/screenshots/06_modes.png", BB_STORE / "Play/06_modes.png"), "Game modes"),
                (("img/screenshots/07_garage.png", BB_STORE / "Play/07_garage.png"), "Garage"),
                (("img/screenshots/08_chest.png", BB_STORE / "Play/08_chest.png"), "Reward chest"),
                ("img/screenshot_nologo_1920x1080.png", "Gameplay, no captions"),
            ]),
            ("Logo and icon", [
                ("img/logo.png", "Logo, transparent PNG"),
                (("img/icon_512.png", BB_STORE / "play_icon_v2_512.png"), "App icon"),
            ]),
        ],
    },
    "zigzag-mix": {
        "name": "ZigZag Mix",
        "file_prefix": "ZigZagMix",
        "summary": "Tap to switch direction and keep your runner on a zigzag path that keeps getting faster. "
                   "Eat fruit for energy and a higher score, then spend it on new characters.",
        "facts": [
            ("Developer", "UK Games (Uğur Kayhandemir), Türkiye"),
            ("Genre", "Arcade, endless runner, 3D"),
            ("Platforms", "Android (Google Play)"),
            ("Price", "Free to play"),
            ("Downloads", "15,000+"),
        ],
        "links": [
            ("Google Play", "https://play.google.com/store/apps/details?id=com.UGame.ZigZagMix"),
            ("Trailer on YouTube", "https://youtu.be/H3s66MvDsDA"),
        ],
        "logo": "img/icon_512.png",
        "trailer": "SRC/trailer.mp4",
        "sections": "SRC/sections.json",
    },
    "color-blocks": {
        "name": "Color Blocks",
        "file_prefix": "ColorBlocks",
        "summary": "The classic brick game from the handheld consoles of your childhood. Move and rotate the falling "
                   "blocks, clear full lines and push your score higher, offline and anywhere.",
        "facts": [
            ("Developer", "UK Games (Uğur Kayhandemir), Türkiye"),
            ("Genre", "Puzzle, retro block game"),
            ("Platforms", "Android (Google Play), plays offline"),
            ("Price", "Free to play"),
        ],
        "links": [
            ("Google Play", "https://play.google.com/store/apps/details?id=com.UKGames.ColorBlocks"),
            ("Trailer on YouTube", "https://youtu.be/xYxiiKeGeCI"),
        ],
        "logo": "img/icon_512.png",
        "trailer": "SRC/trailer.mp4",
        "sections": "SRC/sections.json",
    },
}

THUMB_W = 720


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def probe(path):
    out = json.loads(run("ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)))
    v = next(s for s in out["streams"] if s["codec_type"] == "video")
    return float(out["format"]["duration"]), int(v["width"]), int(v["height"])


def first_frame_luma(path, seconds=0.0):
    """Average luma (0-255) of the frame at `seconds`."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(seconds), "-i", str(path), "-frames:v", "1",
                          "-vf", "signalstats,metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    vals = [float(line.split("=")[-1]) for line in out.splitlines() if "YAVG=" in line]
    return vals[0] if vals else 0.0


def black_start_end(path):
    """End time of a black stretch at the very start, or 0."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-t", "15", "-i", str(path), "-vf",
                          "blackdetect=d=0.01:pix_th=0.10:pic_th=0.90", "-an", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    for line in out.splitlines():
        if "black_start:" in line:
            parts = dict(p.split(":") for p in line.split("]")[-1].split() if ":" in p)
            if float(parts["black_start"]) < 0.05:
                return float(parts["black_end"])
    return 0.0


def mb(path):
    return path.stat().st_size / 1e6


def fmt_mb(n):
    return f"{n:.0f} MB" if n >= 10 else f"{n:.1f} MB"


def image_size(path):
    with Image.open(path) as im:
        return im.size


def make_thumb(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (13, 15, 19))
        bg.paste(im, mask=im.split()[3])
        w, h = bg.size
        if w > THUMB_W:
            bg = bg.resize((THUMB_W, round(h * THUMB_W / w)), Image.LANCZOS)
        bg.save(dst, "JPEG", quality=82, optimize=True, progressive=True)


def prepare_trailer(game, src, web_src, kit, log):
    """Copies the trailer, trims a black opening if there is one, makes the web copy and the poster."""
    prefix = GAMES[game]["file_prefix"]
    height = probe(src)[2]
    full = kit / "video" / f"{prefix}_Trailer_{height}p.mp4"
    web = kit / "video" / f"{prefix}_Trailer_720p.mp4"
    poster = kit / "video" / "poster.jpg"
    full.parent.mkdir(parents=True, exist_ok=True)

    black_end = black_start_end(src)
    luma0 = first_frame_luma(src)
    log.append(f"trailer source {src.name}: first-frame luma {luma0:.0f}, black opening {black_end:.2f}s")
    if black_end > 0 or luma0 < 16:
        cut = max(black_end, 0.05)
        log.append(f"  trimming {cut:.2f}s of black from the start")
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{cut:.3f}", "-i", str(src), "-c:v", "libx264", "-crf", "18",
            "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
            str(full))
        web_src = None
    else:
        # Same file, with the index at the front so it plays before it has fully loaded.
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-c", "copy", "-movflags", "+faststart", str(full))

    if height <= 720:
        web = full  # already small enough to play on the page
    elif web_src is not None and Path(web_src).exists():
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(web_src), "-c", "copy", "-movflags", "+faststart", str(web))
    else:
        run("ffmpeg", "-y", "-loglevel", "error", "-i", str(full), "-vf", "scale=-2:720", "-c:v", "libx264",
            "-crf", "23", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", str(web))
    run("ffmpeg", "-y", "-loglevel", "error", "-i", str(web), "-frames:v", "1", "-q:v", "3", str(poster))

    for f in dict.fromkeys((full, web)):
        luma = first_frame_luma(f)
        log.append(f"  {f.name}: {fmt_mb(mb(f))}, first-frame luma {luma:.0f}")
        if luma < 16:
            raise SystemExit(f"{f} still starts on a black frame")
    dur, w, h = probe(full)
    return full, web, poster, dur, (w, h)


def load_sections(game, kit):
    cfg = GAMES[game]
    sections = cfg["sections"]
    if isinstance(sections, str):
        sections = json.loads((SRC / game / "sections.json").read_text(encoding="utf-8"))
        sections = [(title, [((rel, SRC / game / src), label) for rel, src, label in items])
                    for title, items in sections]
    return sections


def build(game):
    cfg = GAMES[game]
    kit = OUT / game
    live = OUT / "_live" / game  # files already on the server (Bumper Brawl's original kit)
    if kit.exists():
        shutil.rmtree(kit)
    kit.mkdir(parents=True)
    log = []

    # Files
    cards = []
    for title, items in load_sections(game, kit):
        row = []
        for item, label in items:
            if isinstance(item, tuple):
                rel, src = item
            else:
                rel, src = item, live / item
            dst = kit / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            thumb = kit / "thumbs" / (Path(rel).stem + ".jpg")
            make_thumb(dst, thumb)
            w, h = image_size(dst)
            row.append((rel, thumb.relative_to(kit).as_posix(), label, w, h, dst.suffix[1:].upper(), mb(dst)))
        cards.append((title, row))

    # Trailer
    tsrc = cfg["trailer"]
    tsrc = SRC / game / "trailer.mp4" if isinstance(tsrc, str) else tsrc
    full, web, poster, dur, (vw, vh) = prepare_trailer(game, tsrc, cfg.get("trailer_web"), kit, log)

    # Zips (media is already compressed, so the files are stored as they are)
    prefix = cfg["file_prefix"]
    folder = f"{prefix}-press-kit"
    zip_all = kit / f"{prefix}-press-kit.zip"
    zip_img = kit / f"{prefix}-press-kit-images.zip"
    images = [kit / rel for _, row in cards for rel, *_ in row]
    images = list(dict.fromkeys(images))
    with zipfile.ZipFile(zip_img, "w", zipfile.ZIP_STORED) as z:
        for f in images:
            z.write(f, f"{folder}/{f.relative_to(kit).as_posix()}")
    with zipfile.ZipFile(zip_all, "w", zipfile.ZIP_STORED) as z:
        z.write(full, f"{folder}/video/{full.name}")
        for f in images:
            z.write(f, f"{folder}/{f.relative_to(kit).as_posix()}")
        z.writestr(f"{folder}/README.txt", readme(cfg, full.name))

    (kit / "index.html").write_text(page(cfg, cards, full, web, poster, dur, (vw, vh), zip_all, zip_img),
                                    encoding="utf-8")
    log.append(f"zip all {fmt_mb(mb(zip_all))}, images {fmt_mb(mb(zip_img))}")
    print(f"== {game}\n  " + "\n  ".join(log))


def readme(cfg, trailer_name):
    lines = [f"{cfg['name']} press kit - UK Games", "", cfg["summary"], ""]
    lines += [f"{k}: {v}" for k, v in cfg["facts"]]
    lines += [""] + [f"{k}: {v}" for k, v in cfg["links"]]
    lines += ["", f"Trailer: video/{trailer_name}",
              f"These files may be used to write about and promote {cfg['name']}.",
              f"Contact: {EMAIL}", ""]
    return "\r\n".join(lines)


def page(cfg, cards, full, web, poster, dur, vsize, zip_all, zip_img):
    e = html.escape
    name = cfg["name"]
    mins, secs = divmod(round(dur), 60)
    facts = "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in cfg["facts"])
    links = " · ".join(f'<a href="{e(u)}" rel="noopener">{e(t)}</a>' for t, u in cfg["links"])
    kits = "".join(f'<a href="/{slug}/press/"{" aria-current=\"page\"" if g is cfg else ""}>{e(g["name"])}</a>'
                   for slug, g in GAMES.items())
    sections = []
    for title, row in cards:
        items = []
        for rel, thumb, label, w, h, ext, size in row:
            items.append(
                f'<figure class="card"><a class="img" href="{e(rel)}" target="_blank">'
                f'<img src="{e(thumb)}" alt="{e(label)}" loading="lazy"></a>'
                f'<figcaption>{e(label)} <span>{w}×{h} {ext}, {fmt_mb(size)}</span>'
                f'<a class="dl" href="{e(rel)}" download>Download</a></figcaption></figure>')
        sections.append(f'<section><h2>{e(title)}</h2><div class="grid">{"".join(items)}</div></section>')
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(name)} Press Kit</title>
<meta name="robots" content="noindex">
<meta name="description" content="{e(name)} press kit: trailer, key art, screenshots and logo.">
<link rel="stylesheet" href="/assets/fonts/fonts.css">
<style>
  /* Colours and header follow the dark theme of ukgames.games (assets/site.css). */
  :root {{ --bg:#0d1322; --card:#172036; --text:#eef3ff; --muted:#a9b7d4; --accent:#ffb627; --blast:#ff7a1a; --line:#56699a;
          --font-display:"Bungee", "Arial Black", Impact, sans-serif; --font-mono:"DM Mono", ui-monospace, Consolas, monospace;
          color-scheme:dark; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--text); font:16px/1.5 "Rethink Sans", "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }}
  .site-header {{ position:sticky; top:0; z-index:20; background:rgba(13,19,34,.92); backdrop-filter:blur(8px); border-bottom:3px solid #04070e; }}
  .site-header .wrap {{ max-width:1160px; margin:0 auto; padding:0 16px; display:flex; flex-wrap:wrap; align-items:center; gap:8px 16px; min-height:68px; }}
  .site-header .nav {{ margin-left:auto; }}
  .wordmark {{ display:inline-flex; align-items:center; gap:3px; font-family:var(--font-display); font-size:22px; line-height:1; text-decoration:none; color:var(--text); }}
  .wordmark b {{ font-weight:400; background:var(--text); color:var(--bg); padding:5px 6px 3px; border-radius:3px; }}
  .nav {{ display:flex; flex-wrap:wrap; align-items:center; gap:6px clamp(10px, 2.2vw, 26px); }}
  .nav a {{ color:var(--text); text-decoration:none; font-weight:700; font-size:15px; }}
  .nav a:hover {{ color:var(--blast); }}
  .lang {{ font-family:var(--font-mono); font-size:13px; font-weight:500; letter-spacing:.06em; border:2px solid var(--line); border-radius:999px; padding:4px 10px; color:var(--text); text-decoration:none; }}
  .lang:hover {{ background:var(--text); color:var(--bg) !important; }}
  /* Phones: logo and TR on the first row, the menu on one row under them (it scrolls sideways if it ever has to). */
  @media (max-width:560px) {{ .site-header {{ position:static; }} .site-header .wrap {{ padding:10px 16px; }}
    .site-header .nav {{ order:3; flex:1 1 100%; margin-left:0; flex-wrap:nowrap; overflow-x:auto; gap:16px; padding-bottom:2px; }}
    .site-header .lang {{ margin-left:auto; }} .nav a {{ font-size:14px; white-space:nowrap; }} }}
  .kits {{ display:flex; flex-wrap:wrap; align-items:center; gap:8px; margin-bottom:26px; font-size:14px; color:var(--muted); }}
  .kits a {{ color:var(--text); text-decoration:none; border:2px solid var(--line); border-radius:999px; padding:3px 12px; }}
  .kits a:hover {{ border-color:var(--accent); }}
  .kits a[aria-current] {{ background:var(--accent); border-color:var(--accent); color:#14161c; font-weight:700; }}
  @media (max-width:560px) {{ .kits > span {{ flex-basis:100%; }} .kits a {{ font-size:13px; padding:3px 10px; }} }}
  main {{ max-width:1160px; margin:0 auto; padding:28px 16px 64px; }}  /* same width as the header, so the edges line up */
  .intro {{ display:flex; flex-wrap:wrap; align-items:center; gap:24px; margin-bottom:20px; }}
  .intro img {{ width:180px; height:auto; border-radius:16px; }}
  .intro > div {{ flex:1 1 320px; }}
  h1 {{ margin:0; font-size:30px; }}
  h2 {{ margin:36px 0 14px; font-size:21px; }}
  p {{ color:var(--muted); margin:6px 0 0; }}
  a {{ color:var(--accent); }}
  dl {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(180px, 1fr)); gap:4px 20px; margin:14px 0 0; font-size:14px; }}
  dt {{ color:var(--muted); }}
  dd {{ margin:0 0 6px; }}
  .links {{ margin-top:10px; font-size:15px; }}
  .links a, .vmeta a {{ white-space:nowrap; }}  /* a link never breaks in the middle */
  .buttons {{ display:flex; flex-wrap:wrap; gap:10px; margin:22px 0 6px; }}
  .btn {{ display:inline-block; padding:10px 18px; border-radius:8px; background:var(--accent); color:#14161c; font-weight:700; text-decoration:none; }}
  .btn.alt {{ background:transparent; color:var(--accent); border:2px solid var(--accent); padding:8px 16px; }}
  @media (max-width:560px) {{ .buttons .btn {{ flex:1 1 100%; text-align:center; }} .intro img {{ width:140px; }} }}
  video {{ display:block; width:100%; aspect-ratio:{vsize[0]}/{vsize[1]}; background:#000; border-radius:10px; }}
  .vmeta {{ font-size:14px; margin-top:8px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(240px, 1fr)); gap:16px; }}
  .card {{ margin:0; background:var(--card); border-radius:10px; overflow:hidden; }}
  .card a.img {{ display:flex; align-items:center; justify-content:center; height:190px; background:#0d0f13; }}
  .card img {{ max-width:100%; max-height:190px; display:block; }}
  figcaption {{ padding:10px 12px; font-size:14px; }}
  figcaption span {{ display:block; color:var(--muted); }}
  figcaption a.dl {{ font-size:13px; }}
  footer {{ margin-top:40px; font-size:14px; color:var(--muted); }}
</style>
</head>
<body>
<header class="site-header">
  <div class="wrap">
    <a class="wordmark" href="/" aria-label="UKGames home">UK<b>GAMES</b></a>
    <nav class="nav" aria-label="Main">
      <a href="/#games">Games</a><a href="/#bumperbrawl">Bumper Brawl</a><a href="/#about">About</a><a href="/#contact">Contact</a><a href="/guide/">Guide</a>
    </nav>
    <a class="lang" href="/tr/" hreflang="tr" lang="tr" title="Türkçe">TR</a>
  </div>
</header>
<main>
  <nav class="kits" aria-label="Press kits"><span>Press kits:</span> {kits}</nav>
  <div class="intro">
    <img src="{e(cfg['logo'])}" alt="{e(name)} logo">
    <div>
      <h1>{e(name)} Press Kit</h1>
      <p>{e(cfg['summary'])}</p>
      <p class="links">{links}</p>
    </div>
  </div>
  <dl>{facts}</dl>

  <div class="buttons">
    <a class="btn" href="{zip_all.name}" download>Download everything (ZIP, {fmt_mb(mb(zip_all))})</a>
    <a class="btn alt" href="{zip_img.name}" download>Images only (ZIP, {fmt_mb(mb(zip_img))})</a>
  </div>

  <section>
    <h2>Trailer</h2>
    <video controls preload="metadata" playsinline poster="video/{poster.name}">
      <source src="video/{web.name}" type="video/mp4">
    </video>
    <p class="vmeta">{mins}:{secs:02d} · <a href="video/{full.name}" download>Download MP4, {vsize[0]}×{vsize[1]} ({fmt_mb(mb(full))})</a>
{"" if web == full else f' · <a href="video/{web.name}" download>720p ({fmt_mb(mb(web))})</a>'}</p>
  </section>

  {"".join(sections)}

  <footer>© UK Games. These files may be used to write about and promote {e(name)}.
    Press contact: <a href="mailto:{EMAIL}">{EMAIL}</a> · <a href="{YOUTUBE}">YouTube</a> · <a href="{SITE}/">ukgames.games</a></footer>
</main>
</body>
</html>
"""


if __name__ == "__main__":
    for g in sys.argv[1:] or GAMES:
        build(g)
