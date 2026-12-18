# SPDX-License-Identifier: GPL-3.0-or-later
"""RomM connection and Games root folders (Preludarr 1.21).

Settings → Connect → RomM: the RomM address and an API token (RomM → Settings → Client API Tokens, read access is enough).
The token is stored 0600 in /config and is never shown, logged or sent anywhere but that RomM.

A Games root folder holds one folder per RomM game, named "<Game> (<Platform>) {romm-<id>}" — the same id-tag idea Preludarr
uses for TVDB/TMDB folders. Each sync (on every scan of a Games root, and from the Connect card):
  * creates a folder for every game RomM lists that has none yet;
  * never renames or deletes: a folder is found by its {romm-<id>} tag, so a later title change in RomM doesn't matter
    (renaming would orphan the title's Preludarr history, posters and queue entries), and a game removed from RomM keeps
    its folder and theme until the user removes them.
Everything else (Missing Themes, Theme Browser, Theme Queue, installs, history, undo) works on these folders unchanged.
RomM itself plays the theme: the rommking build reads <Games root>/<…{romm-<id>}>/theme.mp3; for other RomM builds the
folders are still a complete per-game theme library.
"""
import html
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

FILE = 'preludarr_romm.json'
GAMES_FILE = 'preludarr_romm_games.json'
PAGE = 100  # RomM sends ~25 KB per game; 100 keeps each page near 2.5 MB
MAX_BYTES = 16 * 1024 * 1024
MAX_GAMES = 100_000
TAG = re.compile(r'\{romm-(\d{1,9})\}\s*$')
UA = 'Preludarr/1.21 (self-hosted theme manager)'
_LOCK = threading.RLock()  # sync_all and scans both call sync_root
MAX_NAME_BYTES = 240  # most filesystems allow 255 bytes per name
_STATE = {}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)


def _e(value):
    return html.escape(str(value), quote=True)


# ------------------------------------------------------------------------------- settings ----
def _path(config):
    return Path(config) / FILE


def load(config):
    data = {'url': '', 'token': '', 'enabled': False, 'status': {}}
    try:
        saved = json.loads(_path(config).read_text())
        if isinstance(saved, dict):
            for k in data:
                if k in saved and isinstance(saved[k], type(data[k])):
                    data[k] = saved[k]
    except (OSError, ValueError):
        return data  # not configured yet (or unreadable): defaults
    return data


def _write_json(path, data, mode=0o600):
    tmp = path.with_name('.' + path.name + '.part')
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, 'O_NOFOLLOW', 0), mode)
    with os.fdopen(fd, 'w') as f:
        json.dump(data, f)
    os.replace(tmp, path)


def save(config, data):
    _write_json(_path(config), {k: data.get(k) for k in ('url', 'token', 'enabled', 'status')})


def configured(config):
    d = load(config)
    return bool(d['enabled'] and d['url'] and d['token'])


def valid_token(token):
    return bool(re.fullmatch(r'[A-Za-z0-9._~+/=-]{8,512}', token or ''))


# ----------------------------------------------------------------------------------- HTTP ----
def _get(data, endpoint, params=None, timeout=30):
    import media_servers
    base = media_servers._base_url(data['url'])
    url = base.rstrip('/') + '/api/' + endpoint + ('?' + urllib.parse.urlencode(params) if params else '')
    req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + data['token'], 'Accept': 'application/json', 'User-Agent': UA})
    with _OPENER.open(req, timeout=timeout) as response:  # nosec B310 - user-configured RomM, validated by _base_url
        if response.status != 200:
            raise ValueError('HTTP %s' % response.status)
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('response too large')
    return json.loads(raw)


def _error_text(error):
    code = getattr(error, 'code', None)
    if code in (401, 403):
        return 'RomM refused the token (HTTP %s). Create a Client API Token in RomM with read access.' % code
    if code:
        return 'RomM answered HTTP %s.' % code
    return 'Could not reach RomM (' + type(error).__name__ + ').'


def test(data):
    """(ok, message) — one small request."""
    try:
        page = _get(data, 'roms', {'limit': 1, 'offset': 0}, timeout=15)
        total = int(page.get('total') or 0)
        return True, f'Connected to RomM: {total} games listed (games whose files are missing from disk get no folder).'
    except Exception as error:
        return False, _error_text(error)


def games(data):
    """Every game RomM lists: [{id, title, platform, platform_slug}] (missing-from-disk games left out)."""
    out, offset = [], 0
    while True:
        page = _get(data, 'roms', {'limit': PAGE, 'offset': offset, 'order_by': 'id', 'order_dir': 'asc'})
        items = page.get('items') or []
        for it in items:
            try:
                rid = int(it['id'])
            except (KeyError, TypeError, ValueError):
                continue
            if it.get('missing_from_fs'):
                continue
            title = str(it.get('name') or it.get('fs_name_no_ext') or '').strip()
            if not title:
                continue
            out.append({'id': rid, 'title': title, 'platform': str(it.get('platform_display_name') or it.get('platform_slug') or '').strip(),
                        'platform_slug': str(it.get('platform_slug') or '').strip()})
        offset += len(items)
        if not items or offset >= int(page.get('total') or 0) or len(out) >= MAX_GAMES:
            return out


