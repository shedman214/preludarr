# SPDX-License-Identifier: GPL-3.0-or-later
"""1.20.1: titles whose folder was renamed inside the same root folder (for example by Sonarr adding the year:
"One Piece" → "One Piece (1999)") or moved to another root folder of the same kind (TV or movies).

The old record stays "unavailable" so nothing saved is lost. candidates() pairs it with its new folder only when the
pairing is certain: the old folder is gone, exactly one current folder has the same title once years and ID tags are
ignored (looked for in the same root first, then in the other roots of the same kind), that folder is claimed by no other old record, and no year or provider ID disagrees.
reconnect() then moves the saved data (matches, history, posters, mappings, ...) with path_moves.remap; where the new
folder already has a record of its own, that record wins. forget() removes old records the user chooses to drop.
Nothing on disk outside /config is touched.
"""
import os
import re
from collections import defaultdict
from pathlib import Path

import path_moves

_TAG = re.compile(r'[\[{]\s*(tvdb|tmdb|imdb|anidb|anilist|mal|myanimelist|tvmaze)(?:id)?\s*[-=:]\s*((?:tt)?\d+)\s*[\]}]', re.I)
_PROVIDER = {'myanimelist': 'mal'}


def _key(app, name):
    return re.sub(r'[\W_]+', ' ', app.clean(name).casefold()).strip()


def _tags(name):
    out = {}
    for provider, value in _TAG.findall(name):
        out[_PROVIDER.get(provider.lower(), provider.lower())] = value.lower()
    return out


def _ids(conn, path):
    row = conn.execute('SELECT tvdb,tmdb,imdb FROM media_ids WHERE path=?', (path,)).fetchone()
    found = {k: str(row[k]).lower() for k in ('tvdb', 'tmdb', 'imdb') if row and row[k] not in (None, '', 0)}
    return found


def _agree(a, b):
    return all(b[k] == v for k, v in a.items() if k in b)


def _kind(label):
    return 'movie' if 'movie' in str(label).lower() else 'tv'


def candidates(app):
    """{'pairs': [(old, new)], 'ambiguous': [old], 'gone': [old]} — read-only."""
    kinds = {str(root): _kind(label) for label, root in app.ROOTS}
    roots = set(kinds)
    with app.db() as c:
        rows = c.execute('SELECT path,state FROM shows').fetchall()
        old_rows = [r['path'] for r in rows if r['state'] == 'unavailable']
        current = defaultdict(list)
        for r in rows:
            if r['state'] != 'unavailable':
                current[str(Path(r['path']).parent)].append(r['path'])
        ids = {p: _ids(c, p) for p in old_rows}
        for paths in current.values():
            ids.update({p: _ids(c, p) for p in paths})
    pairs, ambiguous, gone = [], [], []
    claims = defaultdict(list)
    by_key = {}
    for parent, paths in current.items():
        index = defaultdict(list)
        for p in paths:
            index[_key(app, Path(p).name)].append(p)
        by_key[parent] = index
    for old in old_rows:
        parent = str(Path(old).parent)
        if parent not in roots or not Path(parent).is_dir() or os.path.lexists(old):
            continue  # an unreadable root or a folder that still exists is not "renamed"
        name = Path(old).name
        key = _key(app, name)
        matches = [p for p in by_key.get(parent, {}).get(key, []) if Path(p).is_dir() and not Path(p).is_symlink()]
        if not matches:  # moved to another root folder of the same kind
            matches = [p for other, index in by_key.items() if other != parent and kinds.get(other) == kinds[parent]
                       for p in index.get(key, []) if Path(p).is_dir() and not Path(p).is_symlink()]
        if not matches:
            gone.append(old)
            continue
        new = matches[0]
        old_year, new_year = app.year(name), app.year(Path(new).name)
        if (len(matches) != 1 or (old_year and new_year and old_year != new_year)
                or not _agree(_tags(name), _tags(Path(new).name)) or not _agree(ids[old], ids.get(new, {}))):
            ambiguous.append(old)
            continue
        claims[new].append(old)
        pairs.append((old, new))
    shared = {new for new, olds in claims.items() if len(olds) > 1}
    ambiguous += [old for old, new in pairs if new in shared]
    pairs = [(old, new) for old, new in pairs if new not in shared]
    return {'pairs': sorted(pairs), 'ambiguous': sorted(ambiguous), 'gone': sorted(gone)}


def reconnect(app, olds=None):
    """Move saved data for the still-certain pairs (all of them, or only `olds`). Returns the number of titles moved."""
    pairs = candidates(app)['pairs']
    if olds is not None:
        wanted = set(olds)
        pairs = [p for p in pairs if p[0] in wanted]
    for old, new in pairs:
        path_moves.remap(app, old, new, log_event=False)
    if pairs:
        app.event('Root folders', 'renamed folders reconnected',
                  f'{len(pairs)} renamed title folder(s): saved data moved to the new folder names')
    return len(pairs)


def forget(app, olds):
    """Drop old records the user chose, only while their folder is still gone and they are still unavailable."""
    current = candidates(app)
    allowed = set(current['gone']) | set(current['ambiguous'])
    chosen = [p for p in olds if p in allowed]
    with app.db() as c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for p in chosen:
            c.execute("DELETE FROM shows WHERE path=? AND state='unavailable'", (p,))
            for table in ('title_availability', 'theme_retry'):
                if table in tables:
                    c.execute(f'DELETE FROM {table} WHERE path=?', (p,))  # nosec B608 - table names are the fixed tuple above
    if chosen:
        app.event('Root folders', 'old titles forgotten', f'{len(chosen)} title(s) whose folders are gone were removed from the library list')
    return len(chosen)
