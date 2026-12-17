"""Builds the UKGames static site (English at /, Turkish at /tr/) for GitHub Pages.

Run from the repository root:  python tools/build.py
Edit the texts in STRINGS / GAMES below, then rebuild and commit the generated HTML.
Legal texts (privacy policy, terms) live in tools/content/*.html.
"""
import re
import hashlib
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = ROOT / "tools" / "content"
SITE = "https://ukgames.games"
# Where the site used to live; visitors there are sent to the same page on SITE.
OLD_HOSTS_PATTERN = r"\.github\.io$"
# The web build, served from this site (nginx alias, outside the html folder that deploy.sh replaces).
PLAY_URL = "/bumperbrawl/play/"
ITCH_URL = "https://kayhandemir.itch.io/bumper-brawl"
BB_PLAY_URL = "https://play.google.com/store/apps/details?id=com.ukgames.bumperbrawl"
# YouTube ids of the trailers (channel @playukgames); the games' ids are in GAMES.
BB_TRAILER = "0aRNEckwSUw"
EMAIL = "studioukgames@gmail.com"
GA_ID = "G-E5WFC0MHFP"
# AdSense publisher id: its script on every page lets AdSense check the site (and serves ads only where we place
# them; Auto ads stay off in AdSense). The game page loads it itself (WebGL template).
ADSENSE_CLIENT = "ca-pub-1260030724213776"
YEAR = 2026


def asset_url(rel):
    # Content hash in the query string, so browsers fetch the new file right after a deploy.
    digest = hashlib.sha1((ROOT / rel.lstrip("/")).read_bytes()).hexdigest()[:8]
    return f"{rel}?v={digest}"


SOCIALS = [
    ("Instagram", "https://www.instagram.com/playukgames/",
     '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/></svg>'),
    ("YouTube", "https://www.youtube.com/@playukgames",
     '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M23 7.2a3 3 0 0 0-2.1-2.1C19 4.6 12 4.6 12 4.6s-7 0-8.9.5A3 3 0 0 0 1 7.2 31 31 0 0 0 .5 12a31 31 0 0 0 .5 4.8 3 3 0 0 0 2.1 2.1c1.9.5 8.9.5 8.9.5s7 0 8.9-.5a3 3 0 0 0 2.1-2.1 31 31 0 0 0 .5-4.8 31 31 0 0 0-.5-4.8zM9.75 15.02V8.98L15.5 12z"/></svg>'),
    ("TikTok", "https://www.tiktok.com/@playukgames",
     '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M16.6 2h-3.3v13.3a2.9 2.9 0 1 1-2.9-2.9c.3 0 .6 0 .9.1V9.1a6.3 6.3 0 1 0 5.3 6.2V8.6a7.8 7.8 0 0 0 4.4 1.4V6.7a4.5 4.5 0 0 1-4.4-4.7z"/></svg>'),
    ("LinkedIn", "https://www.linkedin.com/in/u%C4%9Fur-kayhandemir",
     '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9h4v12H3zM9 9h3.8v1.7h.05c.53-1 1.83-2.05 3.77-2.05C20.6 8.65 21 11.2 21 14.5V21h-4v-5.8c0-1.4-.03-3.2-1.95-3.2-1.95 0-2.25 1.52-2.25 3.1V21H9z"/></svg>'),
]

THEME_ICONS = ('<svg class="moon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M20.7 14.6A8.5 8.5 0 0 1 9.4 3.3a8.5 8.5 0 1 0 11.3 11.3z"/></svg>'
               '<svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2" fill="currentColor"/><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></svg>')

PLAY_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M4.2 2.4c-.3.3-.4.7-.4 1.2v16.8c0 .5.1.9.4 1.2l9.3-9.6zM14.7 13.2l2.6 2.7-11 6.3zm0-2.4L6.3 1.8l11 6.3zm3.9 4.4 2.9-1.7c.8-.5.8-1.6 0-2.1l-2.9-1.7-2.8 2.8z"/></svg>'

GAMES = [
    {
        "id": "zigzag-mix", "name": "ZigZag Mix", "css": "", "press": "/zigzag-mix/press/", "trailer": "H3s66MvDsDA",
        "url": "https://play.google.com/store/apps/details?id=com.UGame.ZigZagMix",
        "icon": "/img/zigzag-icon.jpg", "shots": [f"/img/zigzag-{i}.jpg" for i in range(1, 5)],
        "en": {
            "tags": ["Arcade", "Endless runner", "3D"],
            "text": "Tap to switch direction and keep your runner on a zigzag path that keeps getting faster. "
                    "Eat fruit for energy and a higher score, then spend it on new characters.",
            "stats": [("15K+", "downloads"), ("Free", "to play"), ("Android", "Google Play")],
        },
        "tr": {
            "tags": ["Arcade", "Sonsuz koşu", "3D"],
            "text": "Ekrana dokunarak yön değiştir ve koşucunu gittikçe hızlanan zikzak yolda tut. "
                    "Enerji ve daha yüksek skor için meyveleri topla, sonra onlarla yeni karakterler aç.",
            "stats": [("15K+", "indirme"), ("Ücretsiz", "oyna"), ("Android", "Google Play")],
        },
    },
    {
        "id": "color-blocks", "name": "Color Blocks", "css": "console", "press": "/color-blocks/press/", "trailer": "xYxiiKeGeCI",
        "url": "https://play.google.com/store/apps/details?id=com.UKGames.ColorBlocks",
        "icon": "/img/colorblocks-icon.jpg", "shots": [f"/img/colorblocks-{i}.jpg" for i in range(1, 4)],
        "en": {
            "tags": ["Puzzle", "Retro", "Offline"],
            "text": "The classic brick game from the handheld consoles of your childhood. Move and rotate the falling "
                    "blocks, clear full lines and push your score higher, offline and anywhere.",
            "stats": [("100+", "downloads"), ("Free", "to play"), ("Offline", "no internet needed")],
        },
        "tr": {
            "tags": ["Bulmaca", "Retro", "Çevrimdışı"],
            "text": "Çocukluğunun el konsollarındaki klasik tuğla oyunu. Düşen blokları çevir ve yerleştir, dolu "
                    "satırları temizle ve skorunu yükselt. İnternet olmadan, her yerde.",
            "stats": [("100+", "indirme"), ("Ücretsiz", "oyna"), ("Çevrimdışı", "internet gerekmez")],
        },
    },
]