# ------------------------------------------------------------------------------ folders ----
def folder_name(game):
    """'<Game> (<Platform>) {romm-<id>}' made safe for every filesystem Preludarr supports."""
    def clean(raw):
        safe = re.sub(r'[\x00-\x1f<>:"/\\|?*]+', ' ', str(raw))
        return re.sub(r'\s+', ' ', safe).strip(' .')
    def fit(text, limit):
        raw = text.encode('utf-8')
        if len(raw) <= limit:
            return text
        return raw[:limit].decode('utf-8', 'ignore').rstrip(' .')
    tag = f"{{romm-{int(game['id'])}}}"
    platform = fit(clean(game.get('platform') or ''), 60)
    suffix = (f' ({platform}) ' if platform else ' ') + tag
    title = fit(clean(game['title']), MAX_NAME_BYTES - len(suffix.encode('utf-8'))) or 'Game'
    return title + suffix


def game_id(folder):
    m = TAG.search(Path(str(folder)).name)
    return int(m.group(1)) if m else None


def game_info(config, folder):
    """Title and platform of a game folder, from the last sync (None if unknown)."""
    rid = game_id(folder)
    if rid is None:
        return None
    try:
        return json.loads((Path(config) / GAMES_FILE).read_text()).get(str(rid))
    except (OSError, ValueError):
        return None


def sync_root(app, root, game_list=None):
    """Create missing game folders under one Games root. Returns counts. Never renames or deletes."""
    with _LOCK:
        return _sync_root(app, Path(root), game_list)


def _sync_root(app, root, game_list):
    if root.is_symlink() or not root.is_dir():
        raise FileNotFoundError('Games root folder is unavailable')
    data = load(app.CONFIG)
    if game_list is None:
        game_list = games(data)
    existing = {}
    for entry in root.iterdir():
        rid = game_id(entry)
        if rid is not None and entry.is_dir() and not entry.is_symlink():
            existing.setdefault(rid, entry)
    created = renamed = 0  # renamed stays 0: folders are never renamed (see module notes)
    perms = __import__('permissions')
    for g in game_list:
        if g['id'] in existing:
            continue
        want = root / folder_name(g)
        try:
            if not want.exists():
                os.mkdir(want, 0o775)
                perms.apply_dir(app.CONFIG, want)
                created += 1
        except OSError as error:
            print(f'RomM folder sync skipped one game ({type(error).__name__})', flush=True)
    # Merge: a game RomM no longer lists keeps its entry, so its (kept) folder still looks up correctly.
    try:
        meta = json.loads((Path(app.CONFIG) / GAMES_FILE).read_text())
        meta = meta if isinstance(meta, dict) else {}
    except (OSError, ValueError):
        meta = {}
    meta.update({str(g['id']): {'title': g['title'], 'platform': g['platform'], 'platform_slug': g['platform_slug']} for g in game_list})
    _write_json(Path(app.CONFIG) / GAMES_FILE, meta)
    result = {'at': int(time.time()), 'games': len(game_list), 'created': created, 'renamed': renamed}
    _STATE[str(root)] = result
    return result


def sync_all(app):
    """Sync every Games root (one RomM listing shared by all of them)."""
    kinds = __import__('kinds')
    roots = [r for k, r in app.ROOTS if kinds.is_game(k)]
    if not roots or not configured(app.CONFIG):
        return []
    with _LOCK:
        game_list = games(load(app.CONFIG))
        return [sync_root(app, r, game_list) for r in roots]


