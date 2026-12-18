# SPDX-License-Identifier: GPL-3.0-or-later
"""Root-folder types (Preludarr 1.11, user 2026-10-29: "we should have anime, anime movies, movies and shows. that way splicarr
knows which download source to use for the folders").

Every title stores its root folder's type in shows.library, so the type alone decides the sources:
  Anime TV                          AnimeThemes (+ AniDB titles) -> Plex TV Themes -> ThemerrDB tv     (unchanged)
  Anime Movies                      AnimeThemes -> ThemerrDB movies                                    (unchanged)
  Shows                             Plex TV Themes -> ThemerrDB tv -> optional YouTube search (preview only)
  Movies                            ThemerrDB movies (TMDB, else IMDb) -> optional YouTube search (preview only)
  Games (1.21, RomM)                Zophar's Domain (exact title + platform, installed automatically)
                                    -> YouTube title-theme search (proposals for the Theme Queue)
The stored values are unchanged for existing installs (no database migration).
A Games root folder holds one folder per RomM game, kept in sync from RomM (see romm.py).
"""
TYPES = ('Anime TV', 'Anime Movies', 'Shows', 'Movies', 'Games')
LABELS = {'Anime TV': 'Anime TV', 'Anime Movies': 'Anime Movies', 'Shows': 'Shows', 'Movies': 'Movies', 'Games': 'Games'}
ICONS = {'Anime TV': '🍜', 'Anime Movies': '🍥', 'Shows': '📡', 'Movies': '🎞️', 'Games': '🎮'}  # user 2026-10-30: anime types get anime emojis
# Library tab key, stored type (order = tab order). User 2026-10-29: one sidebar entry "Library" (Collections under it) and
# inside the Library page a tab per type: Anime TV | Anime Movies | Shows | Movies.
NAV = (('series', 'Anime TV'), ('movies', 'Anime Movies'), ('shows', 'Shows'), ('films', 'Movies'), ('games', 'Games'))


def valid(kind):
    return kind in TYPES


def label(kind):
    return LABELS.get(kind, str(kind or ''))


def is_movie(kind):
    return kind in ('Anime Movies', 'Movies')


def is_anime(kind):
    return kind in ('Anime TV', 'Anime Movies')


def is_game(kind):
    return kind == 'Games'


def is_regular(kind):
    # Games (1.21) work like Shows / Movies: source suggestions and installs, no AnimeThemes matching.
    return kind in ('Shows', 'Movies', 'Games')


def present(roots):
    """Types that have at least one root folder, in sidebar order."""
    have = {kind for kind, _ in roots}
    return [kind for kind in TYPES if kind in have]