STRINGS = {
    "en": {
        "lang": "en", "prefix": "", "other": "tr", "other_label": "TR", "other_name": "Türkçe",
        "title": "UKGames | Indie games made with Unity",
        "description": "UKGames is an indie studio in Bursa, Turkey. Play Bumper Brawl, an online car combat game, "
                       "on Android and in your browser, and ZigZag Mix and Color Blocks on Google Play.",
        "nav": ["Games", "Bumper Brawl", "About", "Contact"],
        "eyebrow": "Indie studio · Bursa, Turkey",
        "h1": 'Small studio.<br><span class="hl">Loud games.</span>',
        "lede": "UKGames is Uğur Kayhandemir's one-person studio. I build arcade, puzzle and online multiplayer games "
                "with Unity and C#, tuned to run smoothly on everyday phones and right in the browser.",
        "cta_games": "See the games", "cta_smash": "Play Bumper Brawl",
        "facts": [("3", "games on Google Play"), ("15K+", "ZigZag Mix downloads"), ("Unity", "C# · URP")],
        "poster_tag": "Play now", "poster_title": "Bumper Brawl",
        "poster_alt": "Bumper Brawl: cars crashing into each other in a city arena",
        "games_h": "Games", "games_p": "Free to play on Google Play.",
        "shots_alt": "{name} screenshot {n}",
        "play_small": "Get it on", "play_big": "Google Play",
        "smash_label": "Play now · free",
        "smash_intro": "Free car combat on Android and in your browser. Hit Quick Play and you are in a match "
                       "against bots within seconds: grab weapons from mystery boxes, ram the others off the road and "
                       "smash more cars than anyone before the clock runs out. Formerly known as SmashJeeps.",
        "smash_features": [
            ("R", "Thirteen weapons in the mystery boxes", "Rockets, homing rockets, TNT, mines, spikes, spinning blades, oil slicks, shields, a beam gun, a machine gun, a flamethrower, a flame shield, and fake boxes that blow up on whoever grabs them. Fire up NOS to catch anyone, and save God Mode for the right moment: while it lasts, every car you touch is smashed."),
            ("⚑", "Four modes", "Smash the most cars, grab the most gold in Gold Rush, be the last car standing in Last Car Standing, or pass on the ticking bomb in Bomb Tag when you create your own game."),
            ("◎", "Eight maps that open as you level up", "Start in Pine Forest and Race Stadium, then open Graveyard by night, Downtown, Desert Canyon, City Plaza, Grand Prix and Moon Base. Rain, wind and thunderstorms roll in at random, and a wet road loses its grip."),
            ("⇄", "Quick Play or play with friends", "Quick Play starts at once on your device, with a short tutorial in your very first match. Create Game opens a room on our servers in Europe; friends join from the lobby list and bots fill the empty places."),
            ("✓", "Levels, quests and the garage", "Level up, open reward chests, finish daily quests for gold and XP and buy skills mid-match in the market. In the garage, unlock new cars, paint them, add stickers and upgrade them. Your profile follows you."),
        ],
        "play_h": "Play Bumper Brawl",
        "play_here": "Play now",
        "press_kit": "Press kit",
        "play_soon": "Free on Android and in your browser",
        "cover_alt": "Bumper Brawl cover art",
        "about_h": "About",
        "about_p": [
            "Hi, I'm <strong>Uğur Kayhandemir</strong>. I make games with the <strong>Unity</strong> engine, and I care about clean C# code, optimized graphics and controls that feel right.",
            "UKGames started with small mobile games on Google Play. Bumper Brawl, my first online multiplayer game, is free to play on Android through Google Play and in the browser, here and on itch.io.",
        ],
        "about_facts": [("Based in", "Bursa", "Yıldırım, Türkiye"), ("Engine", "Unity", "C#, URP, Netcode, Addressables"),
                        ("Published", "3 games", "Google Play"), ("Latest", "Bumper Brawl", "Online multiplayer")],
        "contact_h": "Say hello",
        "contact_p": "Questions about a game, a bug report, a collaboration idea or anything else: send me an email and I'll get back to you.",
        "live": {"badge": "Live", "label": "Bumper Brawl right now",
                 "online": "{n} players online now", "online_one": "1 player online now", "in_match": "{n} in a match",
                 "today_matches": "{n} matches played today", "today_rooms": "{n} games created today",
                 "today_sessions": "Game opened {n} times today", "top_map": "Most played map today: {map}",
                 "total_matches": "{n} matches all time", "total_hours": "{n} hours of brawling",
                 "peak": "Record: {n} players at once",
                 "net_rate": "Game servers moving {n} Mbit/s right now", "net_month": "{n} GB of game traffic this month",
                 "recent_match": "{mode} on {map} just ended with {n} players",
                 "recent_match_one": "{mode} on {map} just ended with 1 player",
                 "recent_match_bots": "{mode} on {map} just ended", "recent_room": "A player created a new game",
                 "now": "just now", "min": "{n} min ago", "hour": "{n} h ago",
                 "info": ["Bumper Brawl is free to play in your browser, on phones and computers",
                          "Quick Play starts a match against bots in seconds",
                          "Four modes: Smash, Gold Rush, Last Car Standing and Bomb Tag",
                          "Eight maps that open as you level up, now with Grand Prix and Moon Base",
                          "Thirteen weapons in the mystery boxes, from homing rockets to flamethrowers",
                          "New in the update: beam gun, machine gun, flamethrower and flame shield",
                          "God Mode: while it lasts, every car you touch is smashed",
                          "Daily quests, reward chests and a garage full of cars, paints and stickers",
                          "Create Game opens a room on our own servers in Europe", "Now on Google Play for Android"]},
        "trailer": {"label": "Trailer", "play": "Play the {name} trailer", "hover": "Hover to play", "tap": "Tap to play"},
        "share": {"label": "Tell a friend", "share": "Share", "copy": "Copy link", "copied": "Link copied",
                  "email": "Email", "subject": "Try {name}", "text": "Try {name}, a free game by UKGames"},
        "reviews": {"h": "Player reviews", "open": "Read reviews and rate", "none": "No reviews yet. Be the first!",
                    "count": "{n} reviews", "count_one": "1 review", "out_of": "{avg} out of 5",
                    "rating": "Your rating", "star": "{n} stars", "star_one": "1 star",
                    "name": "Your name", "text": "Your review (optional)", "send": "Send review",
                    "sending": "Sending...", "new": "Thanks! Your review is up.", "updated": "Your review was updated.",
                    "held": "Thanks! Your review will show after a quick check.",
                    "invalid": "Pick 1 to 5 stars and write your name.", "links": "Please leave links out of the review.",
                    "limited": "Too many reviews from here. Please try again in an hour.",
                    "error": "The review couldn't be sent. Please try again later.",
                    "note": "Your name, stars and review are shown here for everyone. One review per game; sending again replaces it.",
                    "privacy": "Privacy Policy"},
        "copy": "Copy", "copied": "Copied", "theme": "Switch between light and dark theme",
        "form": {"name": "Your name", "email": "Your email", "message": "Your message", "send": "Send message",
                 "sending": "Sending...", "sent": "Thanks! Your message is on its way. I'll reply by email.",
                 "invalid": "Please write your name, a valid email address and a message.",
                 "limited": "Too many messages from here. Please try again in an hour.",
                 "error": "The message couldn't be sent. Please email me instead.",
                 "note": "I use your name and email only to reply.", "privacy": "Privacy Policy",
                 "noscript": "The form needs JavaScript. You can email me instead."},
        "privacy": "Privacy Policy", "terms": "Terms of Use",
        "rights": f"© {YEAR} UKGames",
        "consent": {"text": "May we use Google Analytics cookies to see how the site is used? They are set only if you accept.",
                    "accept": "Accept", "reject": "Reject", "settings": "Cookie settings"},
        "notfound_h": "Page not found", "notfound_p": "This page doesn't exist or has moved.", "home": "Back to home",
        "redirect": "This page has moved.", "redirect_link": "Continue",
        "legal_alt": ("Türkçe", "tr"),
        "guide": {"nav": "Guide", "name": "Bumper Brawl Guide", "home": "Guide",
                  "title": "Bumper Brawl Guide: how to play, weapons, modes and maps",
                  "description": "Everything about Bumper Brawl, the free online car combat game: controls, the thirteen "
                                 "weapons, the four modes, the eight maps, progress and the garage, tips and FAQ.",
                  "intro": "Bumper Brawl is a free car combat game for the browser and Android. These pages explain "
                           "how it works, from your first match to the last map, written by the developer.",
                  "read": "Read", "prev": "Previous", "next": "Next", "all": "All guide pages",
                  "cta_h": "Ready to play?", "cta_p": "Free in your browser, no download, or on Android.",
                  "cta_button": "Guide", "home_link": "Read the Bumper Brawl guide"},
    },
    "tr": {
        "lang": "tr", "prefix": "/tr", "other": "en", "other_label": "EN", "other_name": "English",
        "title": "UKGames | Unity ile geliştirilen bağımsız oyunlar",
        "description": "UKGames, Bursa'da bağımsız bir oyun stüdyosu. Online araba savaşı oyunu Bumper Brawl'u Android'de ve tarayıcında, "
                       "ZigZag Mix ve Color Blocks'u Google Play'de oyna.",
        "nav": ["Oyunlar", "Bumper Brawl", "Hakkımda", "İletişim"],
        "eyebrow": "Bağımsız stüdyo · Bursa",
        "h1": 'Küçük stüdyo.<br><span class="hl">Gürültülü oyunlar.</span>',
        "lede": "UKGames, Uğur Kayhandemir'in tek kişilik stüdyosu. Unity ve C# ile, her telefonda ve doğrudan "
                "tarayıcıda akıcı çalışan arcade, bulmaca ve online çok oyunculu oyunlar geliştiriyorum.",
        "cta_games": "Oyunlara bak", "cta_smash": "Bumper Brawl'u oyna",
        "facts": [("3", "oyun Google Play'de"), ("15K+", "ZigZag Mix indirmesi"), ("Unity", "C# · URP")],
        "poster_tag": "Şimdi oyna", "poster_title": "Bumper Brawl",
        "poster_alt": "Bumper Brawl: şehir arenasında birbirine çarpan arabalar",
        "games_h": "Oyunlar", "games_p": "Google Play'de ücretsiz.",
        "shots_alt": "{name} ekran görüntüsü {n}",
        "play_small": "Hemen indir", "play_big": "Google Play",
        "smash_label": "Şimdi oyna · ücretsiz",
        "smash_intro": "Android'de ve tarayıcında ücretsiz araba savaşı. Quick Play'e bas, saniyeler "
                       "içinde botlara karşı maçtasın: gizemli kutulardan silah topla, rakiplerini yoldan çıkar ve süre "
                       "bitmeden herkesten çok araba parçala. Eski adıyla SmashJeeps.",
        "smash_features": [
            ("R", "Gizemli kutularda on üç silah", "Roket, güdümlü roket, TNT, mayın, diken, dönen bıçaklar, yağ, kalkan, ışın silahı, makineli tüfek, alev silahı, alev kalkanı ve onu alanın yüzünde patlayan sahte kutu. NOS'a bas, kaçanı yakala; God Mode'u doğru ana sakla: sürdüğü sürece dokunduğun her araba parçalanır."),
            ("⚑", "Dört mod", "Smash'te en çok arabayı parçala, Gold Rush'ta en çok altını topla, Last Car Standing'de ayakta kalan son araba ol ya da kendi oyununu kurduğunda Bomb Tag'de tik tak eden bombayı başkasına geçir."),
            ("◎", "Seviye atladıkça açılan sekiz harita", "Pine Forest ve Race Stadium ile başla, sonra gece Graveyard'ı, Downtown'ı, Desert Canyon'ı, City Plaza'yı, Grand Prix'i ve Moon Base'i aç. Yağmur, rüzgâr ve fırtına rastgele gelir; ıslak yol tutuşunu kaybeder."),
            ("⇄", "Quick Play ya da arkadaşlarınla", "Quick Play cihazında hemen başlar, ilk maçında kısa bir öğreticiyle. Create Game Avrupa'daki sunucularımızda bir oda açar; arkadaşların lobi listesinden katılır, boş yerleri botlar doldurur."),
            ("✓", "Seviyeler, görevler ve garaj", "Seviye atla, ödül sandıkları aç, altın ve XP için günlük görevleri bitir, maç içinde marketten skill al. Garajda yeni arabalar aç, boya, çıkartma ekle ve geliştir. Profilin seninle gelir."),
        ],
        "play_h": "Bumper Brawl'u oyna",
        "play_here": "Hemen oyna",
        "press_kit": "Basın kiti",
        "play_soon": "Android'de ve tarayıcıda ücretsiz",
        "cover_alt": "Bumper Brawl kapak görseli",
        "about_h": "Hakkımda",
        "about_p": [
            "Merhaba, ben <strong>Uğur Kayhandemir</strong>. <strong>Unity</strong> motoruyla oyun geliştiriyorum. Temiz C# kodu, optimize grafikler ve eline iyi oturan kontroller benim için öncelik.",
            "UKGames, Google Play'deki küçük mobil oyunlarla başladı. İlk online çok oyunculu oyunum Bumper Brawl, Google Play'den Android'de, burada ve itch.io'da da tarayıcıda ücretsiz.",
        ],
        "about_facts": [("Konum", "Bursa", "Yıldırım, Türkiye"), ("Motor", "Unity", "C#, URP, Netcode, Addressables"),
                        ("Yayında", "3 oyun", "Google Play"), ("Son oyun", "Bumper Brawl", "Online çok oyunculu")],
        "contact_h": "Merhaba de",
        "contact_p": "Bir oyun hakkında soru, hata bildirimi, iş birliği fikri ya da başka bir şey: e-posta gönder, sana dönerim.",
        "live": {"badge": "Canlı", "label": "Bumper Brawl şu anda",
                 "online": "Şu an {n} oyuncu çevrimiçi", "online_one": "Şu an 1 oyuncu çevrimiçi", "in_match": "{n} kişi maçta",
                 "today_matches": "Bugün {n} maç oynandı", "today_rooms": "Bugün {n} oda kuruldu",
                 "today_sessions": "Oyun bugün {n} kez açıldı", "top_map": "Bugün en çok oynanan harita: {map}",
                 "total_matches": "Toplam {n} maç", "total_hours": "Toplam {n} saat maç",
                 "peak": "Rekor: aynı anda {n} oyuncu",
                 "net_rate": "Oyun sunucuları şu an {n} Mbit/s veri taşıyor", "net_month": "Bu ay {n} GB oyun trafiği",
                 "recent_match": "{map} haritasında {n} oyunculu {mode} maçı bitti",
                 "recent_match_one": "{map} haritasında 1 oyunculu {mode} maçı bitti",
                 "recent_match_bots": "{map} haritasında bir {mode} maçı bitti", "recent_room": "Bir oyuncu yeni oda kurdu",
                 "now": "az önce", "min": "{n} dk önce", "hour": "{n} sa önce",
                 "info": ["Bumper Brawl tarayıcında ücretsiz: telefonda da bilgisayarda da",
                          "Quick Play saniyeler içinde botlara karşı maç başlatır",
                          "Dört mod: Smash, Gold Rush, Last Car Standing ve Bomb Tag",
                          "Seviye atladıkça açılan sekiz harita, artık Grand Prix ve Moon Base de var",
                          "Gizemli kutularda on üç silah: güdümlü roketten alev silahına",
                          "Güncellemede yeni: ışın silahı, makineli tüfek, alev silahı ve alev kalkanı",
                          "God Mode: sürdüğü sürece dokunduğun her araba parçalanır",
                          "Günlük görevler, ödül sandıkları, araba, boya ve çıkartmalarla dolu bir garaj",
                          "Create Game, Avrupa'daki kendi sunucularımızda oda açar", "Artık Google Play'de, Android'de"]},
        "trailer": {"label": "Fragman", "play": "{name} fragmanını oynat", "hover": "Üzerine gel, oynasın", "tap": "Dokun, oynasın"},
        "share": {"label": "Arkadaşına öner", "share": "Paylaş", "copy": "Bağlantıyı kopyala", "copied": "Bağlantı kopyalandı",
                  "email": "E-posta", "subject": "{name} oyununu dene", "text": "{name} oyununu dene, UKGames'in ücretsiz oyunu"},
        "reviews": {"h": "Oyuncu yorumları", "open": "Yorumları oku, puan ver", "none": "Henüz yorum yok. İlk yorumu sen yaz!",
                    "count": "{n} yorum", "count_one": "1 yorum", "out_of": "5 üzerinden {avg}",
                    "rating": "Puanın", "star": "{n} yıldız", "star_one": "1 yıldız",
                    "name": "Adın", "text": "Yorumun (isteğe bağlı)", "send": "Yorumu gönder",
                    "sending": "Gönderiliyor...", "new": "Teşekkürler! Yorumun yayında.", "updated": "Yorumun güncellendi.",
                    "held": "Teşekkürler! Yorumun kısa bir kontrolden sonra görünecek.",
                    "invalid": "1 ile 5 arasında yıldız seç ve adını yaz.", "links": "Lütfen yoruma bağlantı ekleme.",
                    "limited": "Buradan çok fazla yorum geldi. Lütfen bir saat sonra tekrar dene.",
                    "error": "Yorum gönderilemedi. Lütfen daha sonra tekrar dene.",
                    "note": "Adın, puanın ve yorumun burada herkese görünür. Her oyuna bir yorum; yeniden gönderirsen eskisinin yerine geçer.",
                    "privacy": "Gizlilik Politikası"},
        "copy": "Kopyala", "copied": "Kopyalandı", "theme": "Açık ve koyu tema arasında geç",
        "form": {"name": "Adın", "email": "E-posta adresin", "message": "Mesajın", "send": "Mesajı gönder",
                 "sending": "Gönderiliyor...", "sent": "Teşekkürler! Mesajın yola çıktı, sana e-postayla döneceğim.",
                 "invalid": "Lütfen adını, geçerli bir e-posta adresini ve mesajını yaz.",
                 "limited": "Buradan çok fazla mesaj gönderildi. Lütfen bir saat sonra tekrar dene.",
                 "error": "Mesaj gönderilemedi. Lütfen bana e-posta gönder.",
                 "note": "Adını ve e-postanı yalnızca sana cevap vermek için kullanırım.", "privacy": "Gizlilik Politikası",
                 "noscript": "Form için JavaScript gerekiyor. Bana e-posta da gönderebilirsin."},
        "privacy": "Gizlilik Politikası", "terms": "Kullanım Şartları",
        "rights": f"© {YEAR} UKGames",
        "consent": {"text": "Sitenin nasıl kullanıldığını görmek için Google Analytics çerezlerini kullanabilir miyiz? "
                            "Yalnızca kabul edersen yerleştirilir.",
                    "accept": "Kabul et", "reject": "Reddet", "settings": "Çerez ayarları"},
        "notfound_h": "Sayfa bulunamadı", "notfound_p": "Bu sayfa yok ya da taşındı.", "home": "Ana sayfaya dön",
        "redirect": "Bu sayfa taşındı.", "redirect_link": "Devam et",
        "legal_alt": ("English", "en"),
        "guide": {"nav": "Rehber", "name": "Bumper Brawl Rehberi", "home": "Rehber",
                  "title": "Bumper Brawl Rehberi: nasıl oynanır, silahlar, modlar ve haritalar",
                  "description": "Ücretsiz çevrimiçi araba dövüşü oyunu Bumper Brawl hakkında her şey: kontroller, "
                                 "on üç silah, dört mod, sekiz harita, ilerleme ve garaj, ipuçları ve sık sorulan sorular.",
                  "intro": "Bumper Brawl tarayıcıda ve Android'de ücretsiz bir araba dövüşü oyunu. Bu sayfalar, ilk "
                           "maçından son haritaya kadar oyunun nasıl işlediğini anlatıyor; geliştiricisi tarafından yazıldı.",
                  "read": "Oku", "prev": "Önceki", "next": "Sonraki", "all": "Tüm rehber sayfaları",
                  "cta_h": "Oynamaya hazır mısın?", "cta_p": "Tarayıcında indirmeden ya da Android'de ücretsiz.",
                  "cta_button": "Rehber", "home_link": "Bumper Brawl rehberini oku"},
    },
}

