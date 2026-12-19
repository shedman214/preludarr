# Changelog

All notable changes to Preludarr are listed here. Preludarr was previously named **Splicarr** (1.10–1.11) and, before that, **Themearr**.

Versions follow [Semantic Versioning](https://semver.org/):
- `MAJOR.MINOR.PATCH`, for example `1.12.0`;
- pre-releases add a suffix: `1.12.0-beta.1`, `1.12.0-beta.2`, …;
- development builds end in `-dev` and are never published.

Each release says what changed for users. Upgrades keep your data, settings and backups unless a release says otherwise.

## [1.21.2] — 2026-12-19

YouTube downloads work again when you use a cookies.txt file.

### 🔧 Fixed
- **YouTube with cookies.** YouTube changed its player, and the bundled yt-dlp could no longer solve its challenge, so with cookies every YouTube download failed with "Requested format is not available". Preludarr now ships yt-dlp 2026.12.12 (with yt-dlp-ejs 0.9.0), and downloads through your cookies work again.

## [1.21.1] — 2026-12-18

A small fix so you can add a Games root folder straight from the Add Root Folder dialog.

### 🔧 Fixed
- **Games in Add Root Folder.** The Add Root Folder dialog now offers the Games (RomM) type, with a short explanation. Before, Games could only be chosen when editing an existing root folder.
- **Game folders appear right away.** Saving a working RomM connection now creates the game folders immediately, so a Games root folder added before connecting RomM no longer waits for the next scan.

## [1.21.0] — 2026-12-18

Your games get theme music too: connect RomM, add a Games root folder, and Preludarr finds each game's title theme.

### ✨ Highlights
- **Games (RomM)** as a new root-folder type, next to Anime TV, Anime Movies, Shows and Movies.
- **Two game music sources:** Zophar's Domain first, YouTube as the backup.
- **Everything you already use works for games:** Library, Missing Themes, Theme Browser, Theme Queue, Theme Management, Activity and Undo.

### ➕ Added
- **Connect → RomM.** Enter your RomM address and a read-only API token (RomM → Settings → Client API Tokens). The token is stored privately in `/config` and is never shown again.
- **Games root folders.** Preludarr keeps one folder per RomM game, named `<Game> (<Platform>) {romm-<id>}`, and fills it with a `theme.mp3`. Folders are created on each scan and found by their `{romm-<id>}` tag, so they are never renamed. Nothing is ever deleted: a game removed from RomM keeps its folder and theme.
- **Zophar's Domain.** Looks for an album with exactly the game's title on the same platform and takes its title-screen, opening or main theme. Logo jingles, sound effects, game-over and ending cues, and tracks shorter than about 25 seconds are skipped. With Automatic Themes on, these exact matches install by themselves.
- **YouTube for games.** Asked only when Zophar's Domain has nothing. One search per game through your YouTube download client, not the YouTube Data API, so Shows and Movies keep their daily search budget. Only results that name the game and look like a title, main or opening theme are kept; trailers, gameplay, covers, remixes, hacks and remakes are skipped. Picks wait for your approval on the title page or in the Theme Queue.
- **Download Clients.** On/off switches for Zophar's Domain and YouTube (games).
- **RomM plays the themes.** With the [rommking](https://github.com/shedman214/rommking) build of RomM, put the Games root folder inside RomM's resources folder as `preludarr-games`, and each game's page plays its theme. With other RomM builds the folders are still a complete per-game theme library.

## [1.20.1] — 2026-11-29

When Sonarr or Radarr renames a title folder, Preludarr can now bring its saved data along.

### ➕ Added
- **Renamed title folders.** Settings → Media Management lists titles whose folder was renamed (for example `One Piece` → `One Piece (1999)`) or moved to another root folder of the same kind. One confirmed click moves their saved data — remembered matches, theme history, posters, provider IDs, media-server mappings and dates — to the new folder name, and removes the old entry from the library list.
- **Forget old titles.** Titles whose folder no longer exists anywhere can be removed from the library list, after confirmation.

### 🔄 Changed
- **Only certain matches.** A folder is paired only when exactly one current folder has the same title once years and ID tags are ignored, and no year or provider ID disagrees. Anything less certain is listed and left alone. Where the new folder already has saved data of its own, its remembered match and mappings are kept; dates keep the earlier one, posters the one with an image, and provider IDs are combined.
- **Root folder moves** now keep the new location's remembered match when both locations have one.

## [1.20.0] — 2026-11-29

Preludarr finishes leaving its old name behind. Nothing changes in how you use it, and nothing needs to be done.

### 🔄 Changed
- **Every stored name is Preludarr's own.** Settings files (`themearr_*.json` → `preludarr_*.json`), the sign-in account folder, two poster-request database tables, the theme history folder inside each title (`.themearr-recovery` → `.preludarr-recovery`) and the backup format now use the Preludarr name.
- **Automatic, one-time move on upgrade.** On the first start, each old settings file is renamed once. An existing Preludarr file is never overwritten, and links are never followed. Theme history folders are renamed the first time each title's history is used; if a library is read-only, the old folder keeps working.

### ⚠️ Upgrade notes
- **Sign in again after updating, as after every update.** The sign-in cookie now has the Preludarr name as well.
- **Backups from older versions still restore.** Their settings come back under the new names.
- **Unraid templates keep working.** Old `THEMEARR_*` and `SPLICARR_*` settings still apply, with the same priority as before.
- **Jellyfin and Emby stay signed in.** Preludarr keeps the device ID that your saved media-server tokens belong to.

## [1.19.1] — 2026-11-28

A small layout fix for Theme Studio.

### 🔧 Fixed
- **Theme Studio form layout.** The trim, fade, song and artist boxes now fit their columns on wide screens and stack full-width under their labels on phones, instead of overlapping or sticking out of the panel.
- **Clearer session timeout.** The Studio page now says the editor session expires 15 minutes after you open it or last generate a preview, and that changing the form alone does not extend it.

## [1.19.0] — 2026-11-28

This update gives you a complete audio review and editing workspace before you commit a new theme to your library.

### ✨ Highlights
- Trim, fade, normalize and preview your theme audio using Theme Studio.
- Compare the installed theme with the rendered replacement and seek through its real audio waveform.
- See the source, song, artist, OP/ED track, version and duration recorded for successful installations.

### ➕ Added
- **Theme Studio.** Open it from the current theme, an AnimeThemes track, or an already reviewed custom upload or YouTube audio. Choose a clip, add fades, adjust song and artist labels and optionally normalize perceived loudness. Generate a temporary MP3 preview, listen and explicitly confirm installation.
- **Installation history.** Theme Browser shows recent successful installations and restores with source information and track metadata when available. Metadata follows a moved root folder. Previously installed themes without a recorded history are left untouched.

### 🔄 Changed
- **Audio previews and replacement.** Studio previews support seeking and A/B playback. Confirmation installs the exact rendered MP3, not another conversion. An existing theme is kept in the recycle bin before replacement, and changing the installed theme or the preview invalidates the old confirmation. Editor sessions are private, bounded and temporary.
- **Resource limits.** Theme Studio uses the shared one-conversion slot. Leaving or cancelling Studio never changes the library's theme files.

### ⚠️ Upgrade notes
- Studio is optional. Automatic Themes, Theme Queue and ordinary manual installs retain their existing rules. The manual-audio setting still applies to user uploads and YouTube audio.
- History starts with this release; older installed themes are not assigned guessed track or artist information. Only one theme.mp3 is active for each title; recoverable prior audio follows your existing recycle-bin retention.

## [1.18.0] — 2026-11-27

This update connects your media services more closely to Preludarr while giving you control over when background work runs.

### ✨ Highlights
- Discover media-server libraries and automatically map titles by exact paths or verified provider IDs.
- React to Sonarr and Radarr imports without waiting for the next full library scan.
- System → Tasks lets you control background processing hours, priorities and resource usage.

### ➕ Added
- **Automatic media-server mapping.** Choose libraries and translate their paths to your Preludarr root folders. A coverage report shows mapped and unresolved titles; conflicting identities stay unmapped. Plex, Jellyfin and Emby support independent connections and optional targeted refresh. Existing explicit item mappings take precedence.
- **Sonarr and Radarr import webhooks.** Enable them per connected instance in System → Tasks with a separate header-only webhook key. Repeat notifications for the same title coalesce. Preludarr verifies the item with the configured Arr instance and uses its registered path mapping; automatic installs follow your existing mode and anime Theme Profiles.
- **Tasks & Resource Management.** Durable scheduled scans, import tasks and mapping rebuilds survive restarts. Pause, resume or cancel work at safe boundaries. Choose Eco, Balanced or Performance, processing hours, an optional host-load threshold and an automatic-theme priority root.

### 🔄 Changed
- **Background resource limits.** Scheduled and import-triggered automatic installs share your configured attempt limit within a scan interval. The Theme Queue and background lookups honor the processing policy, and all theme conversions use a single shared slot. Explicit manual actions remain available.
- **Targeted media refresh.** When enabled for a server, a successful install refreshes only the mapped item. Automatic links expire and are invalidated if their connection or library selection changes; manual mappings remain available.

### ⚠️ Upgrade notes
- Existing connections, files, profiles and manual mappings are retained. Import webhooks and automatic library mapping are optional; configure them in System → Tasks and Settings → Connect → Media servers. Additional servers do not start refreshing on upgrade.
- Scheduled scans remain the fallback. An import never creates a folder or replaces an existing theme. Shows and Movies remain manual.
- Balanced keeps the existing background pace; Eco slows it down. Processing windows use the container's local time. A paused/cancelled task finishes any atomic install already underway.

## [1.17.0] — 2026-11-27

This update gives you stronger anime identity matching and more control over which theme is chosen for each anime library.

### ✨ Highlights
- Smart Matching V6 can identify anime by verified provider IDs in folder names, even when local and provider titles differ.
- Anime Theme Profiles let each title inherit a global or root-folder preference, or choose its own.

### ➕ Added
- **Smart Matching V6.** Confirmed matches still take precedence. AniDB, AniList and MyAnimeList folder tags are checked against AnimeThemes; ambiguous results and conflicting IDs, years or library types wait for manual review. Theme Browser shows the verified identity and Match / Import uses the same checks.
- **Anime Theme Profiles.** Choose the first or latest opening, first ending, a stable random opening, prefer lossless source audio when identified, Review only, or Do not auto-theme or queue. Set the default and root overrides in Media Management; choose a title override in its Theme Browser. Profiles follow a moved root folder.

### 🔄 Changed
- **Theme Queue and Automatic Themes.** Both use the active anime profile. Review-only titles require a deliberate choice; excluded titles are not queued or automatically downloaded. A changed profile invalidates an approved queue proposal until you review a new one. Existing themes are never replaced.
- **Match evidence.** Title-based matching retains its original behavior when no supported ID is supplied; a verified-ID match explains its actual evidence instead of reporting it as a title similarity.

### ⚠️ Upgrade notes
- The original first-opening behavior remains the default. Profiles apply to new anime installs and queue proposals, not to themes you already installed. Shows and Movies retain their existing suggestion behavior. Manual track selection and confirmed replacement are unchanged.
- If an ID-tagged title was already in Needs review, use Retry or open its Theme Browser to run the new matching checks.
- TVDB, TMDB and IMDb tags remain supported for their existing title cleanup and media-source purposes; AnimeThemes does not provide direct lookup by those IDs.

## [1.16.3] — 2026-11-27

This reliability update makes theme matching, installation and recovery more dependable, especially when a provider or a library mount is temporarily unavailable.

### ✨ Highlights
- Temporary provider failures are retried instead of leaving automatic theme installs stuck in Needs review.
- Automatic and manual theme installation use the same verified, no-overwrite pipeline.

### ➕ Added
- **Unavailable folders.** A title whose folder or library mount disappears is marked unavailable rather than losing its saved state. A rescan checks the folder when it returns and preserves previous matching review decisions.

### 🔧 Fixed
- **AnimeThemes alternatives.** Plausible alternative titles and their preview and provider links are displayed again.
- **Theme recovery.** Restoring from Theme Management completes successfully, updates the library and removes the used recovery entry without replacing an existing theme.
- **Automatic installs.** Exact tracks are checked again before download, conversion uses the same resource limits and ownership checks as a manual install, and configured targeted media-server refreshes run after success.
- **Provider retries and suggestions.** Temporary failures use a cooldown, old failed lookups are refreshed, and changes to source settings or relevant credentials invalidate cached suggestions. An updated suggestion cannot silently replace the one you reviewed.
- **Windows Sonarr and Radarr paths.** Creating missing folders also works with mapped drive and UNC paths.
- **Release validation.** Matching regression comparisons report their true result; failures no longer pass the test gate silently.

### ⚠️ Upgrade notes
- Existing files, saved matches and settings are kept. The next scan requeues recognizable previous provider failures, including the folder-ID-tag 404 fixed in 1.16.1. Automatic retries respect your existing Automatic Themes settings.
- A missing mount or renamed title folder remains in the library as unavailable; no media files are deleted. Rescan after the folder returns.

## [1.16.2] — 2026-11-25

This update fixes ThemerrDB lookups for TV shows and movies.

### 🔧 Fixed

- **ThemerrDB theme suggestions.** Preludarr now uses ThemerrDB’s current address for TMDB and IMDb lookups. The old address returned 404s, making titles with themes appear to have no entry. Thanks to @supervo87 for reporting it in #25 and @bfs2021 for the fix in #26.

## [1.16.1] — 2026-11-23

### 🔧 Fixed
- **Automatic AnimeThemes matching failed with "HTTP Error 404: Not Found"** when anime folders carry ID tags from Sonarr, Radarr, Jellyfin or Plex naming, such as `Black Clover (2017) [tvdbid-331753]`, `{tvdb-331753}`, `{imdb-tt7441658}` or `[tmdbid-73223]`. Preludarr now ignores these tags when it looks up a title. This also improves poster, AniDB and theme-source lookups for those folders. Thanks to @axee4 for the report (#22).
- When AniList simply doesn't know a title, the reason now reads "AniList did not identify the series" instead of an HTTP error.

### ⚠️ Upgrade notes
- No settings change needed. Titles that failed with the 404 error are retried by the next scheduled run, or right away with **Retry** on the title.

## [1.16.0] — 2026-11-11

This release brings anime themes back: Preludarr now finds them through AnimeThemes' new API, after its old one stopped answering.

### ✨ Highlights
- Anime theme searches, matches and downloads work again.

### 🔄 Changed
- **AnimeThemes' new API.** AnimeThemes retired the API Preludarr used, and it now answers every request with an error (HTTP 503), even though its website and downloads still work. Preludarr now asks AnimeThemes' current API (GraphQL), the same one its website uses. Searches, AniDB look-ups, theme lists and cover images all come from there; how titles are matched, what is checked before installing, and where audio is downloaded from are unchanged. If the new API is ever unavailable, Preludarr tries the old one.

### 🔧 Fixed
- **No anime themes found.** Anime theme searches failed with "HTTP Error 503: Service Unavailable" for every title. They work again.

## [1.15.1] — 2026-11-10

This release tells you when AnimeThemes itself is down, renames the main log to preludarr.log and updates system packages in the image.

### ✨ Highlights
- System → Overview now shows whether AnimeThemes is up, and explains what it means when it isn't.

### ➕ Added
- **AnimeThemes status on Overview.** A new card shows **Online**, **Slowing down**, **⚠ Down** (since when, and the reason, for example HTTP 503) or **Not checked yet**. When AnimeThemes is down, it explains that this is on AnimeThemes' side: anime theme searches and downloads wait and retry on their own, installed themes and your library aren't affected, and there's nothing to change in Preludarr. The status comes from Preludarr's own recent requests; opening the page never contacts AnimeThemes.

### 🔄 Changed
- **Main log renamed to `preludarr.log`.** System → Logs and downloads now use `preludarr.log`. On start, an existing `themearr.log` and its older copies are renamed automatically, so nothing is lost. A copy that couldn't be renamed (because a newer file already has that name) stays readable under its old name.

### 🔧 Fixed
- **Security updates in the image.** The image now installs the latest Alpine package fixes when it's built (this release: `krb5-libs` and `zlib`).

## [1.15.0] — 2026-11-08

This release fetches missing posters much faster and wastes fewer lookups.

### ✨ Highlights
- Background posters arrive about 18× faster: one lookup every 10 seconds, up to 360 an hour (was one every 180 seconds, at most 20 an hour).

### 🔄 Changed
- **Faster background posters.** A library with about 3,700 missing posters now finishes in roughly 10 hours instead of about a week. Every provider still has its own rate limit (AniList 20 requests a minute by default), and Preludarr pauses a provider whenever it says "slow down" (HTTP 429). Existing posters are never replaced and theme music is never installed. `POSTER_BACKGROUND_DELAY` and `POSTER_BACKGROUND_LIMIT` still override the pace (now at least 5 seconds and at most 600 an hour).
- **Less work per lookup.** Preludarr builds its list of shows to check once and refreshes it every 10 minutes, instead of re-reading the whole library before every lookup. Shows whose folder no longer exists are skipped.

### 🔧 Fixed
- **TVDB "slow down" ignored.** A TVDB search that answered HTTP 429 did not pause TVDB; it now does, like AniList and TMDB.
- **Retry-After as a date.** A Retry-After value sent as a date, or one that can't be read, could stop Preludarr from pausing a provider. It now always pauses (30 seconds when the value can't be read).
- **Cooldown after a manual lookup.** A show you looked up by hand while background processing was running now waits out its cooldown instead of being looked up again straight away.

### ⚠️ Upgrade notes
- If your container sets `POSTER_BACKGROUND_DELAY` or `POSTER_BACKGROUND_LIMIT`, those values still apply. Remove them to get the new faster defaults.

## [1.14.3] — 2026-11-05

This release lets you reset a forgotten password from the sign-in page, using a one-time code that only appears in the container log.

### ✨ Highlights
- Forgot your password? Reset it from the sign-in page; no reinstall or file editing needed.

### ➕ Added
- **Password reset.** The sign-in page links to **Forgot password?**. *Send a reset code to the container log* writes a one-time code only to the container log (Unraid: Docker → Preludarr → Logs); enter it with a new password of 16 or more characters. The code works once for 15 minutes, requests and wrong codes are rate-limited, your username stays the same, and every signed-in browser is signed out.

### 🔧 Fixed
- **Setup and reset codes with unusual characters.** A code pasted with an invisible or non-ASCII character is now rejected with a clear message instead of causing an error.

## [1.14.2] — 2026-11-04

This release lets you turn background poster processing on or off from inside Preludarr and explains why queued posters are waiting when it is off.

### ✨ Highlights
- Switch background poster processing on or off from Poster recovery, with no restart.
- Preludarr now tells you when queued posters are waiting because background processing is off.

### ➕ Added
- **Background poster switch.** Activity → Poster recovery shows whether background poster processing is on and where that setting comes from, with a button to change it. The saved choice applies immediately, survives restarts and overrides the `POSTER_BACKGROUND_ENABLED` Docker value. Processing still fetches at most one poster every 180 seconds and 20 per hour, never replaces existing posters and never installs theme music.

### 🔧 Fixed
- **Posters waiting with no explanation.** When background processing was off, queued posters were never fetched and nothing said why. Bulk poster review now warns before queuing work that will not run and points to the switch. Poster recovery says that queued posters wait until processing is on.

### ⚠️ Upgrade notes
- If your container sets `POSTER_BACKGROUND_ENABLED=false`, queued posters stay waiting. Turn processing on under Activity → Poster recovery; the Docker value no longer needs changing.

## [1.14.1] — 2026-11-02

This release makes it easier to enable YouTube links and custom audio uploads, with clear guidance when manual installs are off.

### ✨ Highlights
- Turn manual installs on or off in Settings without restarting Preludarr.
- Disabled tools explain how to enable them before you try to download or upload audio.

### ➕ Added
- **Manual-install setting.** Enable or disable YouTube links and custom audio uploads from YouTube’s Configure panel under Settings → Download Clients. The saved choice applies immediately and overrides the Docker default; review and confirmation remain required.

### 🔧 Fixed
- **Disabled manual installs.** The Theme Browser shows setup guidance and a settings link instead of upload and YouTube download forms when manual installs are off.

## [1.14.0] — 2026-11-02

This release simplifies poster setup, fixes slow Radarr connection checks and improves theme readability.

### ✨ Highlights
- New installs automatically process missing posters after folders and a provider key are configured.
- Radarr connection checks allow more time for slow root-folder responses.
- Clearer text across appearance themes and more useful troubleshooting logs.

### ➕ Added
- **Automatic posters for new installs.** Missing library posters enter the existing background queue once roots are scanned and a TMDB or TVDB key is available. Processing respects pause controls, retry cooldowns and rate limits, retains cached posters and does not install theme music.
- **Trace logging.** Settings → General → Logging includes Trace, which adds HTTP method, response status and elapsed time to the log without including URLs, headers or request bodies in the new timing entries. The setting applies immediately and survives restarts.

### 🔄 Changed
- **Unraid installation instructions.** Community Applications installation is now the primary path, with manual template installation retained as an alternative.
- **Background poster defaults.** The Unraid template uses `auto`: enabled for new installs and unchanged for existing installs. Explicit `true` and `false` choices still take priority.

### 🔧 Fixed
- **Poster retry feedback.** Missing or linked folders now produce a clear explanation instead of a generic HTTP 400 message. Retry still rejects unavailable paths without creating replacement folders or consuming the retry quota.
- **Theme readability.** Poster confirmation and picker buttons, Library view controls, Settings buttons and links retain readable text across appearance themes, including light and OLED modes. Live preview text follows the preview palette instead of inheriting conflicting colors from the saved theme.
- **Slow Radarr root-folder checks.** The root-folder request now allows 30 seconds instead of 12, so a measured 15-second response can complete without reporting a connection failure. The status check retains its shorter timeout.
- **Direct Sonarr/Radarr connections.** Connection requests no longer inherit outbound proxy settings. Timeout guidance now explains that the server must be reachable from the Preludarr container.
- **Poster recovery status.** The dashboard reports when background processing is off instead of showing it as running.

Docker image: `ghcr.io/shedman214/preludarr:1.14.0` (also `:1.14`, `:latest` and `:beta`) · Unraid: update when it shows "update ready" · [Full changelog](https://github.com/shedman214/preludarr/compare/v1.13.0...v1.14.0)

## [1.13.0] — 2026-11-02

This release adds Language & Region settings and updates the YouTube downloader.

### ✨ Highlights
- Seven additional interface languages.
- A compact Language & Region settings tab with an easy way back to English.
- Updated YouTube downloader.

### ➕ Added
- **Interface languages.** Spanish, French, German, Portuguese (Brazil), Japanese, Simplified Chinese and Arabic for navigation and common controls. Untranslated text falls back to English.
- **Arabic layout.** Right-to-left navigation and forms.
- **Date and time preferences.** Short and long date formats, 12/24-hour time, display time zones and Today/Yesterday labels.
- **English recovery.** “Switch back to English” stays beside the language dropdown and preserves your date/time preferences.

### 🔄 Changed
- **Displayed dates.** Activity, backups and other supported displays follow your preferences. Stored timestamps and scheduled jobs remain unchanged.
- **YouTube downloader.** Updated yt-dlp from 2026.8.19 to 2026.10.26. Dependencies remain pinned and verified against published file hashes.

### 🔧 Fixed
- **Stable-release documentation.** The feature list, limitations and security support policy now correctly describe Preludarr as stable.
- **Dependency maintenance.** Fixed the dependency lock generator’s line continuations so it produces a valid requirements file.

## [1.12.3] — 2026-11-01
- Theme Browser candidates now link directly to their AnimeThemes anime page for visual verification, including manual and low-confidence suggestions. Opening the link never remembers a match or installs a theme.

## [1.12.2] — 2026-11-01
- **Activity on the Dashboard.** The latest events now also show on the Dashboard, with the same search and event filter as System → Activity (which stays as it is) and a *Show 10 / 25 / 50 / 100 / 250 per page* choice that is remembered.
- **Library remembers your filters.** A new install starts at *All statuses* / *All posters*. When you pick a Theme status or Poster status and press Search, the Library keeps them until you change them again (or press Clear). Links that open the Library with a filter for one view, such as the sidebar's *Missing Themes*, don't change what is remembered.

## [1.12.1] — 2026-10-31
- **Sonarr/Radarr on Windows:** path mappings accept Windows paths such as `G:\ => /mnt/media`, `G:\TV => /media/tv_shows` or `\\server\share => /media/tv_shows`. They match the way Windows does (upper or lower case, `\` or `/`), and the longest mapping wins. Suggested mappings work for Windows paths too. ([#1](https://github.com/shedman214/preludarr/issues/1))

## [1.12.0] — 2026-10-31 (first stable release)
- **Stable.** The same app as 1.12.0-beta.1, now published as `latest` (and `1.12`, `1.12.0`). The `beta` tag also moves to each stable release, so it is never older than `latest`.
- **Unraid:** the template lives in `templates/my-preludarr.xml`, uses `latest`, and offers `beta` as a second version in Community Applications.
- **Release check:** the publish workflow reads the image's platforms reliably (it reported amd64 missing on beta.1 although the image was fine).

## [1.12.0-beta.1] — 2026-10-31 (first public beta)
- **MainThemeSoundtracks first.** YouTube search for shows, movies and collections first looks for an exact title on the MainThemeSoundtracks channel (official main themes; the channel list is read about once a week and uses none of your daily searches). Only if it isn't there does Preludarr search all of YouTube; a *Search all of YouTube* button is there when you want other versions.
- **Use this on title pages.** A YouTube search result on a show or movie page has *Use this*, which fills in the YouTube box; you review and install, as in Collections.
- **Preview on the page.** Collections' YouTube results play in a small player on the page instead of opening YouTube. *Use this* now fills the YouTube link box; you confirm and install, as on movie pages.
- **Searches kept for you.** Background YouTube search uses at most three quarters of the daily allowance; the last quarter (20 of 80) is kept for the searches you start yourself.
- **Fresh-install fixes.** Installing an AnimeThemes theme from the Theme Browser no longer needs manual installs turned on (that setting is only for your own uploads and YouTube links). A new install's dashboard shows *Getting started*. The setup and sign-in pages fit phone screens, scrollbars are dark, and the folder picker no longer shows empty system folders.
- **Unraid template uses the `beta` tag** during the beta (the plain name means `latest`, which only stable releases get).
- **Safer downloads.** Poster and AnimeThemes audio downloads only follow redirects to the same approved HTTPS sites.
- **Up-to-date package list.** docker/THIRD_PARTY_PACKAGES.txt is regenerated from the image (`tools/third_party_list.sh`).
- **New name: Preludarr.** Splicarr is renamed before its first public release, because a similar name is already used by a music app. Your settings, data, backups and Docker settings (`THEMEARR_*`, `SPLICARR_*`, and the new `PRELUDARR_*`) all keep working. A saved default name of "Splicarr" or "Themearr" shows as Preludarr; custom names are kept.
- **New logo** with the Preludarr wordmark; the emblem is unchanged.
- **Update available notice** (System → Releases): checks the project's GitHub releases once a day, never installs anything, and can be turned off.
- **Licence:** GPL-3.0-or-later, with a NOTICE file and a list of third-party packages.
- **First-run setup:** a new install asks you to create your account, using a one-time code printed in the container log.
- **Addresses:** any private or local IP address works without extra settings; host names can be allowed in Settings.
- **Restore on restart:** restoring a backup works on any Docker host. Confirm the restore on Backup & Restore, then restart the container. Preludarr saves a safety copy of your current data first, restores the database and **all** settings in the backup, checks them, and puts your previous data back automatically if anything fails. The result is shown on Backup & Restore.
- **System → Releases:** shows what's new and how to update or go back.
- **About** (System → Overview): licence and data-source credits.
- **New installs** start without root folders; add them in Settings. Library volumes mounted at `/media` can be browsed by default.
- **Docker image** for Intel/AMD and ARM: `ghcr.io/shedman214/preludarr`, with a health check. Install guide for Docker Compose, `docker run` and Unraid, and an Unraid template.
- **Runs as a normal user:** set `PUID`/`PGID` to the owner of your media (Unraid: 99/100). On first start Preludarr gives its `/config` folder to that user; media folders are never changed. Themes it installs get that owner.
- **Tidier project:** all app code now lives in one `preludarr/` folder, with clear module names. Settings files, the database and backups keep their names, so nothing changes for existing installs.

- **API key read-only by default** on new installs: starting scans must be allowed under Settings → General. Existing installs keep what they had (the key may start scans), saved once so it shows in Settings.
- **Sturdier web server:** limits on slow and oversized requests and on connections at once (overall and per client).
- **Icons:** 🍜 Anime and 🍥 Anime Movies.
- **Security policy** (private reporting), contribution guide, bug-report form, and automated checks for secrets, vulnerable packages, the container image and risky code.
- **Image tags:** betas are published as `beta` and their exact version; `latest` is for stable releases only.

- **Collections:** a theme song for each movie collection. Plex: uploaded to the collection (and removable). Jellyfin and Emby: experimental, written into the collection's folder. Each collection shows which Plex library it is in, with a library filter.
- **Sign in with Plex** (Settings → Connect → Plex): sign in with your Plex account and pick your server; no token copying. Several Plex servers can be connected, with one main server.
- **Jellyfin Quick Connect** (Settings → Connect → Jellyfin): approve a code in Jellyfin instead of creating an API key.
- **Sign in to Emby** (Settings → Connect → Emby): username and password once; the password is not saved.
- **Collection artwork** from Plex, Jellyfin or Emby on the Collections page.
- **Collections, other sources:** a YouTube link, your own audio file, or Smart YouTube search suggestions (preview first, you choose) instead of a movie's theme.
- **Collections search:** filter as you type, or search every folder by collection or movie name. Live install progress in each row, and a Current theme player.
- **Collections tabs:** one tab per movie root folder, like the Library; collections from libraries that are not root folders (e.g. 4K) are under "Other libraries". A Refresh only re-reads collections that changed.

- **Replaced themes are kept:** when you replace a theme, the previous theme.mp3 goes to the recycle bin first; Undo puts it back.
- **Quieter log:** AniList "no poster match" answers are no longer logged as errors.
- **Appearance** (Settings → Appearance): Dark / Light / Auto, OLED mode, six accent colours and eight immersive themes, with a live preview; text stays readable in every theme.

## [1.11.9]
- **Library:** one tab per root folder, named by the folder's display name (for example "Kids TV"). The dashboard has a card per folder.

## [1.11.8]
- **Installs:** Shows and Movies installs show live progress (download, convert, validate, install).
- **Installs:** a read-only folder is detected before anything is downloaded.

## [1.11.7]
- **Installed app:** a Back button appears in the installed app (Edge, Chrome, iPhone).

## [1.11.6]
- **Branding:** new Splicarr emblem for the browser tab, installed app and home-screen icons.

## [1.11.5]
- **YouTube:** YouTube downloads work again. The image now includes Deno and the yt-dlp challenge solver.
- **Installs:** read-only folders are explained before you press Install.

## [1.11.4]
- **Installed app:** Edge and Chrome show back and reload buttons.

## [1.11.3]
- **YouTube search:** a **Test API key** button.
- **Moving folders:** when saved data is moved between folders, the original dates, posters and ids are kept.

## [1.11.2]
- **Root folders:** adding and removing root folders never waits for a scan.
- **Root folders:** Edit → Folder moves a root folder together with all its saved data.
- **Root folders:** a **Reconnect** offer appears for data left under an old location.

## [1.11.1]
- **Phones:** posters start at Small size.
- **Activity:** titles in Activity open the Theme Browser.
- **YouTube:** a cookies.txt upload accepts any `.txt` file name and is tested automatically.
- **YouTube search:** a step-by-step API key guide.
- **Root folders:** a folder that is already used through another path is refused.

## [1.11.0]
- **Shows and Movies:** four root-folder types: Anime TV, Anime Movies, Shows, Movies.
- **Sources:** Shows use Plex TV Themes and ThemerrDB; Movies use ThemerrDB (by TMDB or IMDb id).
- **YouTube search:** optional, preview only. It needs your own API key and cookies.txt, and stays within a daily quota.
- **Library and dashboard:** Library tabs, and per-type statistics on the dashboard.

## [1.10.0]
- **Rebrand:** Themearr is now **Splicarr**, with a new logo, icons and wording. Settings, data and backups are unchanged.

## [1.9.14]
- **Clearer status:** a clearer status line, and honest connection labels.
- **API security:** the API key is accepted only in a header; added key scope and request limits; backup downloads ask for your password.
- **Posters:** poster matching by Sonarr/Radarr id.
- **Rate limits:** per-source rate limits.

## [1.9.13]
- Automatic backups with an interval and retention. Manual backups are never deleted automatically.

## [1.9.12]
- Polling stops when you are signed out.
- Clearer wording for the scope of bulk actions.
- A menu drawer on tablets and phones.

## [1.9.11]
- "Why this match" on title pages.
- **Try again** for theme lookups.
- Poster search results ranked by quality.

## [1.9.10]
- **Sonarr/Radarr:** mappings are previewed before saving.
- Clearer "Unmatched" and "not scanned" wording.
- crontab.guru help for schedules.

## [1.9.9]
- Polish across the title pages, players, Theme Management, the System overview and Settings.

## [1.9.8]
- Settings and System redesigned with tabs, timezones and a wide-screen layout.
- Host settings, API key and trusted proxies.

## [1.9.6]
- Remote access: a public HTTPS address for a tunnel or reverse proxy.
- Activity as a System tab.

## [1.9.5]
- Library Health as a System tab.
- Recycle-bin settings.

## [1.9.4]
- Review extra theme files and keep one.
- A theme recycle bin with undo and a retention period.

## [1.9.3]
- Library Health and the Path Validator.
- Checks before installing.

## [1.9.2]
- Clear connection errors for Sonarr, Radarr, Plex and Jellyfin.
- One-click suggested mappings.

## [1.9.1]
- Sonarr-style permissions (owner, group, fix existing theme.mp3).
- Theme-source logos.

## [1.9.0]
- Bulk Theme Queue, secondary sources, Sonarr and Radarr, permissions, Download Clients.

## Earlier (1.5 – 1.7)
- Automatic themes, "Recently added", root folders.
- AniDB identification and AnimeThemes reliability.
- Manual posters and the Theme Browser.
- Restore from backup.
