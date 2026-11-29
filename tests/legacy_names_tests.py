# SPDX-License-Identifier: GPL-3.0-or-later
"""1.20: installs from before the rename (when the app was called Themearr) keep every setting, sign-in account,
table, theme history folder and backup. Offline; fixture data only."""
import errno
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, '/src/preludarr')
import legacy_names as n

results = []


def check(name, ok, detail=''):
    results.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  — {detail}' if not ok and detail else ''), flush=True)


work = Path(tempfile.mkdtemp())

# ------------------------------------------------------------------ settings files ----
config = work / 'config'
config.mkdir()
for old in n.CONFIG_FILES:
    (config / old).write_text('old:' + old)
(config / 'themearr_general.json').write_text('{"instance_name": "Old"}')
(config / 'preludarr_arr.json').write_text('{"instances": []}')  # already has a new file: the old one must not overwrite it
outside = work / 'outside.json'
outside.write_text('secret')
(config / 'themearr_sources.json').unlink()
(config / 'themearr_sources.json').symlink_to(outside)
(config / '.themearr-auth').mkdir()
(config / '.themearr-auth' / 'account.json').write_text('{"user": "admin"}')
logged = []
renamed = n.migrate_config(config, log=logged.append)
check('Every old settings file gets its Preludarr name, contents unchanged',
      all((config / new).read_text() == 'old:' + old for old, new in n.CONFIG_FILES.items()
          if old not in ('themearr_general.json', 'themearr_arr.json', 'themearr_sources.json'))
      and json.loads((config / 'preludarr_general.json').read_text()) == {'instance_name': 'Old'})
check('An existing Preludarr file is never overwritten; the old one is kept and reported',
      (config / 'preludarr_arr.json').read_text() == '{"instances": []}' and (config / 'themearr_arr.json').exists()
      and any('themearr_arr.json' in m and 'nothing was overwritten' in m for m in logged))
check('A symlinked old file is not followed or moved', (config / 'themearr_sources.json').is_symlink()
      and not (config / 'preludarr_sources.json').exists() and outside.read_text() == 'secret')
check('The sign-in account folder moves with its account',
      (config / '.preludarr-auth' / 'account.json').read_text() == '{"user": "admin"}' and not (config / '.themearr-auth').exists())
check('Running it again changes nothing', n.migrate_config(config, log=logged.append) == [] and renamed)

# ------------------------------------------------------------------ sign-in folder fallback ----
fresh = work / 'fresh'
fresh.mkdir()
(fresh / '.themearr-auth').mkdir()
check('Until it is renamed, the old account folder is still used (never "no account yet")',
      n.auth_folder(fresh) == fresh / '.themearr-auth')
(fresh / '.preludarr-auth').mkdir()
check('Once the Preludarr folder exists it is used', n.auth_folder(fresh) == fresh / '.preludarr-auth')
check('A new install uses the Preludarr folder', n.auth_folder(work / 'empty') == work / 'empty' / '.preludarr-auth')

# ------------------------------------------------------------------ database tables ----
db = sqlite3.connect(':memory:')
db.execute('CREATE TABLE themearr_poster_batches_v143 (job TEXT)')
db.execute('CREATE TABLE themearr_poster_batch_paths_v143 (job TEXT, path TEXT)')
db.execute("INSERT INTO themearr_poster_batch_paths_v143 VALUES ('j', '/anime/A')")
n._tables_done = False
n.migrate_tables(db)
tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
check('Poster-request tables are renamed with their rows', tables == set(n.TABLES.values())
      and db.execute('SELECT path FROM preludarr_poster_batch_paths_v143').fetchone()[0] == '/anime/A')

# ------------------------------------------------------------------ environment ----
probe = ("import sys;sys.path.insert(0,'/src/preludarr');import legacy_names as n;"
         "print(n.env('PUBLIC_URL'),n.env('WRITE_AUTH','-'),n.env('LIBRARY_MOUNTS'),n.env('DEMO','none'))")
env = {k: v for k, v in os.environ.items() if not k.startswith(('THEMEARR_', 'SPLICARR_', 'PRELUDARR_'))}
env.update(THEMEARR_PUBLIC_URL='https://old.example.org', PRELUDARR_PUBLIC_URL='https://new.example.org',
           SPLICARR_WRITE_AUTH='splicarr-hash', PRELUDARR_WRITE_AUTH='prelud-hash', PRELUDARR_LIBRARY_MOUNTS='/media')
out = subprocess.run([sys.executable, '-B', '-c', probe], env=env, capture_output=True, text=True).stdout.split()
check('Old template variables keep their priority (THEMEARR_, then SPLICARR_, then PRELUDARR_)',
      out == ['https://old.example.org', 'splicarr-hash', '/media', 'none'], out)

# ------------------------------------------------------------------ backups and leftovers ----
check('Old backup names and file names are translated on restore', n.current_name('themearr_general.json') == 'preludarr_general.json'
      and n.current_name('library.db') == 'library.db' and n.OLD_BACKUP_SCHEMA == 'themearr.system-backup.v1')
src = {p.name: p.read_text() for p in Path('/src/preludarr').glob('*.py')}
check('Restore accepts both backup formats and lets the new name win', 'legacy_names.OLD_BACKUP_SCHEMA' in src['restore.py']
      and 'legacy_names.current_name' in src['restore.py'])