LEGAL = {
    # slug: (lang, title, content file, alternate slug)
    "privacy-policy": ("en", "Privacy Policy", "privacy-policy.html", "privacy-policy-tr"),
    "privacy-policy-tr": ("tr", "Gizlilik Politikası", "privacy-policy-tr.html", "privacy-policy"),
    "terms": ("en", "Terms of Use", "terms.html", "terms-tr"),
    "terms-tr": ("tr", "Kullanım Şartları", "terms-tr.html", "terms"),
    # Google Play "delete account / data" URLs, one per Android game.
    "zigzag-mix-data-deletion": ("en", "ZigZag Mix: Data Deletion", "zigzag-mix-data-deletion.html",
                                 "zigzag-mix-data-deletion-tr"),
    "zigzag-mix-data-deletion-tr": ("tr", "ZigZag Mix: Veri Silme", "zigzag-mix-data-deletion-tr.html",
                                    "zigzag-mix-data-deletion"),
    "color-blocks-data-deletion": ("en", "Color Blocks: Data Deletion", "color-blocks-data-deletion.html",
                                   "color-blocks-data-deletion-tr"),
    "color-blocks-data-deletion-tr": ("tr", "Color Blocks: Veri Silme", "color-blocks-data-deletion-tr.html",
                                      "color-blocks-data-deletion"),
}


