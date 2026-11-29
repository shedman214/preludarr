# SPDX-License-Identifier: GPL-3.0-or-later
"""1.20: every name Preludarr uses is Preludarr's own. Installs from before 1.20 (back when the app was called
Themearr) have settings files and database tables with the old name; they keep working:

* on the first start, each old settings file is renamed to its new name once. An existing new file is never
  overwritten (the old one is then left alone and reported);
* the two poster-request tables are renamed inside the database the first time it is opened;
* a backup made before 1.20 restores under the new names (restore.apply_pending asks current_name).

This module is the one place in the app that still has to spell the old name.
"""
import errno
import os
import threading
from pathlib import Path

# settings files in the config folder: old name -> new name
CONFIG_FILES = {
    old: 'preludarr' + old[len('themearr'):] for old in (
        'themearr_api_key', 'themearr_arr.json', 'themearr_auto.json', 'themearr_backup_schedule.json',
        'themearr_general.json', 'themearr_library_health.json', 'themearr_media_servers_v1.json',
        'themearr_permissions.json', 'themearr_public_url.json', 'themearr_rate_limits.json',
        'themearr_root_folders.json', 'themearr_sources.json', 'themearr_theme_trash.json', 'themearr_updates.json',
        'themearr_v4_matches.json', 'themearr_youtube_channel.json', 'themearr_youtube_cookie_test.json',
        'themearr_youtube_key_test.json', 'themearr_youtube_search.json', 'themearr_youtube_search_usage.json',
        'themearr-youtube-cookies.txt',
    )
}

# private folders in the config folder: old name -> new name (.preludarr-auth holds the login account)
CONFIG_DIRS = {'.themearr-auth': '.preludarr-auth'}

# per-title theme history folder inside each anime folder (renamed when that folder's history is next used)
OLD_RECOVERY_DIR = '.themearr-recovery'

# tables in library.db: old name -> new name
TABLES = {
    'themearr_poster_batches_v143': 'preludarr_poster_batches_v143',
    'themearr_poster_batch_paths_v143': 'preludarr_poster_batch_paths_v143',
}

# leftovers an interrupted older install or keep step can leave in a show folder
OLD_STAGED_THEME = '.themearr-theme.tmp'
OLD_KEEP_PREFIX = '.themearr-keep-'
OLD_UPLOAD_PREFIX = 'themearr-custom-upload-'
# The device Preludarr signed in as on Jellyfin / Emby. It stays as it is: users' saved access tokens belong to
# this device, so a new id could sign Preludarr out of their media server. It only appears in their Devices list.
MEDIA_SERVER_DEVICE_ID = 'themearr-connect-v3'
# the format tag inside system backups made before 1.20
OLD_BACKUP_SCHEMA = 'themearr.system-backup.v1'

# filesystems (or mounts) that refuse hard links
_NO_HARD_LINKS = {errno.EPERM, errno.EXDEV, errno.EMLINK, errno.EOPNOTSUPP, errno.ENOTSUP, errno.ENOSYS}

_tables_done = False
_tables_lock = threading.Lock()


def env(key, default=''):
    """A setting from the environment by its Preludarr name (PRELUDARR_<key>). The names of older releases still work:
    THEMEARR_<key> wins, then SPLICARR_<key>, then PRELUDARR_<key> — the order every release since 1.10 used, so an
    existing Unraid template is never overridden. Read live, not once at start."""
    for prefix in ('THEMEARR_', 'SPLICARR_', 'PRELUDARR_'):
        value = os.environ.get(prefix + key)
        if value is not None:
            return value
    return default


def current_name(name):
    """The name a settings file has now (old names map to their Preludarr name, others are unchanged)."""
    return CONFIG_FILES.get(name, name)


def migrate_config(config, log=print):
    """Rename old settings files once; never overwrite, never follow a symlink. Returns the renamed names."""
    root = Path(config)
    if not root.is_dir() or root.is_symlink():
        return []
    renamed = []
    for old, new in CONFIG_FILES.items():
        source, target = root / old, root / new
        if source.is_symlink() or not source.is_file():
            continue
        if target.exists() or target.is_symlink():
            if not target.is_symlink() and os.path.samefile(source, target):
                try:
                    os.unlink(source)  # a move stopped between its two steps: finish it
                    renamed.append(new)
                except OSError as error:  # read-only config: the new name works; the extra link stays
                    log(f'Could not remove the old name {old}: {error}')
            else:
                log(f'Kept {old}: {new} already exists (nothing was overwritten)')
            continue
        try:
            try:
                os.link(source, target)  # fails instead of replacing a file that appeared meanwhile
            except OSError as error:
                if error.errno not in _NO_HARD_LINKS:
                    raise
                os.rename(source, target)  # a filesystem without hard links: a plain rename (checked just above)
            else:
                os.unlink(source)
            renamed.append(new)
        except OSError as error:
            log(f'Could not rename {old} to {new}: {error}. Preludarr will not read the old file; rename it by hand.')
    for old, new in CONFIG_DIRS.items():
        source, target = root / old, root / new
        if source.is_symlink() or not source.is_dir():
            continue
        if target.exists() or target.is_symlink():
            log(f'Kept {old}: {new} already exists (nothing was overwritten)')
            continue
        try:
            os.rename(source, target)
            renamed.append(new)
        except OSError as error:
            log(f'Could not rename {old} to {new}: {error}')
    if renamed:
        log('Renamed settings to Preludarr names: ' + ', '.join(renamed))
    return renamed


def auth_folder(config):
    """The login-account folder: the Preludarr one, or the old one when its rename has not happened (so an existing
    account is never mistaken for "no account yet")."""
    root = Path(config)
    new, old = root / CONFIG_DIRS['.themearr-auth'], root / '.themearr-auth'
    if not new.exists() and not new.is_symlink() and old.is_dir() and not old.is_symlink():
        return old
    return new


def migrate_tables(conn):
    """Rename the old poster-request tables once per process (cheap no-op afterwards)."""
    global _tables_done
    if _tables_done:
        return
    with _tables_lock:
        if _tables_done:
            return
        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for old, new in TABLES.items():
            if old in names and new not in names:
                conn.execute(f'ALTER TABLE "{old}" RENAME TO "{new}"')
        conn.commit()
        _tables_done = True
