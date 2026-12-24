# SPDX-License-Identifier: GPL-3.0-or-later
"""Regression tests for SQLite connections opened with app.db() (issue #35)."""
import json
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

work = Path(tempfile.mkdtemp())
for n in ('anime', 'movies'):
    (work / n).mkdir(parents=True, exist_ok=True)
os.environ.update(CONFIG_DIR=str(work / 'config'), TV_ROOT=str(work / 'anime'), MOVIE_ROOT=str(work / 'movies'), AUTO_DOWNLOAD='0', POSTER_BACKGROUND_ENABLED='0')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'preludarr'))

# Keep the test offline: AniDB defaults to enabled and would start a background download on import.
(work / 'config' / 'anidb').mkdir(parents=True)
(work / 'config' / 'anidb' / 'settings.json').write_text(json.dumps({'enabled': False}))
network_calls = []
urllib.request.urlopen = lambda *args, **kwargs: network_calls.append(args) or (_ for _ in ()).throw(OSError('offline'))

import anidb  # noqa: E402
anidb_calls = []
anidb.ensure = lambda *args, **kwargs: anidb_calls.append(args)

import app  # noqa: E402

results = []


def check(name, ok, detail=''):
    results.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  — {detail}' if detail else ''), flush=True)


check('importing app does not call anidb.ensure', not anidb_calls, f'{len(anidb_calls)} call(s)')
check('importing app starts no network request', not network_calls, f'{len(network_calls)} call(s)')


def fd_count():
    return len(os.listdir('/proc/self/fd'))


# Warm up one connection so one-time schema and migration work is finished.
with app.db() as c:
    c.execute('SELECT 1').fetchone()
before = fd_count()
for _ in range(25):
    with app.db() as c:
        c.execute('SELECT 1').fetchone()
after = fd_count()
check('with app.db() does not leak file descriptors', after - before <= 2, f'fds before={before} after={after}')

with app.db() as c:
    c.execute('SELECT 1').fetchone()
try:
    c.execute('SELECT 1')
    closed = False
except Exception:
    closed = True
check('connection is closed when the with block exits', closed)

with app.db() as c:
    c.execute('INSERT INTO events(at,name,status,detail) VALUES(?,?,?,?)', (app.now(), 'db-close-test', 'ok', ''))
with app.db() as c:
    row = c.execute('SELECT name FROM events WHERE name=?', ('db-close-test',)).fetchone()
check('changes are committed before the connection closes', row is not None and row[0] == 'db-close-test')

raise_inside = False
try:
    with app.db() as c2:
        c2.execute('INSERT INTO events(at,name,status,detail) VALUES(?,?,?,?)', (app.now(), 'db-close-rollback', 'ok', ''))
        raise RuntimeError('rollback')
except RuntimeError:
    raise_inside = True
with app.db() as c:
    row = c.execute('SELECT name FROM events WHERE name LIKE ?', ('db-close-rollback%',)).fetchone()
try:
    c2.execute('SELECT 1')
    closed = False
except Exception:
    closed = True
check('changes are rolled back and the connection is closed on an error', raise_inside and row is None and closed)
check('no network request was made during the test', not network_calls, f'{len(network_calls)} call(s)')

print(f'{sum(results)}/{len(results)} passed')
sys.exit(0 if all(results) else 1)
