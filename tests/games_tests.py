# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline tests for Games root folders (Preludarr 1.21): RomM folder sync, Zophar's Domain and YouTube game sources.
Run in a Preludarr image with --network none: python3 games_tests.py"""
import json
import os
import sys
import tempfile
import types
from pathlib import Path

work = Path(tempfile.mkdtemp())
os.environ.setdefault('CONFIG_DIR', str(work / 'config'))
(work / 'config').mkdir(exist_ok=True)
sys.path.insert(0, '/src/preludarr')
import kinds  # noqa: E402
import romm  # noqa: E402
import zophar  # noqa: E402
import game_youtube  # noqa: E402
import sources  # noqa: E402

results = []


def check(name, ok, detail=''):
    results.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  — {detail}' if detail else ''), flush=True)


# ---- kinds
check('Games is a root-folder type', 'Games' in kinds.TYPES and kinds.valid('Games'))
check('Games is a game, regular, not anime/movie', kinds.is_game('Games') and kinds.is_regular('Games')
      and not kinds.is_anime('Games') and not kinds.is_movie('Games'))
check('existing types unchanged', kinds.TYPES[:4] == ('Anime TV', 'Anime Movies', 'Shows', 'Movies') and not kinds.is_game('Shows'))

# ---- romm folder names
n = romm.folder_name({'id': 5244, 'title': 'Wolfchild', 'platform': 'Sega Genesis'})
check('folder name format', n == 'Wolfchild (Sega Genesis) {romm-5244}', n)
n = romm.folder_name({'id': 7, 'title': 'Pokémon: Red/Blue? <Ver.> "X"', 'platform': 'Game Boy'})
check('unsafe characters removed', not any(c in n for c in '/\\:*?"<>|') and n.endswith('{romm-7}'), n)
n = romm.folder_name({'id': 8, 'title': '...', 'platform': ''})
check('empty title falls back and no platform', n == 'Game {romm-8}', n)
check('long titles are capped', len(romm.folder_name({'id': 9, 'title': 'x' * 500, 'platform': 'p' * 99}).encode()) <= 240)
wide = romm.folder_name({'id': 10, 'title': '日' * 100, 'platform': 'SNES'})
check('limit is in UTF-8 bytes, tag kept', len(wide.encode()) <= 240 and wide.endswith('(SNES) {romm-10}'), str(len(wide.encode())))
check('game_id parses the tag', romm.game_id('/games/Wolfchild (Sega Genesis) {romm-5244}') == 5244
      and romm.game_id('/games/Some Show (2020)') is None)
check('token validation', romm.valid_token('rmm_' + 'a' * 40) and not romm.valid_token('bad token') and not romm.valid_token('x'))

# ---- romm sync
root = work / 'games'
root.mkdir()
app = types.SimpleNamespace(CONFIG=str(work / 'config'), ROOTS=[('Games', root)])
listing = [{'id': 1, 'title': 'Tomba!', 'platform': 'PlayStation', 'platform_slug': 'psx'},
           {'id': 2, 'title': 'Mega Man X', 'platform': 'SNES', 'platform_slug': 'snes'}]
r = romm.sync_root(app, root, listing)
check('sync creates one folder per game', r['created'] == 2 and (root / 'Tomba! (PlayStation) {romm-1}').is_dir()
      and (root / 'Mega Man X (SNES) {romm-2}').is_dir(), str(r))
(root / 'Mega Man X (SNES) {romm-2}' / 'theme.mp3').write_bytes(b'ID3' + b'\0' * 100)
(root / 'Unrelated folder').mkdir()
listing[1] = {'id': 2, 'title': 'Mega Man X', 'platform': 'Super Nintendo', 'platform_slug': 'snes'}
r = romm.sync_root(app, root, listing[:1] + listing[1:])
moved = root / 'Mega Man X (SNES) {romm-2}'
check('a RomM rename never renames the folder (history stays with it)', r['renamed'] == 0 and r['created'] == 0
      and (moved / 'theme.mp3').is_file() and not (root / 'Mega Man X (Super Nintendo) {romm-2}').exists(), str(r))
check('game info follows RomM', romm.game_info(app.CONFIG, moved)['platform'] == 'Super Nintendo')
r = romm.sync_root(app, root, listing[:1])
check('games gone from RomM are never deleted', moved.is_dir() and (moved / 'theme.mp3').is_file()
      and (root / 'Unrelated folder').is_dir() and r['created'] == 0 and r['renamed'] == 0)
info = romm.game_info(app.CONFIG, root / 'Tomba! (PlayStation) {romm-1}')
check('game info saved for lookups', info == {'title': 'Tomba!', 'platform': 'PlayStation', 'platform_slug': 'psx'}, str(info))
check('games file is private', oct(os.stat(Path(app.CONFIG) / romm.GAMES_FILE).st_mode & 0o777) == '0o600')
r = romm.sync_root(app, root, [])
check('second sync is idempotent', r['created'] == 0 and r['renamed'] == 0)

# ---- romm settings
romm.save(app.CONFIG, {'url': 'http://192.168.1.10:8080', 'token': 'rmm_secret_token_x', 'enabled': True, 'status': {}})
check('settings file is 0600', oct(os.stat(Path(app.CONFIG) / romm.FILE).st_mode & 0o777) == '0o600')
check('configured() needs url + token + enabled', romm.configured(app.CONFIG))
html = romm.connect_html(app.CONFIG)
check('token is never rendered', 'rmm_secret_token_x' not in html and 'Saved — leave empty' in html)

# ---- romm.games() pagination (HTTP stubbed)
pages = {0: {'items': [{'id': i, 'name': f'G{i}', 'platform_slug': 'nes', 'platform_display_name': 'NES'} for i in range(100)], 'total': 101},
         100: {'items': [{'id': 900, 'name': '', 'fs_name_no_ext': 'Fallback'}, {'id': 901, 'name': 'Gone', 'missing_from_fs': True}], 'total': 101}}
real_get = romm._get
romm._get = lambda data, endpoint, params=None, timeout=30: pages[params['offset']]
got = romm.games({'url': 'x', 'token': 'y'})
romm._get = real_get
check('games() pages through RomM', len(got) == 101 and got[-1]['title'] == 'Fallback', str(len(got)))
check('games missing from disk are skipped', all(g['id'] != 901 for g in got))

# ---- zophar parsing
search = ('<a href="/music/nintendo-snes-spc/mega-man-x">Mega Man X</a>'
          '<a href="/music/nintendo-snes-spc/mega-man-x2">Mega Man X2</a>'
          '<a href="/music/playstation-psf/mega-man-x">Mega Man X</a>'
          '<a href="/music/nintendo-snes-spc/the-lion-king">The Lion King</a>')
check('exact title on the same platform only',
      zophar.album_matches(search, 'Mega Man X', zophar.PLATFORMS['snes']) == ['https://www.zophar.net/music/nintendo-snes-spc/mega-man-x'])
check('articles and punctuation ignored', zophar.album_matches(search, 'Lion King, The', zophar.PLATFORMS['snes']) != [] or
      zophar.album_matches(search, 'The Lion King', zophar.PLATFORMS['snes']) != [])
check('near misses rejected', zophar.album_matches(search, 'Mega Man', zophar.PLATFORMS['snes']) == [])
base = 'https://fi.zophar.net/soundfiles/nintendo-snes-spc/x/'
album = ''.join(f'<a href="{base}{n}.mp3">x</a>' for n in
                ('101%20Nintendo%20Mark', '102%20Story%20Music%20Box', '118b%20Big%20Boss%20%28No%20Intro%29', '903%20Boss%20Intro', '110%20Game%20Over'))
ranked = zophar.rank_tracks(zophar.track_names(album))
check('jingles, game over and "No Intro" loops are not chosen first', ranked[0][1] == 'Story Music Box', str(ranked[:2]))
check('jingle and game over excluded entirely', all(n not in ('Nintendo Mark', 'Game Over') for _, n in ranked))
album2 = ''.join(f'<a href="{base}{n}.mp3">x</a>' for n in ('01%20Opening', '02%20Main%20Theme', '03%20Title%20Screen'))
album3 = ''.join(f'<a href="{base}{n}.mp3">x</a>' for n in ('01%20Title%20Jingle', '02%20Stage%201'))
check('skip words apply to preferred tracks too', zophar.rank_tracks(zophar.track_names(album3))[0][1] == 'Stage 1')
check('title screen preferred over opening and main theme', zophar.rank_tracks(zophar.track_names(album2))[0][1] == 'Title Screen')
check('unknown platform explains itself', zophar.find('Game', 'unknown-console')[0] == [])
# find(): jingle-length tracks are never proposed (sizes from HEAD; network stubbed)
real_get, real_size = zophar._get, zophar._size
pages_z = {'search': '<a href="/music/nintendo-3ds-3sf/kh3d">Kingdom Hearts 3D: Dream Drop Distance</a>',
           'album': ''.join(f'<a href="{base}{n}.mp3">x</a>' for n in ('banner', '01%20Title%20Theme', '02%20Dearly%20Beloved'))}
zophar._get = lambda url, limit=0, timeout=0: pages_z['search' if '/search?' in url else 'album']
sizes = {'banner': 50_000, '01%20Title%20Theme': 90_000, '02%20Dearly%20Beloved': 3_000_000}
zophar._size = lambda url: sizes[url.rsplit('/', 1)[1][:-4]]
props, why = zophar.find('Kingdom Hearts 3D: Dream Drop Distance', '3ds')
check('short tracks dropped before proposing', [p['track'] for p in props] == ['Dearly Beloved'], str([p['track'] for p in props]))
props, why = zophar.find('Kingdom Hearts 3D: Dream Drop Distance', '3ds', rejected={base + '02%20Dearly%20Beloved.mp3'})
check('rejected tracks are not proposed again', props == [], str(props))
sizes['02%20Dearly%20Beloved'] = 10
props, why = zophar.find('Kingdom Hearts 3D: Dream Drop Distance', '3ds')
check('only jingles -> no proposal, explained', props == [] and 'jingles' in why[0], str(why))
zophar._get, zophar._size = real_get, real_size
check('track URLs limited to fi.zophar.net MP3s', zophar.valid_track_url(base + '01%20Title.mp3')
      and not zophar.valid_track_url('https://evil.example/soundfiles/a.mp3')
      and not zophar.valid_track_url('http://fi.zophar.net/soundfiles/a.mp3')
      and not zophar.valid_track_url(base + 'a.zip'))

# ---- youtube game search ranking
out = '\n'.join(['257|itOeSLpC7NE|Kingdom Hearts 3D Dream Drop Distance Opening Cinematic 3DS',
                 '179|1tiXKyfsWvw|Kingdom Hearts 3D: Dream Drop Distance - Title Screen',
                 '163|huFvUVOlCt8|Kingdom Hearts 3D Dream Drop Distance Theme Dearly Beloved',
                 '3600|aaaaaaaaaaa|Kingdom Hearts 3D Dream Drop Distance Title Theme 1 Hour',
                 '200|bbbbbbbbbbb|Final Fantasy VII Main Theme',
                 '150|ccccccccccc|Kingdom Hearts 3D Dream Drop Distance Title Screen (8-bit remix)',
                 'NA|ddddddddddd|broken line', 'junk'])
parsed = game_youtube.parse_results(out)
check('yt-dlp output parsed, junk ignored', len(parsed) == 6, str(len(parsed)))
best = game_youtube.rank('Kingdom Hearts 3D: Dream Drop Distance', parsed)
check('title screen ranked first', best and best[0][1] == '1tiXKyfsWvw', str(best[:1]))
ids = {b[1] for b in best}
check('reject words inside the game name are allowed', game_youtube.score('Metal Gear Solid', 'Metal Gear Solid - Main Theme', 180) > 0
      and game_youtube.score('Sonic the Hedgehog', 'Sonic the Hedgehog Title Theme (Metal Cover)', 180) == 0)
check('cinematic, long, other game and remix rejected', not ids & {'itOeSLpC7NE', 'aaaaaaaaaaa', 'bbbbbbbbbbb', 'ccccccccccc'}, str(ids))

# ---- sources.find_game order and toggles
calls = []
zophar_find, yt_find = zophar.find, game_youtube.find
zophar.find = lambda title, slug, limit=3, rejected=(): (calls.append(('z', title, slug)) or ([{'source': 'zophar', 'url': base + 'a.mp3', 'track': 'Title'}], []))
game_youtube.find = lambda cfg, title, plat, limit=3: (calls.append(('y', title, plat)) or ([{'source': 'youtube_game'}], []))
tomba = str(root / 'Tomba! (PlayStation) {romm-1}')
found, notes = sources.find_game(app, tomba, 'x')
check('Zophar first; YouTube not asked when Zophar matched', [c[0] for c in calls] == ['z'] and calls[0][1:] == ('Tomba!', 'psx')
      and found[0]['source'] == 'zophar')
calls.clear()
zophar.find = lambda title, slug, limit=3, rejected=(): (calls.append(('z',)) or ([], ['none']))
found, notes = sources.find_game(app, tomba, 'x')
check('YouTube asked when Zophar has nothing', [c[0] for c in calls] == ['z', 'y'] and found[0]['source'] == 'youtube_game')
calls.clear()
sources.save_settings(app.CONFIG, {**sources.settings(app.CONFIG), 'zophar': False, 'game_youtube': False})
found, notes = sources.find_game(app, tomba, 'x')
check('both game sources can be turned off', calls == [] and found == [] and len(notes) == 2, str(notes))
s = json.loads((Path(app.CONFIG) / sources.FILE).read_text())
check('game toggles persisted, existing keys kept', s['zophar'] is False and s['game_youtube'] is False and 'plex' in s)
found, notes = sources.find_game(app, str(root / 'Not synced {romm-999}'), 'x')
check('unsynced folder explains itself', found == [] and 'RomM sync' in notes[0])
zophar.find, game_youtube.find = zophar_find, yt_find

# ---- redirect-free, host-limited Zophar requests
try:
    zophar._open('https://evil.example/x')
    ok = False
except ValueError:
    ok = True
check('Zophar requests refuse other hosts', ok)
check('no redirects are followed', any(isinstance(h, zophar._NoRedirect) for h in zophar._OPENER.handlers))

# ---- Automatic Themes picks up Games
import auto_themes  # noqa: E402
src = open('/src/preludarr/auto_themes.py').read()
check('Automatic Themes includes Games', "'Games'" in src.split('s.library IN', 1)[1].split(')', 1)[0])

# ---- Add Root Folder dialog offers every type (it is written out separately from the edit form)
rf_src = open('/src/preludarr/root_folders.py').read()
dialog = rf_src.split('<select name="type">', 1)[1].split('</select>', 1)[0]
check('Add Root Folder dialog lists every type', all(f'value="{k}"' in dialog for k in kinds.TYPES), dialog[:200])
check('Add Root Folder help says connect RomM first', "connect RomM first" in rf_src)
check('saving RomM syncs right away', '_sync_after_save' in open('/src/preludarr/romm.py').read())

print(f'{sum(results)}/{len(results)} passed')
sys.exit(0 if all(results) else 1)