# Bumper Brawl guide: /guide/<slug> (English) and /tr/guide/<slug> (Turkish). Texts in tools/content/guide/<lang>/.
GUIDE = [
    ("how-to-play", {"en": ("How to Play", "Controls, mystery boxes, the shield, NOS, God Mode, health packs and the market: everything for your first matches."),
                     "tr": ("Nasıl Oynanır", "Kontroller, ? kutuları, kalkan, NOS, God Mode, can paketleri ve market: ilk maçların için her şey.")}),
    ("weapons", {"en": ("Weapons Guide", "All thirteen weapons from the ? boxes, what each one does and when to use it."),
                 "tr": ("Silahlar Rehberi", "? kutularındaki on üç silah, her birinin ne yaptığı ve ne zaman kullanılacağı.")}),
    ("modes", {"en": ("Game Modes", "Smash, Gold Rush, Last Car Standing and Bomb Tag: the rules and how to win each one, plus league points."),
               "tr": ("Oyun Modları", "Yok Et, Altın Avı, Son Kalan Araba ve Bomba Pası: kurallar, her birini kazanma yolları ve lig puanı.")}),
    ("maps", {"en": ("Maps", "The eight arenas, the level each one opens at, how to play them and how the weather changes a match."),
              "tr": ("Haritalar", "Sekiz arena, her birinin açıldığı seviye, nasıl oynanacakları ve hava durumunun maça etkisi.")}),
    ("progress", {"en": ("Progress and the Garage", "Gold and diamonds, levels, quests and chests, the nine cars, upgrades and looks."),
                  "tr": ("İlerleme ve Garaj", "Altın ve elmas, seviyeler, görevler ve sandıklar, dokuz araba, geliştirmeler ve görünüm.")}),
    ("tips", {"en": ("Tips for New Players", "Ten habits that move you up the scoreboard, from always carrying a weapon to reading the mode."),
              "tr": ("Yeni Başlayanlara İpuçları", "Her zaman silah taşımaktan modu okumaya, seni skor tablosunda yukarı taşıyan on alışkanlık.")}),
    ("faq", {"en": ("FAQ", "Is it free, which devices it runs on, playing with friends, servers, lag and more."),
             "tr": ("Sık Sorulan Sorular", "Ücretsiz mi, hangi cihazlarda çalışır, arkadaşlarla oynamak, sunucular, takılma ve dahası.")}),
    ("devlog-building-bumper-brawl", {"en": ("Devlog: Building Bumper Brawl", "How a one-person studio built an online car brawler for phones and browsers: web limits, phone performance, lag and bots."),
                                      "tr": ("Geliştirici Günlüğü: Bumper Brawl'ı Yapmak", "Tek kişilik bir stüdyo telefonlar ve tarayıcılar için çevrimiçi bir araba dövüşü oyununu nasıl yaptı: web sınırları, telefon performansı, gecikme ve botlar.")}),
]


