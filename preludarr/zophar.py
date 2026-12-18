# SPDX-License-Identifier: GPL-3.0-or-later
"""Zophar's Domain — game theme music for Games root folders (Preludarr 1.21).

Zophar's Domain (https://www.zophar.net/music) hosts video-game soundtracks with one MP3 per track. For a game Preludarr:
  * searches Zophar for the game's title and keeps only an album on the SAME platform whose title matches exactly
    (after normalising case, punctuation, "&"/"and", leading articles and bracketed tags) — never a near miss;
  * picks ONE track: the title screen, else an opening/overture, else a main theme, else the first track that is not a
    logo jingle, sound effect, game-over or ending cue;
  * returns proposals {source, label, url, track, note}; install() downloads only from fi.zophar.net and only audio.
One request per second at most (Zophar is a small community site). Nothing is cached here; sources.cached_find caches.
"""
import html
import re
import threading
import time
import urllib.parse
import urllib.request

SITE = 'https://www.zophar.net'
FILES_HOST = 'fi.zophar.net'
UA = {'User-Agent': 'Preludarr/1.21 (self-hosted theme manager; game themes)'}
MIN_GAP = 1.0
MAX_PAGE = 2 * 1024 * 1024
MIN_THEME_BYTES = 400_000  # ~25 s of MP3: anything shorter is a jingle or menu blip, not a theme

# RomM platform slug -> Zophar music section slugs (a game must be on one of these to match).
PLATFORMS = {
    'nes': ('nintendo-nes-nsf',), 'famicom': ('nintendo-nes-nsf',), 'fds': ('nintendo-nes-nsf',),
    'snes': ('nintendo-snes-spc',), 'sfam': ('nintendo-snes-spc',),
    'gb': ('gameboy-gbs',), 'gbc': ('gameboy-gbs',), 'gba': ('gameboy-advance-gsf',),
    'n64': ('nintendo-64-usf', 'usf'), 'nds': ('nintendo-ds-2sf', 'nds', '2sf'),
    '3ds': ('nintendo-3ds-3sf',), 'n3ds': ('nintendo-3ds-3sf',),
    'ngc': ('nintendo-gamecube-gcn',), 'wii': ('nintendo-wii',),
    'psx': ('playstation-psf', 'psf'), 'ps2': ('playstation2-psf2', 'psf2'), 'ps3': ('playstation3-psf3',),
    'psp': ('playstation-portable-psp',),
    'genesis': ('sega-mega-drive-genesis',), 'sega32': ('sega-mega-drive-genesis',), 'segacd': ('sega-mega-drive-genesis',),
    'sms': ('sega-master-system-vgm',), 'gamegear': ('sega-game-gear-sgc',), 'saturn': ('sega-saturn-ssf',),
    'dc': ('sega-dreamcast-dsf',), 'tg16': ('turbografx-16-hes', 'hes'), 'pc-engine': ('turbografx-16-hes', 'hes'),
    'xbox': ('xbox',), 'xbox360': ('xbox-360',), 'arcade': ('arcade',), 'dos': ('ms-dos',), 'c64': ('commodore-64',),
    'amiga': ('amiga',), 'msx': ('kss',), 'wonderswan': ('wsr',), 'wonderswan-color': ('wsr',),
}
_PREFER = (
    re.compile(r'\btitle\b', re.I),
    re.compile(r'^(opening|overture|prologue|intro(duction)?)\b|\bopening\b|\boverture\b', re.I),
    re.compile(r'\bmain (theme|title|menu)\b|^theme\b', re.I),
)
_SKIP = re.compile(
    r'\b(nintendo mark|logo|banner|konami music|sega|capcom|jingle|sfx|sound ?effects?|voice|game ?over|continue|ending|'
    r'credits|staff roll|victory|fanfare|death|miss|clear|pause|select|unused|bonus)\b', re.I)
_ARTICLES = {'the', 'a', 'an'}
_LOCK = threading.Lock()
_LAST = [0.0]


def norm(text):
    t = html.unescape(str(text or '')).lower().replace('&', 'and')
    t = re.sub(r'\(.*?\)|\[.*?\]', ' ', t)
    t = re.sub(r'[^a-z0-9]+', ' ', t)
    return ' '.join(w for w in t.split() if w not in _ARTICLES)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # never follow a redirect off Zophar's own hosts


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)


def _pace():
    """One request per second to Zophar, shared by pages, size checks and downloads."""
    with _LOCK:
        wait = MIN_GAP - (time.time() - _LAST[0])
        if wait > 0:
            time.sleep(wait)
        _LAST[0] = time.time()