check('Jellyfin/Emby keep the device saved tokens belong to (no forced sign-out)',
      n.MEDIA_SERVER_DEVICE_ID == 'themearr-connect-v3' and all('legacy_names' in src[f] and 'MEDIA_SERVER_DEVICE_ID' in src[f]
                                                              for f in ('emby_signin.py', 'jellyfin_quickconnect.py', 'media_servers.py')))
import theme_management as tm  # noqa: E402
show = work / 'anime' / 'Show'
(show / '.themearr-recovery').mkdir(parents=True)
(show / '.themearr-recovery' / 'saved.mp3').write_bytes(b'ID3')
fd = os.open(show, os.O_RDONLY | os.O_DIRECTORY)
try:
    first = tm._tm_recovery_name(fd)
finally:
    os.close(fd)
check('An older theme history folder is renamed on first use, with its saved themes',
      first == '.preludarr-recovery' and (show / '.preludarr-recovery' / 'saved.mp3').read_bytes() == b'ID3'
      and not (show / '.themearr-recovery').exists())
A1 = 'theme-20261001T000000Z-' + 'a' * 32 + '.mp3'
A2 = 'theme-20261101T000000Z-' + 'b' * 32 + '.mp3'
both = work / 'anime' / 'Both'
(both / '.themearr-recovery').mkdir(parents=True, mode=0o700)
(both / '.preludarr-recovery').mkdir(mode=0o700)
(both / '.themearr-recovery' / A1).write_bytes(b'old')
(both / '.preludarr-recovery' / A2).write_bytes(b'new')
check('If both history folders exist, the old saved themes join the new folder and both are listed',
      tm._tm_archives(both) == [A2, A1] and (both / '.preludarr-recovery' / A1).read_bytes() == b'old'
      and not (both / '.themearr-recovery').exists())
clash = work / 'anime' / 'Clash'
(clash / '.themearr-recovery').mkdir(parents=True, mode=0o700)
(clash / '.preludarr-recovery').mkdir(mode=0o700)
(clash / '.themearr-recovery' / A1).write_bytes(b'old')
(clash / '.preludarr-recovery' / A1).write_bytes(b'new')
check('A saved theme with the same name is never overwritten; the old folder keeps it',
      tm._tm_archives(clash) == [A1] and (clash / '.preludarr-recovery' / A1).read_bytes() == b'new'
      and (clash / '.themearr-recovery' / A1).read_bytes() == b'old')
only_old = work / 'anime' / 'OnlyOld'
(only_old / '.themearr-recovery').mkdir(parents=True, mode=0o700)
(only_old / '.preludarr-recovery').mkdir(mode=0o700)
(only_old / '.themearr-recovery' / A1).write_bytes(b'old')
os.chmod(only_old / '.preludarr-recovery', 0o500)  # the new folder cannot take files (as on a read-only library)
listed = tm._tm_archives(only_old)
os.chmod(only_old / '.preludarr-recovery', 0o700)
check('If the themes cannot be moved, the folder that holds them keeps being used', os.geteuid() == 0 or listed == [A1], listed)

# ------------------------------------------------------------------ interrupted or link-less moves ----
half = work / 'half'
half.mkdir()
(half / 'themearr-youtube-cookies.txt').write_text('cookie')
os.link(half / 'themearr-youtube-cookies.txt', half / 'preludarr-youtube-cookies.txt')  # stopped between link and unlink
n.migrate_config(half, log=lambda m: None)
check('A move that stopped halfway is finished (one file, one link)', not (half / 'themearr-youtube-cookies.txt').exists()
      and os.stat(half / 'preludarr-youtube-cookies.txt').st_nlink == 1)
ro = work / 'ro'
ro.mkdir()
(ro / 'themearr_auto.json').write_text('{}')
os.link(ro / 'themearr_auto.json', ro / 'preludarr_auto.json')
real_unlink = os.unlink


def read_only(*a, **k):
    raise OSError(errno.EROFS, 'Read-only file system')


os.unlink = read_only
try:
    ro_log = []
    n.migrate_config(ro, log=ro_log.append)
    ro_ok = True
except OSError:
    ro_ok = False
finally:
    os.unlink = real_unlink
check('On a read-only config folder an unfinished move is reported, never a crash',
      ro_ok and (ro / 'preludarr_auto.json').exists() and any('Could not remove' in m for m in ro_log))
nolink = work / 'nolink'
nolink.mkdir()
(nolink / 'themearr_public_url.json').write_text('{"url": "https://x.example.org"}')
real_link = os.link


def refuse(*a, **k):
    raise OSError(errno.EOPNOTSUPP, 'Operation not supported')


os.link = refuse
try:
    n.migrate_config(nolink, log=lambda m: None)
finally:
    os.link = real_link
check('Where hard links are not supported, the file is simply renamed', not (nolink / 'themearr_public_url.json').exists()
      and json.loads((nolink / 'preludarr_public_url.json').read_text())['url'] == 'https://x.example.org')
check('Theme history folders from older releases are still found', "OLD_RECOVERY_DIR" in src['theme_management.py']
      and n.OLD_RECOVERY_DIR == '.themearr-recovery')
check('Only legacy_names.py spells the old stored names',
      not [f for f, text in src.items() if f != 'legacy_names.py' and any(x in text for x in (
          "'themearr_", '"themearr_', "'.themearr-", "'themearr-custom-upload-", "'themearr-youtube-", 'themearr_session'))])

print(f'{sum(results)}/{len(results)} passed')
sys.exit(0 if all(results) else 1)
