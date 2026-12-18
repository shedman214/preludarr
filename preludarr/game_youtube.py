# SPDX-License-Identifier: GPL-3.0-or-later
"""YouTube title-theme search for Games root folders (Preludarr 1.21).

Used only when Zophar's Domain has nothing for a game. One yt-dlp search per game through Preludarr's existing YouTube
download client (its cookies.txt and its request spacing), NOT the YouTube Data API, so the daily API budget used by Shows
and Movies is untouched. A result must:
  * name the game (at least 80% of the title's significant words),
  * last 40 seconds to 7 minutes,
  * look like a title / main / opening theme (scored), and
  * not be a trailer, cutscene, gameplay video, review, cover, remix, hack, remake or chiptune re-creation.
Results are proposals only (Theme Queue / title page): Preludarr never installs a YouTube pick without the user's approval.
"""
import re

SEARCH_RESULTS = 8
MIN_SECONDS, MAX_SECONDS = 40, 420
_GOOD = (
    (re.compile(r'\btitle (screen|theme|music)\b', re.I), 6),
    (re.compile(r'\bmain (theme|title|menu)\b', re.I), 5),
    (re.compile(r'\bopening (theme|music|song)\b', re.I), 5),
    (re.compile(r'\btheme\b', re.I), 3),
    (re.compile(r'\b(ost|soundtrack|music|bgm)\b', re.I), 2),
    (re.compile(r'\bopening\b|\bintro\b', re.I), 1),
)
_BAD = re.compile(
    r"\b(trailer|cinematic|cutscene|gameplay|walkthrough|playthrough|let'?s play|longplay|review|speedrun|full game|"
    r"reaction|unboxing|commercial|tutorial|guide|remix|cover|piano|orchestra|metal|10 hours?|1 hour|extended|lofi|lo-fi|"
    r"reupload|all bosses|ending|credits|tas|glitch|mod|rom ?hack|hack|remake|arranged?|8[- ]?bit|16[- ]?bit|chiptune|"
    r"soundfont|fan ?made|beta|prototype)\b|\[(gbc|gb|nes|snes)\]", re.I)
_STOP = {'the', 'a', 'an', 'of', 'and', 'in', 'to', 'vol', 'version', 'edition'}


def _words(text):
    t = str(text or '').lower().replace('&', 'and')
    t = re.sub(r'\(.*?\)|\[.*?\]', ' ', t)
    return re.sub(r'[^a-z0-9]+', ' ', t).split()


def names_game(game, video_title):
    want = [w for w in _words(game) if w not in _STOP]
    have = set(_words(video_title))
    return bool(want) and sum(w in have for w in want) / len(want) >= 0.8


def _bad(game, video_title):
    """A reject word counts only when it is not part of the game's own name (Metal Gear Solid, Remix Heroes…)."""
    own = ' ' + ' '.join(_words(game)) + ' '
    for m in _BAD.finditer(video_title):
        if ' ' + ' '.join(_words(m.group(0))) + ' ' not in own:
            return True
    return False


def score(game, video_title, seconds):
    """Score for one search result; 0 or less means rejected."""
    if not (MIN_SECONDS <= seconds <= MAX_SECONDS) or _bad(game, video_title) or not names_game(game, video_title):
        return 0
    return sum(weight for pattern, weight in _GOOD if pattern.search(video_title))


def parse_results(output):
    """yt-dlp --print 'duration|id|title' lines -> [(seconds, video_id, title)]."""
    out = []
    for line in str(output or '').splitlines():
        parts = line.split('|', 2)
        if len(parts) != 3 or not re.fullmatch(r'[A-Za-z0-9_-]{11}', parts[1]):
            continue
        try:
            seconds = float(parts[0])
        except ValueError:
            continue
        out.append((seconds, parts[1], parts[2].strip()))
    return out


def rank(game, results, limit=3):
    scored = sorted(((score(game, title, secs), vid, title, secs) for secs, vid, title in results), key=lambda r: -r[0])
    return [r for r in scored if r[0] > 0][:limit]


def find(config, game, platform_name, limit=3):
    """Proposals (possibly empty) and notes. Never downloads."""
    yt = __import__('youtube_download')
    query = f'ytsearch{SEARCH_RESULTS}:{game} {platform_name} title theme'.strip()
    try:
        output = yt.run_ytdlp(yt.cookie_arguments(config) + ['--flat-playlist', '--print', '%(duration)s|%(id)s|%(title)s', query], 90)
    except Exception as error:
        return [], ['YouTube search is unavailable right now (' + str(error)[:120] + ').']
    best = rank(game, parse_results(output.decode('utf-8', 'replace') if isinstance(output, bytes) else output), limit)
    if not best:
        return [], ['YouTube has no title theme that clearly names this game.']
    return [{'source': 'youtube_game', 'label': 'YouTube', 'url': f'https://www.youtube.com/watch?v={vid}',
             'track': title[:200], 'note': f'{int(secs // 60)}:{int(secs % 60):02d} · YouTube search'} for _, vid, title, secs in best], []