def _open(url, method='GET', timeout=25):
    host = urllib.parse.urlsplit(url).hostname
    if not url.startswith('https://') or host not in ('www.zophar.net', FILES_HOST):
        raise ValueError("Not a Zophar's Domain address")
    _pace()
    return _OPENER.open(urllib.request.Request(url, headers=UA, method=method), timeout=timeout)  # nosec B310 - checked above


def _get(url, limit=MAX_PAGE, timeout=25):
    with _open(url, timeout=timeout) as r:
        return r.read(limit + 1)[:limit].decode('utf-8', 'replace')


def download(url, limit):
    """(content_type, bytes) of one track from fi.zophar.net — paced, no redirects, size-capped."""
    if not valid_track_url(url):
        raise ValueError("Unexpected Zophar's Domain address")
    with _open(url, timeout=90) as r:
        if r.status != 200:
            raise ValueError(f'HTTP {r.status}')
        body = r.read(limit + 1)
        if len(body) > limit:
            raise ValueError('Track is too large')
        return r.headers.get('Content-Type', ''), body


def _size(url):
    """Content-Length of a track (HEAD request, same pacing); None when the server doesn't say."""
    with _open(url, method='HEAD', timeout=20) as r:
        try:
            return int(r.headers.get('Content-Length') or 0) or None
        except ValueError:
            return None


def album_matches(page, title, sections):
    """Album page links on the search page whose platform is allowed and whose title matches exactly."""
    want = norm(title)
    out = []
    for section, slug, name in re.findall(r'<a href="/music/([a-z0-9-]+)/([^"/]+)">([^<]+)</a>', page):
        if section in sections and norm(name) == want:
            out.append(f'{SITE}/music/{section}/{slug}')
    return out


def track_names(page):
    """(url, clean track name) for each MP3 on an album page, in page order."""
    urls = []
    for u in re.findall(r'href="(https://fi\.zophar\.net/soundfiles/[^"]+\.mp3)"', page):
        if u not in urls:
            urls.append(u)
    out = []
    for u in urls:
        name = urllib.parse.unquote(u.rsplit('/', 1)[1])[:-4]
        name = re.sub(r'^[\d\s.\-_a-z]{0,4}\s', '', name)  # "01 ", "101 ", "1-02 "
        name = re.sub(r'\((no )?intro\)|\bno intro\b', '', name, flags=re.I).strip()  # loop variants, not openings
        out.append((u, name))
    return out


def rank_tracks(tracks):
    """Best theme candidates first: title > opening > main theme > other non-jingle tracks."""
    ordered = []
    for pattern in _PREFER:
        ordered += [t for t in tracks if pattern.search(t[1]) and not _SKIP.search(t[1]) and t not in ordered]
    ordered += [t for t in tracks if t not in ordered and not _SKIP.search(t[1])]
    return ordered


def find(title, platform_slug, limit=3, rejected=()):
    """Proposals for a game (possibly empty) and notes explaining a miss. `rejected`: track URLs that failed to install before."""
    sections = PLATFORMS.get(str(platform_slug or '').lower())
    if not sections:
        return [], [f"Zophar's Domain has no music section for this platform ({platform_slug or 'unknown'})."]
    try:
        page = _get(f'{SITE}/music/search?' + urllib.parse.urlencode({'search': title}))
        albums = album_matches(page, title, sections)
        if not albums:
            return [], ["Zophar's Domain has no album with exactly this title on this platform."]
        tracks = rank_tracks(track_names(_get(albums[0])))
    except Exception as error:
        return [], ["Zophar's Domain is unavailable right now (" + type(error).__name__ + ')']
    if not tracks:
        return [], ["Zophar's Domain has this album, but no MP3 tracks for it."]
    picked = []
    for u, name in tracks[:6]:  # drop jingle-length tracks before proposing anything
        if not valid_track_url(u) or u in rejected:
            continue
        try:
            size = _size(u)
        except Exception:
            size = None
        if size is not None and size < MIN_THEME_BYTES:
            continue
        picked.append((u, name))
        if len(picked) >= limit:
            break
    if not picked:
        return [], ["Zophar's Domain has this album, but only short jingles — no full theme track."]
    return [{'source': 'zophar', 'label': "Zophar's Domain", 'url': u, 'track': name,
             'note': 'Album: ' + albums[0].rsplit('/', 1)[1]} for u, name in picked], []


def valid_track_url(url):
    parts = urllib.parse.urlsplit(str(url or ''))
    return (parts.scheme == 'https' and parts.hostname == FILES_HOST and parts.path.startswith('/soundfiles/')
            and parts.path.lower().endswith('.mp3') and not parts.query)