def guide_path(lang, slug=""):
    base = "/guide/" if lang == "en" else "/tr/guide/"
    return base + slug


def e(text):
    return html.escape(text, quote=True)


def head(s, title, description, path, alternates=None, noindex=False):
    canonical = SITE + path
    alt = ""
    if alternates:
        alt = "".join(f'\n<link rel="alternate" hreflang="{lang}" href="{SITE}{href}">' for lang, href in alternates)
    robots = '\n<meta name="robots" content="noindex">' if noindex else ""
    return f"""<!doctype html>
<html lang="{s['lang']}">
<head>
<meta charset="utf-8">
<script>if(/{OLD_HOSTS_PATTERN}/.test(location.hostname))location.replace("{SITE}"+location.pathname+location.search+location.hash);</script>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{canonical}">{alt}{robots}
<meta name="theme-color" content="#eef6fc" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0d1322" media="(prefers-color-scheme: dark)">
<script>try{{var t=localStorage.getItem("ukg-theme");if(t==="dark"||t==="light")document.documentElement.setAttribute("data-theme",t);}}catch(e){{}}</script>
<meta property="og:type" content="website">
<meta property="og:site_name" content="UKGames">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE}{asset_url('/img/og-image.jpg')}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/img/icon-512.png" type="image/png">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
<link rel="stylesheet" href="{asset_url('/assets/fonts/fonts.css')}">
<link rel="stylesheet" href="{asset_url('/assets/site.css')}">
<script>window.ukgAnalytics=function(){{if(window.gtag)return;var g=document.createElement("script");g.async=true;g.src="https://www.googletagmanager.com/gtag/js?id={GA_ID}";document.head.appendChild(g);window.dataLayer=window.dataLayer||[];window.gtag=function(){{dataLayer.push(arguments);}};gtag("js",new Date());gtag("config","{GA_ID}");}};try{{if(localStorage.getItem("ukg-consent")==="granted")ukgAnalytics();}}catch(e){{}}</script>
"""


def header(s, other_href):
    p = s["prefix"]
    home = p + "/"
    links = "".join(
        f'<a class="nav-section" href="{home}#{anchor}">{e(label)}</a>'
        for anchor, label in zip(["games", "bumperbrawl", "about", "contact"], s["nav"]))
    links += f'<a class="nav-section" href="{guide_path(s["lang"])}">{e(s["guide"]["nav"])}</a>'
    return f"""<header class="site-header">
  <div class="wrap">
    <a class="wordmark" href="{home}" aria-label="UKGames home">UK<b>GAMES</b></a>
    <nav class="nav" aria-label="Main">
      {links}
      <button class="theme-toggle" type="button" id="theme-toggle" aria-label="{e(s['theme'])}" title="{e(s['theme'])}">{THEME_ICONS}</button>
      <a class="lang" href="{other_href}" hreflang="{s['other']}" lang="{s['other']}" title="{e(s['other_name'])}">{s['other_label']}</a>
    </nav>
  </div>
</header>
"""


def footer(s):
    p = s["prefix"]
    privacy = "/page/privacy-policy" + ("-tr" if s["lang"] == "tr" else "")
    terms = "/page/terms" + ("-tr" if s["lang"] == "tr" else "")
    c = s["consent"]
    return f"""<footer class="site-footer">
  <div class="wrap">
    <a class="wordmark" href="{p}/">UK<b>GAMES</b></a>
    <nav aria-label="Footer">
      <a href="{p}/#games">{e(s['nav'][0])}</a>
      <a href="{guide_path(s['lang'])}">{e(s['guide']['nav'])}</a>
      <a href="{privacy}">{e(s['privacy'])}</a>
      <a href="{terms}">{e(s['terms'])}</a>
      <a href="{p}/#contact">{e(s['nav'][3])}</a>
      <button type="button" class="consent-open" id="consent-open">{e(c['settings'])}</button>
    </nav>
    <span>{e(s['rights'])}</span>
  </div>
</footer>
<div class="consent" id="consent" role="dialog" aria-label="{e(c['settings'])}" hidden>
  <p>{e(c['text'])} <a href="{privacy}">{e(s['privacy'])}</a></p>
  <div class="consent-buttons">
    <button type="button" class="btn consent-reject" data-choice="denied">{e(c['reject'])}</button>
    <button type="button" class="btn btn-blast" data-choice="granted">{e(c['accept'])}</button>
  </div>
</div>
<script src="{asset_url('/assets/site.js')}" defer></script>
</body>
</html>
"""


def play_button(s, url, name):
    return (f'<a class="btn btn-play" href="{url}" rel="noopener" target="_blank" '
            f'aria-label="{e(name)}: {e(s["play_small"])} {e(s["play_big"])}">{PLAY_ICON}'
            f'<span><small>{e(s["play_small"])}</small>{e(s["play_big"])}</span></a>')


def press_link(s, href):
    # Press kit pages live outside the site folder (see tools/presskit/build_press_kits.py).
    return f'<a class="press-link" href="{href}">{e(s["press_kit"])}</a>'


