# SPDX-License-Identifier: GPL-3.0-or-later
"""Regression tests for SQLite connections opened with app.db() (issue #35)."""
import os
import sys
import tempfile
from pathlib import Path

work = Path(tempfile.mkdtemp())
for n in ('anime', 'movies'):
    (work / n).mkdir(parents=True, exist_ok=True)
os.environ.update(CONFIG_DIR=str(work / 'config'), TV_ROOT=str(work / 'anime'), MOVIE_ROOT=str(work / 'movies'), AUTO_DOWNLOAD='0', POSTER_BACKGROUND_ENABLED='0')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'preludarr'))

import app  # noqa: E402

results = []


def check(name, ok, detail=''):
    results.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  — {detail}' if detail else ''), flush=True)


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

print(f'{sum(results)}/{len(results)} passed')
sys.exit(0 if all(results) else 1)