# ------------------------------------------------------------------------------------ UI ----
def connect_html(config, notice=''):
    d = load(config)
    st = d.get('status') or {}
    ok = st.get('ok')
    tag = ('<span class="tag arr-ok">Last check succeeded</span>' if ok else '<span class="tag arr-bad">Last check failed</span>'
           if st else '<span class="tag arr-unknown">Not checked</span>')
    last = '; '.join(f"{v['games']} games · {v['created']} folders created · {v['renamed']} renamed" for v in _STATE.values())
    parts = ['<section id="preludarr-romm" aria-labelledby="romm-title" style="margin:24px 0;padding:23px;border:1px solid #485c7b;'
             'background:#1c283e;border-radius:14px;color:#edf4ff">',
             '<h2 id="romm-title">RomM</h2>',
             '<p style="color:#c5d4ea">Connect RomM to give your games theme music. Add a root folder of type <strong>Games</strong> '
             '(Settings → Media Management): Preludarr keeps one folder per RomM game there and fills each with a theme from '
             "Zophar's Domain, or a YouTube title theme you approve. Preludarr only reads from RomM.</p>"]
    if notice:
        bad = notice.startswith('✗')
        parts += ['<p role="', 'alert' if bad else 'status', '" class="arr-banner ', 'bad' if bad else 'good', '">', _e(notice), '</p>']
    parts += ['<div class="arr-card"><div class="conn-head"><div><div class="conn-name">RomM</div>',
              '<span class="tag ', 'on' if d['enabled'] else '', '">', 'On' if d['enabled'] else 'Off', '</span> ', tag, '</div></div>']
    if st.get('message'):
        parts += ['<p class="muted">', _e(st['message']), '</p>']
    if last:
        parts += ['<p class="muted">Last folder sync: ', _e(last), '</p>']
    parts += ['<form method="post" action="/connect/romm" class="romm-form">',
              '<label class="romm-field"><span>RomM address</span><input name="url" type="url" required placeholder="http://192.168.1.10:8080" value="',
              _e(d['url']), '"></label>',
              '<label class="romm-field"><span>API token <span class="muted">(read access is enough)</span></span>',
              '<input name="token" type="password" autocomplete="off" placeholder="',
              'Saved — leave empty to keep it' if d['token'] else 'RomM → Settings → Client API Tokens', '"></label>',
              '<label class="romm-check"><input type="checkbox" name="enabled" value="1"', ' checked' if d['enabled'] or not d['url'] else '', '> Enabled</label>',
              '<div class="romm-actions"><button name="action" value="save">Save &amp; test</button>',
              '<button name="action" value="sync" class="secondary">Sync game folders now</button>',
              '<button name="action" value="remove" class="secondary" formnovalidate>Remove</button></div></form></div>',
              '<style>#preludarr-romm .romm-form{display:flex;flex-direction:column;gap:14px;max-width:640px;margin-top:8px}',
              '#preludarr-romm .romm-field{display:flex;flex-direction:column;gap:6px}#preludarr-romm .romm-field input{width:100%;box-sizing:border-box}',
              '#preludarr-romm .romm-check{display:flex;align-items:center;gap:8px}',
              '#preludarr-romm .romm-actions{display:flex;flex-wrap:wrap;gap:10px}#preludarr-romm .romm-actions button{min-height:44px}</style></section>']
    return ''.join(parts)


def _sync_after_save(app):
    try:
        results = sync_all(app)
        if results and hasattr(app, 'job'):
            for (kind, root) in [(k, r) for k, r in app.ROOTS if __import__('kinds').is_game(k)]:
                app.job(False, root=root)  # index the new folders
    except Exception as error:
        print(f'RomM sync after saving failed ({type(error).__name__})', flush=True)


def post(app, handler, redirect):
    msg = ''
    try:
        size = int(handler.headers.get('Content-Length', '0'))
        if not 0 < size <= 8192:
            raise ValueError('Invalid form.')
        form = urllib.parse.parse_qs(handler.rfile.read(size).decode('utf-8', 'strict'), keep_blank_values=True, max_num_fields=8)
        f = lambda k: form.get(k, [''])[0]  # noqa: E731
        action = f('action')
        with _LOCK:
            d = load(app.CONFIG)
            if action == 'save':
                import media_servers
                d['url'] = media_servers._base_url(f('url'))
                token = f('token').strip()
                if token:
                    if not valid_token(token):
                        raise ValueError('That does not look like a RomM API token.')
                    d['token'] = token
                if not d['token']:
                    raise ValueError('An API token is required.')
                d['enabled'] = f('enabled') == '1'
                ok, text = test(d)
                d['status'] = {'ok': ok, 'message': text, 'at': int(time.time())}
                save(app.CONFIG, d)
                msg = ('✓ Saved. ' if ok else '✗ Saved, but not connected. ') + text
                if ok and d['enabled'] and hasattr(app, 'ROOTS'):
                    # A Games root added before RomM was connected gets its folders now, not at the next scan.
                    threading.Thread(target=_sync_after_save, args=(app,), daemon=True).start()
            elif action == 'remove':
                save(app.CONFIG, {'url': '', 'token': '', 'enabled': False, 'status': {}})
                msg = '✓ RomM connection removed. Game folders and their themes were left untouched.'
        if action == 'sync':
            results = sync_all(app)
            msg = ('✓ ' + '; '.join(f"{r['games']} games · {r['created']} folders created · {r['renamed']} renamed" for r in results)
                   if results else '✗ Add a Games root folder and connect RomM first.')
    except Exception as error:
        msg = '✗ ' + (str(error) if isinstance(error, ValueError) else _error_text(error))
    return redirect(handler, '/media-servers?' + urllib.parse.urlencode({'tab': 'romm', 'romm_notice': msg[:300]}))