def trailer(s, video, name):
    # The thumbnail only; site.js swaps in the YouTube player (no-cookie domain) on hover or tap.
    t = s["trailer"]
    label = e(t['play'].format(name=name))
    return f"""<div class="trailer" data-yt="{video}" data-title="{label}">
      <button class="trailer-start" type="button" aria-label="{label}">
        <img src="https://i.ytimg.com/vi/{video}/hqdefault.jpg" alt="" width="480" height="360" loading="lazy">
        <span class="trailer-tag"><i aria-hidden="true"></i>{e(t['label'])}<small class="on-hover">{e(t['hover'])}</small><small class="on-touch">{e(t['tap'])}</small></span>
      </button>
    </div>"""


SHARE_ICONS = {
    "whatsapp": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.2.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.2-1.2-.1-.1-.3-.2-.5-.3z"/></svg>',
    "x": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17.8 3h3.1l-6.8 7.7L22 21h-6.2l-4.9-6.4L5.3 21H2.2l7.2-8.3L1.8 3h6.4l4.4 5.8zm-1.1 16.2h1.7L7.4 4.7H5.5z"/></svg>',
    "email": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
    "copy": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></svg>',
    "share": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/></svg>',
}


def share_links(s, name, path):
    # Plain links work without JavaScript; on phones site.js puts the system share sheet first.
    from urllib.parse import quote as _quote
    quote = lambda value: _quote(value, safe="")
    t = s["share"]
    url = SITE + path
    text = t["text"].format(name=name)
    wa = "https://wa.me/?text=" + quote(f"{text}: {url}")
    x = "https://twitter.com/intent/tweet?text=" + quote(text) + "&url=" + quote(url)
    mail = "mailto:?subject=" + quote(t["subject"].format(name=name)) + "&body=" + quote(f"{text}: {url}")
    return f"""<div class="share" data-url="{url}" data-title="{e(name)}" data-text="{e(text)}" data-done="{e(t['copied'])}">
      <span class="share-label">{e(t['label'])}</span>
      <button class="share-btn share-native" type="button" hidden>{SHARE_ICONS['share']}{e(t['share'])}</button>
      <a class="share-btn" href="{e(wa)}" rel="noopener" target="_blank">{SHARE_ICONS['whatsapp']}WhatsApp</a>
      <a class="share-btn" href="{e(x)}" rel="noopener" target="_blank">{SHARE_ICONS['x']}X</a>
      <a class="share-btn" href="{e(mail)}">{SHARE_ICONS['email']}{e(t['email'])}</a>
      <button class="share-btn share-copy" type="button">{SHARE_ICONS['copy']}<span>{e(t['copy'])}</span></button>
    </div>"""


def reviews(s, game_id, name):
    # Filled in by site.js from /api/reviews (tools/server/reviews_server.py); stays hidden until the server answers.
    t = s["reviews"]
    privacy = "/page/privacy-policy" + ("-tr" if s["lang"] == "tr" else "")
    texts = e(json.dumps({k: t[k] for k in ("none", "count", "count_one", "out_of", "star", "star_one", "sending", "new",
                                           "updated", "held", "invalid", "links", "limited", "error")}, ensure_ascii=False))
    stars = "".join(
        f'<input type="radio" name="rating" value="{n}" id="rate-{game_id}-{n}">'
        f'<label for="rate-{game_id}-{n}" title="{e(t["star_one"] if n == 1 else t["star"].format(n=n))}">'
        f'<span class="sr">{e(t["star_one"] if n == 1 else t["star"].format(n=n))}</span></label>'
        for n in range(5, 0, -1))
    return f"""<section class="reviews" data-game="{game_id}" data-texts="{texts}" aria-label="{e(t['h'])}: {e(name)}" hidden>
      <details>
        <summary><span class="stars" aria-hidden="true"><i></i></span><b class="rv-avg"></b><span class="rv-count"></span><span class="rv-open">{e(t['open'])}</span></summary>
        <div class="rv-body">
          <ul class="rv-list"></ul>
          <form class="review-form" action="/api/reviews" method="post" novalidate>
            <input type="hidden" name="game" value="{game_id}"><input type="hidden" name="lang" value="{s['lang']}">
            <label class="trap" aria-hidden="true">Website <input type="text" name="website" tabindex="-1" autocomplete="off"></label>
            <fieldset class="rate"><legend>{e(t['rating'])}</legend><div class="rate-stars">{stars}</div></fieldset>
            <label>{e(t['name'])}<input type="text" name="name" maxlength="40" autocomplete="nickname" required></label>
            <label>{e(t['text'])}<textarea name="text" rows="3" maxlength="600"></textarea></label>
            <button class="btn btn-blast" type="submit">{e(t['send'])}</button>
            <p class="form-status" role="status" aria-live="polite"></p>
            <p class="form-note">{e(t['note'])} <a href="{privacy}">{e(t['privacy'])}</a></p>
          </form>
        </div>
      </details>
    </section>"""


def game_card(s, g):
    t = g[s["lang"]]
    tags = "".join(f'<span class="tag">{e(x)}</span>' for x in t["tags"])
    stats = "".join(f"<li><b>{e(v)}</b><span>{e(k)}</span></li>" for v, k in t["stats"])
    shots = "".join(
        f'<img src="{src}" alt="{e(s["shots_alt"].format(name=g["name"], n=i))}" width="360" height="800" loading="lazy">'
        for i, src in enumerate(g["shots"], 1))
    return f"""<article class="game {g['css']}" id="{g['id']}">
  <div class="game-body">
    <div class="game-title">
      <img src="{g['icon']}" alt="" width="76" height="76" loading="lazy">
      <div><h3>{e(g['name'])}</h3><div class="tags">{tags}</div></div>
    </div>
    <p>{e(t['text'])}</p>
    {trailer(s, g['trailer'], g['name'])}
    <ul class="stats">{stats}</ul>
    <div class="card-links">{play_button(s, g['url'], g['name'])}{press_link(s, g['press'])}</div>
    {share_links(s, g['name'], s['prefix'] + '/#' + g['id'])}
  </div>
  <div class="shots" tabindex="0" aria-label="{e(g['name'])}">{shots}</div>
  {reviews(s, g['id'], g['name'])}
</article>"""


def structured_data(s):
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Organization", "@id": SITE + "/#org", "name": "UKGames", "url": SITE + "/",
             "logo": SITE + "/img/icon-512.png", "email": EMAIL,
             "founder": {"@type": "Person", "name": "Uğur Kayhandemir"},
             "address": {"@type": "PostalAddress", "addressLocality": "Bursa", "addressCountry": "TR"},
             "sameAs": [url for _, url, _ in SOCIALS]},
        ] + [
            {"@type": "MobileApplication", "name": g["name"], "operatingSystem": "Android",
             "applicationCategory": "GameApplication", "url": g["url"],
             "image": SITE + g["icon"], "publisher": {"@id": SITE + "/#org"},
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
            for g in GAMES
        ],
    }
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>\n'


