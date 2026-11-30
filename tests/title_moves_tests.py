# SPDX-License-Identifier: GPL-3.0-or-later
"""1.20.1: renamed or moved title folders get their saved data back; uncertain cases are left alone. Offline fixtures."""
import io
import json
import os
import sys
import tempfile
import urllib.parse
from pathlib import Path
from unittest.mock import patch

work = Path(tempfile.mkdtemp())
anime, shows, movies = work / 'anime', work / 'shows', work / 'movies'
for root in (anime, shows, movies):
    root.mkdir()
os.environ.update(CONFIG_DIR=str(work / 'config'), TV_ROOT=str(anime), MOVIE_ROOT=str(movies),
                  AUTO_DOWNLOAD='false', POSTER_BACKGROUND_ENABLED='false')
sys.path.insert(0, '/src/preludarr')
import anidb
with patch.object(anidb, 'enabled', return_value=False):
    import app
import title_moves as tm
import root_folders as rf

results = []


def check(name, ok, detail=''):
    results.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  — {detail}' if not ok and detail else ''), flush=True)


app.ROOTS.append(('Shows', shows))
old_names = ['Air Gear', 'Another', 'Twins', 'Twins!', 'Kanon (2002)', 'Gone Show', 'Clash [tvdbid-1]', 'Castlevania', 'Moved Film', 'Tagged']
for name in old_names:
    (anime / name).mkdir()
app.discover()
olds = {n: str(anime / n) for n in old_names}
with app.db() as c:
    c.execute('INSERT INTO media_ids(path,tvdb,source) VALUES(?,?,?)', (olds['Another'], 100, 'sonarr'))
    c.execute('INSERT INTO media_ids(path,tvdb,source) VALUES(?,?,?)', (olds['Tagged'], 5, 'sonarr'))
    c.execute('UPDATE show_added SET added=111 WHERE path=?', (olds['Air Gear'],))
(work / 'config' / 'preludarr_v4_matches.json').write_text(json.dumps({olds['Air Gear']: {'slug': 'air-gear'},
                                                                         olds['Another']: {'slug': 'another-old'}}))
# The renames happen on disk; the next scan marks the old records unavailable.
for old, new in (('Air Gear', 'Air Gear (2006)'), ('Another', 'Another (2012)'), ('Twins', 'Twins (2020)'),
                 ('Kanon (2002)', 'Kanon (2006)'), ('Clash [tvdbid-1]', 'Clash [tvdbid-2]'), ('Tagged', 'Tagged [tvdbid-6]')):
    os.rename(anime / old, anime / new)
os.rmdir(anime / 'Twins!')
os.rmdir(anime / 'Gone Show')
os.rename(anime / 'Castlevania', shows / 'Castlevania (2017)')  # moved to another TV root
os.rename(anime / 'Moved Film', movies / 'Moved Film')          # a movie root is a different kind
app.discover()
new = {n: str(p) for n, p in (('Air Gear', anime / 'Air Gear (2006)'), ('Another', anime / 'Another (2012)'),
                                ('Castlevania', shows / 'Castlevania (2017)'))}
with app.db() as c:
    c.execute('INSERT INTO media_ids(path,tvdb,source) VALUES(?,?,?)', (new['Another'], 100, 'sonarr'))
(work / 'config' / 'preludarr_v4_matches.json').write_text(json.dumps({olds['Air Gear']: {'slug': 'air-gear'},
                                                                         olds['Another']: {'slug': 'another-old'},
                                                                         new['Another']: {'slug': 'another-new'}}))

found = tm.candidates(app)
pairs = dict(found['pairs'])
check('A folder renamed with its year is paired with its new folder', pairs.get(olds['Air Gear']) == new['Air Gear']
      and pairs.get(olds['Another']) == new['Another'])
check('A folder moved to another root of the same kind is paired', pairs.get(olds['Castlevania']) == new['Castlevania'])
check('Two old records claiming one new folder are left alone', olds['Twins'] in found['ambiguous'] and olds['Twins!'] in found['ambiguous'])
check('A different year is never paired', olds['Kanon (2002)'] in found['ambiguous'])
check('A conflicting provider ID tag is never paired', olds['Clash [tvdbid-1]'] in found['ambiguous'])
check('A saved provider ID that disagrees with the new folder\'s ID tag is never paired', olds['Tagged'] in found['ambiguous'])
check('A TV title is never paired with a movie folder, and a vanished folder is reported as gone',
      olds['Moved Film'] in found['gone'] and olds['Gone Show'] in found['gone'])
check('Finding the pairs changes nothing', len(found['pairs']) == 3
      and json.loads((work / 'config' / 'preludarr_v4_matches.json').read_text())[olds['Air Gear']] == {'slug': 'air-gear'})

page = ''.join(rf._renamed_panel(app))
check('Media Management shows the renamed folders with a confirm box', 'Renamed title folders' in page and 'Air Gear (2006)' in page
      and 'name="confirm" value="1" required' in page and '/media-management/renamed' in page and '/media-management/forget-gone' in page)


class Form:
    def __init__(self, text, path):
        data = text.encode()
        self.path = path
        self.headers, self.rfile = {'Content-Length': str(len(data))}, io.BytesIO(data)


def submit(path, text):
    url = rf.post(app, Form(text, path), lambda handler, location: location)
    return urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)['notice'][0]


check('Without the confirmation nothing moves', 'Tick the confirmation box' in submit('/media-management/renamed', 'x=1')
      and len(tm.candidates(app)['pairs']) == 3)
with patch.object(tm.os, 'access', return_value=False):
    refused = submit('/media-management/renamed', 'confirm=1')
check('If the settings cannot be written, nothing is moved', 'not writable' in refused and len(tm.candidates(app)['pairs']) == 3, refused)
message = submit('/media-management/renamed', 'confirm=1')
matches = json.loads((work / 'config' / 'preludarr_v4_matches.json').read_text())
with app.db() as c:
    states = dict(c.execute('SELECT path,state FROM shows').fetchall())
    added = c.execute('SELECT added FROM show_added WHERE path=?', (new['Air Gear'],)).fetchone()
check('Reconnect moves the saved match and dates to the new folder', '3 renamed' in message
      and matches.get(new['Air Gear']) == {'slug': 'air-gear'} and olds['Air Gear'] not in matches and added and added[0] == 111, message)
check("Where the new folder already has its own data, that data wins", matches.get(new['Another']) == {'slug': 'another-new'}
      and olds['Another'] not in matches)
check('The old records leave the library list; the ambiguous ones stay', olds['Air Gear'] not in states and olds['Castlevania'] not in states
      and states.get(olds['Twins']) == 'unavailable' and states.get(new['Air Gear']) != 'unavailable')
check('Forgetting needs the confirmation box', 'Tick the confirmation box' in submit('/media-management/forget-gone', 'x=1'))
message = submit('/media-management/forget-gone', 'confirm=1')
with app.db() as c:
    states = dict(c.execute('SELECT path,state FROM shows').fetchall())
check('Forget removes only titles whose folder is gone; ambiguous ones are kept for you to decide',
      '2 old title' in message and olds['Gone Show'] not in states and olds['Moved Film'] not in states
      and states.get(olds['Kanon (2002)']) == 'unavailable', message)
os.mkdir(anime / 'Gone Show')
check('A folder that exists again is never treated as gone', olds['Gone Show'] not in tm.candidates(app)['gone'])
print(f'{sum(results)}/{len(results)} passed')
sys.exit(0 if all(results) else 1)