def contact_form(s):
    f = s["form"]
    privacy = "/page/privacy-policy" + ("-tr" if s["lang"] == "tr" else "")
    messages = " ".join(f'data-{k}="{e(f[k])}"' for k in ("sending", "sent", "invalid", "limited", "error"))
    # The "website" field is a trap for bots: people never see it (contact_server.py drops anything that fills it).
    return f"""<form class="contact-form" id="contact-form" action="/api/contact" method="post" novalidate {messages}>
      <input type="hidden" name="lang" value="{s['lang']}">
      <label class="trap" aria-hidden="true">Website <input type="text" name="website" tabindex="-1" autocomplete="off"></label>
      <label>{e(f['name'])}<input type="text" name="name" maxlength="80" autocomplete="name" required></label>
      <label>{e(f['email'])}<input type="email" name="email" maxlength="120" autocomplete="email" required></label>
      <label>{e(f['message'])}<textarea name="message" rows="5" maxlength="4000" required></textarea></label>
      <button class="btn btn-blast" type="submit">{e(f['send'])}</button>
      <p class="form-status" role="status" aria-live="polite"></p>
      <p class="form-note">{e(f['note'])} <a href="{privacy}">{e(f['privacy'])}</a></p>
      <noscript><p class="form-note">{e(f['noscript'])}</p></noscript>
    </form>"""


def live_ticker(s):
    # Filled in by site.js from /api/stats (tools/server/stats_server.py); stays hidden until there is something to show.
    live = s["live"]
    texts = e(json.dumps({k: v for k, v in live.items() if k not in ("badge", "label")}, ensure_ascii=False))
    return f"""<section class="live" id="live" aria-label="{e(live['label'])}" data-texts="{texts}" hidden>
  <a class="live-badge" href="#bumperbrawl"><i aria-hidden="true"></i>{e(live['badge'])}</a>
  <div class="live-track"><div class="live-items" aria-live="off"></div></div>
</section>
"""


def home_page(s):
    p = s["prefix"]
    other = "/" if s["lang"] == "tr" else "/tr/"
    facts = "".join(f"<span><strong>{e(v)}</strong> {e(k)}</span>" for v, k in s["facts"])
    features = "".join(
        f'<li><span class="ic" aria-hidden="true">{e(ic)}</span><div><b>{e(t)}</b><span>{e(d)}</span></div></li>'
        for ic, t, d in s["smash_features"])
    about_p = "".join(f"<p>{x}</p>" for x in s["about_p"])
    about_facts = "".join(
        f'<div class="fact"><dt>{e(k)}</dt><dd>{e(v)}<small>{e(sub)}</small></dd></div>'
        for k, v, sub in s["about_facts"])
    socials = "".join(f'<a href="{url}" rel="noopener" target="_blank">{icon}{e(name)}</a>' for name, url, icon in SOCIALS)
    games = "\n".join(game_card(s, g) for g in GAMES)
    out = head(s, s["title"], s["description"], p + "/", [("en", "/"), ("tr", "/tr/"), ("x-default", "/")])
    out += structured_data(s) + "</head>\n<body>\n" + header(s, other)
    out += f"""<main>
{live_ticker(s)}<section class="hero">
  <div class="wrap">
    <div>
      <span class="eyebrow">{e(s['eyebrow'])}</span>
      <h1>{s['h1']}</h1>
      <p class="lede">{e(s['lede'])}</p>
      <div class="actions">
        <a class="btn btn-blast" href="#games">{e(s['cta_games'])}</a>
        <a class="btn" href="#play-bumperbrawl">{e(s['cta_smash'])}</a>
      </div>
      <div class="hero-facts">{facts}</div>
    </div>
    <figure class="poster">
      <img src="{asset_url('/img/bumperbrawl-cover-820.jpg')}" srcset="{asset_url('/img/bumperbrawl-cover-820.jpg')} 820w, {asset_url('/img/bumperbrawl-cover.jpg')} 1456w"
           sizes="(max-width: 860px) 92vw, 540px" width="1456" height="819" alt="{e(s['poster_alt'])}" fetchpriority="high">
      <figcaption><span>{e(s['poster_tag'])}</span>{e(s['poster_title'])}</figcaption>
    </figure>
  </div>
</section>

<section class="section games" id="games">
  <div class="wrap">
    <div class="section-head"><h2>{e(s['games_h'])}</h2><p>{e(s['games_p'])}</p></div>
    <div class="game-list">
{games}
    </div>
  </div>
</section>

<section class="section smash" id="bumperbrawl">
  <span id="smashjeeps"></span>
  <div class="wrap">
    <div>
      <span class="label">{e(s['smash_label'])}</span>
      <h2>Bumper Brawl</h2>
      <p class="intro">{e(s['smash_intro'])}</p>
      {trailer(s, BB_TRAILER, "Bumper Brawl")}
      <ul class="features">{features}</ul>
      <p class="guide-link"><a class="btn" href="{guide_path(s['lang'])}">{e(s['guide']['home_link'])}</a></p>
    </div>
    <aside class="economy play-card" id="play-bumperbrawl">
      <img class="cover" src="{asset_url('/img/bumperbrawl-square.jpg')}" alt="{e(s['cover_alt'])}" width="420" height="420" loading="lazy">
      <h3>{e(s['play_h'])}</h3>
      <div class="play-links">
        {play_button(s, BB_PLAY_URL, "Bumper Brawl")}
        <a class="btn btn-blast" href="{PLAY_URL}">{e(s['play_here'])}</a>
        <a class="btn" href="{ITCH_URL}" rel="noopener" target="_blank">itch.io</a>
      </div>
      <p class="note">{e(s['play_soon'])}</p>
      <p class="note">{press_link(s, "/bumperbrawl/press/")}</p>
      {share_links(s, "Bumper Brawl", s['prefix'] + '/#bumperbrawl')}
    </aside>
    {reviews(s, "bumperbrawl", "Bumper Brawl")}
  </div>
</section>

<section class="section about" id="about">
  <div class="wrap">
    <div>
      <h2>{e(s['about_h'])}</h2>
      <div class="prose">{about_p}</div>
    </div>
    <dl class="facts">{about_facts}</dl>
  </div>
</section>

<section class="section contact" id="contact">
  <div class="wrap">
    <div>
      <h2>{e(s['contact_h'])}</h2>
      <p>{e(s['contact_p'])}</p>
      <div class="mail">
        <a href="mailto:{EMAIL}">{EMAIL}</a>
        <button class="btn" type="button" id="copy-email" data-email="{EMAIL}" data-done="{e(s['copied'])}">{e(s['copy'])}</button>
      </div>
      <div class="socials">{socials}</div>
    </div>
    {contact_form(s)}
  </div>
</section>
</main>
"""
    return out + footer(s)


def label_cells(body):
    """Gives every <td> the text of its column's <th> as data-label, so phones can show a table as cards."""
    def one(m):
        table = m.group(0)
        heads = [re.sub(r"<[^>]+>", "", h).strip() for h in re.findall(r"<th[^>]*>(.*?)</th>", table, re.S)]
        if not heads:
            return table
        def row(r):
            i = iter(heads)
            return re.sub(r"<td>", lambda _: f'<td data-label="{e(next(i, ""))}">', r.group(0))
        return re.sub(r"<tr>(?:(?!</tr>).)*<td>.*?</tr>", row, table, flags=re.S)
    return re.sub(r"<table>.*?</table>", one, body, flags=re.S)


def legal_page(slug):
    lang, title, file, alt_slug = LEGAL[slug]
    s = STRINGS[lang]
    body = (CONTENT / file).read_text(encoding="utf-8")
    body = body.replace("<strong>Profil Bilgileri:</strong> Username", "<strong>Profile Information:</strong> Username")
    if lang == "tr":
        body = body.replace('href="/#contact"', 'href="/tr/#contact"')
    body = body.replace("<table>", '<div class="table-scroll"><table>').replace("</table>", "</table></div>")
    body = label_cells(body)
    alt_name, alt_lang = s["legal_alt"]
    path = f"/page/{slug}"
    if "data-deletion" in slug:
        game = title.split(":")[0]
        description = (f"{game} oyunundaki verilerinizi nasıl sileceğiniz (UKGames)." if lang == "tr"
                       else f"How to delete your data from {game} by UKGames.")
    else:
        description = f"{title} for games and apps published by UKGames."
    out = head(s, f"{title} | UKGames", description, path,
               [(lang, path), (alt_lang, f"/page/{alt_slug}")])
    out += "</head>\n<body>\n" + header(s, f"/page/{alt_slug}")
    out += f"""<main class="legal-page">
  <div class="wrap">
    <article class="legal">
      <h1>{e(title)}</h1>
      <p class="alt"><a href="/page/{alt_slug}" hreflang="{alt_lang}">{e(alt_name)}</a></p>
{body}
    </article>
  </div>
</main>
"""
    return out + footer(s)


def guide_cta(s):
    g = s["guide"]
    return f"""    <aside class="guide-cta">
      <h2>{e(g['cta_h'])}</h2>
      <p>{e(g['cta_p'])}</p>
      <div class="play-links">
        <a class="btn btn-blast" href="{PLAY_URL}">{e(s['play_here'])}</a>
        {play_button(s, BB_PLAY_URL, "Bumper Brawl")}
      </div>
    </aside>
"""


def guide_index(lang):
    s = STRINGS[lang]
    g = s["guide"]
    other = "tr" if lang == "en" else "en"
    path = guide_path(lang)
    items = "".join(
        f'<li><a href="{guide_path(lang, slug)}"><b>{e(t[lang][0])}</b><span>{e(t[lang][1])}</span></a></li>'
        for slug, t in GUIDE)
    out = head(s, g["title"], g["description"], path, [("en", guide_path("en")), ("tr", guide_path("tr"))])
    out += "</head>\n<body>\n" + header(s, guide_path(other))
    out += f"""<main class="legal-page">
  <div class="wrap">
    <article class="legal guide">
      <h1>{e(g['name'])}</h1>
      <p class="lede">{e(g['intro'])}</p>
      <ul class="guide-list">{items}</ul>
{guide_cta(s)}    </article>
  </div>
</main>
"""
    return out + footer(s)


def guide_page(lang, slug):
    s = STRINGS[lang]
    g = s["guide"]
    other = "tr" if lang == "en" else "en"
    slugs = [x for x, _ in GUIDE]
    i = slugs.index(slug)
    title, description = dict(GUIDE)[slug][lang]
    body = (CONTENT / "guide" / lang / f"{slug}.html").read_text(encoding="utf-8")
    body = body.replace("<table>", '<div class="table-scroll"><table>').replace("</table>", "</table></div>")
    body = label_cells(body)
    body = body.replace('<div class="table-scroll"><div class="table-scroll">', '<div class="table-scroll">').replace("</table></div></div>", "</table></div>")
    path = guide_path(lang, slug)
    nav = []
    if i > 0:
        nav.append(f'<a class="prev" href="{guide_path(lang, slugs[i - 1])}"><small>{e(g["prev"])}</small>{e(dict(GUIDE)[slugs[i - 1]][lang][0])}</a>')
    if i < len(slugs) - 1:
        nav.append(f'<a class="next" href="{guide_path(lang, slugs[i + 1])}"><small>{e(g["next"])}</small>{e(dict(GUIDE)[slugs[i + 1]][lang][0])}</a>')
    out = head(s, f"{title} | {g['name']}", description, path,
               [("en", guide_path("en", slug)), ("tr", guide_path("tr", slug))])
    out += "</head>\n<body>\n" + header(s, guide_path(other, slug))
    out += f"""<main class="legal-page">
  <div class="wrap">
    <article class="legal guide">
      <p class="crumbs"><a href="{guide_path(lang)}">{e(g['name'])}</a></p>
      <h1>{e(title)}</h1>
{body}
      <nav class="guide-nav" aria-label="{e(g['all'])}">{''.join(nav)}</nav>
{guide_cta(s)}    </article>
  </div>
</main>
"""
    return out + footer(s)


def redirect_page(target, lang="en"):
    s = STRINGS[lang]
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<script>if(/{OLD_HOSTS_PATTERN}/.test(location.hostname))location.replace("{SITE}"+location.pathname+location.search+location.hash);</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>UKGames</title>
<link rel="canonical" href="{SITE}{target}">
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url={target}">
<script>location.replace("{target}" + location.hash);</script>
</head>
<body><p>{e(s['redirect'])} <a href="{target}">{e(s['redirect_link'])}</a></p></body>
</html>
"""


def language_switch_page():
    # Old site links: /set-language?lang=tr&redirect=/
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex">
<title>UKGames</title>
<script>var l=new URLSearchParams(location.search).get("lang");location.replace(l==="tr"?"/tr/":"/");</script>
<meta http-equiv="refresh" content="1; url=/">
</head>
<body><p><a href="/">UKGames</a></p></body>
</html>
"""


def not_found_page():
    s = STRINGS["en"]
    out = head(s, "Page not found | UKGames", "This page doesn't exist.", "/404", noindex=True)
    out += "</head>\n<body>\n" + header(s, "/tr/")
    out += f"""<main class="center-page">
  <div class="wrap">
    <h1>404</h1>
    <p>{e(s['notfound_p'])}<br>{e(STRINGS['tr']['notfound_p'])}</p>
    <a class="btn btn-blast" href="/">{e(s['home'])}</a>
  </div>
</main>
"""
    return out + footer(s)


def sitemap():
    urls = ["/", "/tr/"] + [guide_path(lang, slug) for lang in ("en", "tr") for slug in [""] + [x for x, _ in GUIDE]]
    urls += [f"/page/{slug}" for slug in LEGAL]
    items = "".join(f"  <url><loc>{SITE}{u}</loc></url>\n" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{items}</urlset>\n'


def write(rel, text):
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def main():
    write("index.html", home_page(STRINGS["en"]))
    write("tr/index.html", home_page(STRINGS["tr"]))
    for slug in LEGAL:
        write(f"page/{slug}.html", legal_page(slug))
    for lang in ("en", "tr"):
        folder = "guide" if lang == "en" else "tr/guide"
        write(f"{folder}/index.html", guide_index(lang))
        for slug, _ in GUIDE:
            write(f"{folder}/{slug}.html", guide_page(lang, slug))
    # Old URLs keep working: earlier page routes and the first GitHub Pages site.
    write("page/terms-of-service.html", redirect_page("/page/terms"))
    for slug in LEGAL:
        write(f"tr/page/{slug}.html", redirect_page(f"/page/{slug}", LEGAL[slug][0]))
    # The first site's policy URLs may still be registered in Google Play / AdMob, so they serve the full text.
    write("privacy-policy.html", legal_page("privacy-policy-tr"))
    write("terms.html", legal_page("terms-tr"))
    write("contact.html", redirect_page("/tr/#contact", "tr"))
    write("en/index.html", redirect_page("/"))
    write("set-language.html", language_switch_page())
    write("404.html", not_found_page())
    write("sitemap.xml", sitemap())
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    print("Built", ROOT)


if __name__ == "__main__":
    main()
