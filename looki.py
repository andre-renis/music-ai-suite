#!/home/andre/repositories/import_music/.venv/bin/python
import argparse
import csv
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from mutagen.easyid3 import EasyID3
from mutagen.id3 import ID3, SYLT, TRCK, TCON, TIT2, TPE1, TALB, TDRC, APIC, USLT
import yt_dlp

#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
CSV to MP3 Playlist Downloader & ID3 Tagger
============================================

Ein automatisiertes Tool zum Herunterladen von YouTube-Playlists als MP3s
mit vollständiger ID3-Tagging-Integration. Perfekt für die Organisation
von Musiksammlungen nach Künstler/Album-Struktur.

Features:
---------
- 📥 CSV-gesteuerter Batch-Download von YouTube-Playlists
- 🏗️ Automatische Ordnerstruktur: Music/Künstler/Album/
- 🏷️ Vollständiges ID3-Tagging (Titel, Künstler, Album, Jahr, Genre, Tracknummer)
- 🎤 Automatische LRC-Lyrics-Suche und Einbettung in MP3 (USLT / SYLT)
- 🖼️ Automatische Thumbnail-Einbettung als Album-Cover
- ⚙️ Automatische JS-Runtime-Erkennung für yt-dlp
- 🔍 Intelligente Überspringung bereits heruntergeladener Alben
- 🧹 Automatische Bereinigung von temporären Dateien
- 📊 Fortschrittsanzeige für Downloads
"""

# =============================================================================
# CONFIGURATION
# =============================================================================

music_base_dir = "/home/andre/Musik/"
csv_file_path = "albums.csv"  # CSV file in same directory as script
DEFAULT_OLLAMA_MODEL = os.environ.get("LOOKI_OLLAMA_MODEL", "llama3.2:3b")
DEFAULT_GEMINI_MODEL = os.environ.get("LOOKI_GEMINI_MODEL", "gemini-4-hydrogen")
GEMINI_FALLBACK_MODEL = "gemini-3.6-flash"
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")


def load_youtube_api_key(env=None, default_path=None):
    """Load the YouTube API key from the environment or a private local file."""
    settings = os.environ if env is None else env
    environment_key = settings.get("YOUTUBE_API_KEY", "").strip()
    if environment_key:
        return environment_key

    default_key_path = default_path or os.path.expanduser(
        "~/.config/looki/youtube_api_key"
    )
    key_path = os.path.expanduser(
        settings.get("YOUTUBE_API_KEY_FILE", default_key_path)
    )
    try:
        with open(key_path, "r", encoding="utf-8") as key_file:
            api_key = key_file.read().strip()
    except FileNotFoundError:
        if "YOUTUBE_API_KEY_FILE" in settings:
            print(
                f"⚠️  YouTube API key file not found: {key_path}",
                file=sys.stderr,
            )
        return ""
    except OSError as error:
        print(f"⚠️  Could not read YouTube API key file {key_path}: {error}", file=sys.stderr)
        return ""

    if os.name == "posix":
        try:
            permissions = stat.S_IMODE(os.stat(key_path).st_mode)
            if permissions & 0o077:
                print(
                    f"⚠️  YouTube API key file is accessible to other users: {key_path}. "
                    f"Run: chmod 600 {key_path}",
                    file=sys.stderr,
                )
        except OSError as error:
            print(
                f"⚠️  Could not check permissions on YouTube API key file "
                f"{key_path}: {error}",
                file=sys.stderr,
            )

    return api_key


YOUTUBE_API_KEY = load_youtube_api_key()

# Preferred subtitle languages for lyrics lookup (manual captions/subtitles)
# Set to None or ['.*'] to try any available manual subtitle language.
LYRIC_LANGS = ["en", "es", "de", "pt", "fr", ".*"]

# Set True if you also want fallback to auto-generated captions (can be noisy)
INCLUDE_AUTO_CAPTIONS = False

# Keep .lrc files alongside .mp3 files after embedding?
KEEP_LRC_FILES = False

# =============================================================================
# JS RUNTIME & LYRICS HELPERS
# =============================================================================

def detect_js_runtimes():
    """Detect available JS runtimes (deno / node) for yt-dlp."""
    runtimes = {}

    deno_candidates = [
        "/home/andre/.deno/bin/deno",
        shutil.which("deno"),
    ]
    for path in deno_candidates:
        if path and os.path.isfile(path) and os.access(path, os.X_OK):
            runtimes["deno"] = {"path": path}
            break

    node_path = shutil.which("node")
    if node_path:
        runtimes["node"] = {"path": node_path}

    return runtimes


def parse_lrc_content(lrc_text):
    """
    Parse LRC text into:
      - plain_lyrics: clean lyrics text (with or without timestamps)
      - synced_entries: list of (text, timestamp_ms) tuples for ID3 SYLT
    """
    timestamp_pattern = re.compile(r"\[(\d{1,2}):(\d{2})(?:[.:](\d{1,3}))?\]")
    meta_tag_pattern = re.compile(r"^\[(?:ti|ar|al|by|offset|re|ve|length):.*?\]$", re.IGNORECASE)

    synced_entries = []
    plain_lines = []

    for raw_line in lrc_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if meta_tag_pattern.match(line):
            continue

        matches = list(timestamp_pattern.finditer(line))
        text_only = timestamp_pattern.sub("", line).strip()

        if matches:
            for m in matches:
                minutes = int(m.group(1))
                seconds = int(m.group(2))
                frac_str = m.group(3) or "0"
                # Normalize fractional seconds to milliseconds
                ms = int(frac_str.ljust(3, "0")[:3])
                total_ms = (minutes * 60 + seconds) * 1000 + ms
                if text_only:
                    synced_entries.append((text_only, total_ms))
            if text_only:
                plain_lines.append(text_only)
        else:
            plain_lines.append(line)

    synced_entries.sort(key=lambda item: item[1])
    plain_lyrics = "\n".join(plain_lines).strip()
    return plain_lyrics, synced_entries


def find_matching_lrc(mp3_path, download_folder):
    """Find an .lrc file matching the MP3 filename stem in download_folder."""
    base_name = os.path.splitext(os.path.basename(mp3_path))[0]
    candidates = []

    for fname in os.listdir(download_folder):
        if not fname.lower().endswith(".lrc"):
            continue
        full_path = os.path.join(download_folder, fname)
        stem = os.path.splitext(fname)[0]
        if stem == base_name or stem.startswith(base_name + "."):
            candidates.append(full_path)

    return sorted(candidates)[0] if candidates else None


def cleanup_lrc_files(download_folder):
    """Remove any leftover .lrc files in download_folder."""
    for fname in os.listdir(download_folder):
        if fname.lower().endswith(".lrc"):
            try:
                os.remove(os.path.join(download_folder, fname))
            except OSError:
                pass


# =============================================================================
# CORE FUNCTIONS
# =============================================================================

def requested_album_count(query):
    """Return an explicit or singular requested result count, if present."""
    count_patterns = (
        r"\b(?:top|best|first|last)\s*[-:]?\s*(\d+)\b",
        r"\b(\d+)\s+(?:top|best)?\s*(?:albums?|recordings?)\b",
    )
    for pattern in count_patterns:
        match = re.search(pattern, query, re.IGNORECASE)
        if match:
            return int(match.group(1))

    if re.search(
        r"\b(?:best|top|favorite|favourite)\s+(?:recording|album)\b",
        query,
        re.IGNORECASE,
    ):
        return 1
    if re.search(r"\bone\s+(?:album|recording)\b", query, re.IGNORECASE):
        return 1
    return None


def request_album_suggestions(query, model=DEFAULT_OLLAMA_MODEL, ollama_host=OLLAMA_HOST):
    """Ask the local Ollama model for album candidates as JSON."""
    prompt = _album_suggestion_prompt(query)
    payload = {
        "model": model,
        "stream": False,
        "format": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "artist": {"type": "string"},
                    "album_name": {"type": "string"},
                    "year": {"type": "string"},
                    "genre": {"type": "string"},
                },
                "required": ["artist", "album_name", "year", "genre"],
                "additionalProperties": False,
            },
        },
        "messages": [{"role": "user", "content": prompt}],
        "options": {"temperature": 0.2},
    }
    request = Request(
        f"{ollama_host}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )

    try:
        with urlopen(request, timeout=180) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"Ollama returned HTTP {error.code}: {detail or error.reason}"
        ) from error
    except URLError as error:
        raise RuntimeError(
            f"Could not connect to Ollama at {ollama_host}: {error.reason}. "
            "Start Ollama and confirm the host is correct."
        ) from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Ollama returned an invalid response: {error}") from error

    if not isinstance(response_data, dict):
        raise RuntimeError("Ollama returned an invalid response object.")

    try:
        content = response_data["message"]["content"]
        suggestions = json.loads(content)
    except (KeyError, TypeError, json.JSONDecodeError) as error:
        raise RuntimeError("Ollama did not return the requested JSON album list.") from error

    return _normalize_album_suggestions(query, suggestions, "Ollama")


def _album_suggestion_prompt(query, wrapped_albums=False):
    count = requested_album_count(query)
    if count is None:
        count_instruction = "Return up to 5 suggestions."
    elif wrapped_albums:
        count_instruction = f"Return no more than {count} suggestion(s)."
    else:
        count_instruction = f"Return exactly {count} suggestion(s)."
    output_format = (
        'a JSON object with an "albums" array'
        if wrapped_albums
        else "a JSON array"
    )
    accuracy_instruction = (
        "Do not invent album titles, release years, or genres; return fewer "
        "suggestions rather than guessing. Use an empty string for a year or genre "
        "when uncertain. "
        if wrapped_albums
        else "Do not invent release years or genres; use an empty string when uncertain. "
    )
    return (
        "Suggest real, commercially released music albums that match this request. "
        "For classical works or 'best recordings', choose actual recordings and include "
        "the main performer or ensemble in artist. "
        f"{accuracy_instruction}Respect the requested number of results: "
        f"{count_instruction} Return only {output_format} of objects with "
        "the keys artist, album_name, year, and genre. Do not provide URLs.\n\n"
        f"Request: {query}"
    )


def _request_gemini_interaction(payload, api_key):
    models = [payload["model"]]
    if payload["model"] != GEMINI_FALLBACK_MODEL:
        models.append(GEMINI_FALLBACK_MODEL)

    for model_index, model in enumerate(models):
        request_payload = {**payload, "model": model}
        for attempt in range(2):
            request = Request(
                "https://generativelanguage.googleapis.com/v1beta/interactions",
                data=json.dumps(request_payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": api_key,
                },
            )
            try:
                with urlopen(request, timeout=180) as response:
                    return json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                detail = error.read().decode("utf-8", errors="replace").strip()
                if error.code == 503 and attempt == 0:
                    print(
                        f"⚠️  Gemini model {model} is busy; retrying once.",
                        file=sys.stderr,
                    )
                    time.sleep(2)
                    continue
                if error.code == 503 and model_index == 0 and len(models) > 1:
                    print(
                        f"⚠️  Gemini model {model} is still busy; "
                        f"trying free fallback model {GEMINI_FALLBACK_MODEL}.",
                        file=sys.stderr,
                    )
                    break
                raise RuntimeError(
                    f"Gemini returned HTTP {error.code}: {detail or error.reason}"
                ) from error
            except URLError as error:
                raise RuntimeError(
                    f"Gemini API request failed: {error.reason}"
                ) from error
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise RuntimeError(f"Gemini returned an invalid response: {error}") from error

    raise RuntimeError(
        "Gemini's primary and fallback models are temporarily unavailable. "
        "Please try again later."
    )


def request_gemini_album_suggestions(query, model=DEFAULT_GEMINI_MODEL, api_key=None):
    """Ask the Gemini API for album candidates using structured JSON output."""
    api_key = (
        api_key
        if api_key is not None
        else os.environ.get("GEMINI_API_KEY", "")
    ).strip()
    if not api_key:
        raise RuntimeError(
            "Gemini was selected but GEMINI_API_KEY is not set. "
            "Create a key in Google AI Studio and set GEMINI_API_KEY."
        )

    album_schema = {
        "type": "object",
        "properties": {
            "artist": {"type": "string"},
            "album_name": {"type": "string"},
            "year": {"type": "string"},
            "genre": {"type": "string"},
        },
        "required": ["artist", "album_name", "year", "genre"],
        "additionalProperties": False,
    }
    response_schema = {
        "type": "object",
        "properties": {
            "albums": {
                "type": "array",
                "items": album_schema,
            },
        },
        "required": ["albums"],
        "additionalProperties": False,
    }
    prompt = _album_suggestion_prompt(query, wrapped_albums=True)
    payload = {
        "model": model,
        "input": prompt,
        "store": False,
        "response_format": {
            "type": "text",
            "mime_type": "application/json",
            "schema": response_schema,
        },
    }
    response_data = _request_gemini_interaction(payload, api_key)

    if not isinstance(response_data, dict):
        raise RuntimeError("Gemini returned an invalid response object.")

    steps = response_data.get("steps")
    if not isinstance(steps, list):
        raise RuntimeError("Gemini returned no interaction steps.")
    text_parts = []
    for step in steps:
        if not isinstance(step, dict) or step.get("type") != "model_output":
            continue
        content = step.get("content")
        if not isinstance(content, list):
            continue
        text_parts.extend(
            part["text"]
            for part in content
            if isinstance(part, dict)
            and part.get("type") == "text"
            and isinstance(part.get("text"), str)
        )
    if not text_parts:
        raise RuntimeError("Gemini returned no text for the album suggestions.")
    try:
        suggestions = json.loads("".join(text_parts))
    except json.JSONDecodeError as error:
        raise RuntimeError("Gemini did not return the requested JSON album list.") from error

    return _normalize_album_suggestions(query, suggestions, "Gemini")


def _normalize_album_suggestions(query, suggestions, provider):
    count = requested_album_count(query)

    if isinstance(suggestions, dict):
        if "artist" in suggestions and "album_name" in suggestions:
            suggestions = [suggestions]
        else:
            suggestions = suggestions.get("albums")
    if not isinstance(suggestions, list) or not suggestions:
        raise RuntimeError(f"{provider} returned no album suggestions.")

    if count is not None:
        suggestions = suggestions[:count]

    albums = []
    for index, suggestion in enumerate(suggestions, 1):
        if not isinstance(suggestion, dict):
            raise RuntimeError(
                f"{provider} album suggestion {index} is not an object."
            )

        artist = str(suggestion.get("artist") or "").strip()
        album_name = str(suggestion.get("album_name") or "").strip()
        if not artist or not album_name:
            raise RuntimeError(
                f"{provider} album suggestion {index} is missing artist or album_name."
            )

        year = str(suggestion.get("year") or "").strip()
        if not re.fullmatch(r"\d{4}", year):
            year = ""
        genre = str(suggestion.get("genre") or "").strip()
        albums.append({
            "artist": artist,
            "album_name": album_name,
            "year": year,
            "url": "",
            "genre": genre,
        })

    return albums


def _normalized_words(text):
    """Return accent-insensitive words for conservative playlist title matching."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return set(re.findall(r"[a-z0-9]+", ascii_text))


def find_youtube_playlist(artist, album_name, api_key=YOUTUBE_API_KEY):
    """Return a playlist URL only when its title strongly matches the album."""
    if not api_key:
        return ""

    params = urlencode({
        "part": "snippet",
        "type": "playlist",
        "maxResults": 5,
        "q": f"{artist} {album_name} full album",
        "key": api_key,
    })
    request = Request(
        f"https://www.googleapis.com/youtube/v3/search?{params}",
        headers={"Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=20) as response:
            search_data = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"YouTube playlist search returned HTTP {error.code}: "
            f"{detail or error.reason}"
        ) from error
    except URLError as error:
        raise RuntimeError(f"YouTube playlist search failed: {error.reason}") from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"YouTube returned an invalid search response: {error}") from error

    if not isinstance(search_data, dict):
        raise RuntimeError("YouTube returned an invalid playlist search result.")
    items = search_data.get("items", [])
    if not isinstance(items, list):
        raise RuntimeError("YouTube returned an invalid playlist search result.")

    artist_words = _normalized_words(artist)
    album_words = _normalized_words(album_name)
    candidates = []
    for item in items:
        if not isinstance(item, dict):
            continue
        item_id = item.get("id")
        snippet = item.get("snippet")
        if not isinstance(item_id, dict) or not isinstance(snippet, dict):
            continue
        playlist_id = item_id.get("playlistId")
        title = snippet.get("title", "")
        if not playlist_id or not title:
            continue

        title_words = _normalized_words(title)
        album_match = len(album_words & title_words) / max(len(album_words), 1)
        artist_match = len(artist_words & title_words) / max(len(artist_words), 1)
        if album_match >= 0.8 and artist_match >= 0.5:
            score = album_match * 0.75 + artist_match * 0.25
            candidates.append((
                score,
                f"https://www.youtube.com/playlist?list={playlist_id}",
                title,
            ))

    candidates.sort(key=lambda candidate: candidate[0], reverse=True)
    if not candidates:
        return ""

    print(f"   Playlist match: {candidates[0][2]}")
    return candidates[0][1]


def generate_album_csv(
    query,
    output_path,
    model=DEFAULT_OLLAMA_MODEL,
    provider="ollama",
    gemini_model=DEFAULT_GEMINI_MODEL,
):
    """Generate a reviewable albums CSV without overwriting the download list by default."""
    if provider == "ollama":
        albums = request_album_suggestions(query, model=model)
    elif provider == "gemini":
        albums = request_gemini_album_suggestions(query, model=gemini_model)
    else:
        raise ValueError(f"Unsupported album suggestion provider: {provider}")
    for album in albums:
        album["url"] = ""

    if YOUTUBE_API_KEY:
        for album in albums:
            try:
                album["url"] = find_youtube_playlist(
                    album["artist"], album["album_name"]
                )
            except RuntimeError as error:
                print(
                    f"⚠️  Playlist lookup failed for "
                    f"{album['artist']} - {album['album_name']}: {error}"
                )
    else:
        print("ℹ️  YOUTUBE_API_KEY is not set; playlist URL fields will be blank.")

    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["artist", "album_name", "year", "url", "genre"],
        )
        writer.writeheader()
        writer.writerows(albums)

    print(f"✅ Wrote {len(albums)} album suggestions to {output_path}")
    print("   Review the suggestions and playlist URLs before downloading.")


def create_album_directory(artist, album_name):
    """Create directory structure: Music/ArtistName/AlbumName"""
    artist_dir = os.path.join(music_base_dir, artist)
    album_dir = os.path.join(artist_dir, album_name)

    os.makedirs(album_dir, exist_ok=True)

    mp3_files = [f for f in os.listdir(album_dir) if f.lower().endswith(".mp3")]
    if mp3_files:
        print(f"⏭️  Skipping {artist} - {album_name}: Already downloaded ({len(mp3_files)} tracks)")
        return album_dir, True

    for filename in os.listdir(album_dir):
        if filename.lower().endswith((".part", ".webp", ".temp", ".jpg", ".jpeg", ".png", ".lrc", ".vtt", ".srt")):
            try:
                os.remove(os.path.join(album_dir, filename))
            except OSError:
                pass

    return album_dir, False


def add_id3_tags(mp3_path, artist, album, year, genre, track_num, total_tracks, thumbnail_path=None, lrc_path=None):
    """Add comprehensive ID3 tags (including cover art and optional LRC lyrics) to MP3 file."""
    try:
        try:
            audio = EasyID3(mp3_path)
        except Exception:
            audio = EasyID3()
            audio.save(mp3_path)
            audio = EasyID3(mp3_path)

        title = os.path.basename(mp3_path)[:-4]
        audio["artist"] = artist
        audio["album"] = album
        audio["title"] = title
        audio["date"] = str(year)
        audio["genre"] = genre
        audio["tracknumber"] = f"{track_num}/{total_tracks}"
        audio.save()

        audio_id3 = ID3(mp3_path)
        audio_id3["TRCK"] = TRCK(encoding=3, text=f"{track_num}/{total_tracks}")
        audio_id3["TCON"] = TCON(encoding=3, text=genre)
        audio_id3["TIT2"] = TIT2(encoding=3, text=title)
        audio_id3["TPE1"] = TPE1(encoding=3, text=artist)
        audio_id3["TALB"] = TALB(encoding=3, text=album)
        audio_id3["TDRC"] = TDRC(encoding=3, text=str(year))

        if thumbnail_path and os.path.exists(thumbnail_path):
            with open(thumbnail_path, "rb") as img_file:
                img_data = img_file.read()
            audio_id3["APIC"] = APIC(
                encoding=3,
                mime="image/jpeg",
                type=3,
                desc="Cover",
                data=img_data,
            )

        has_lyrics = False
        if lrc_path and os.path.exists(lrc_path):
            with open(lrc_path, "r", encoding="utf-8", errors="replace") as f:
                lrc_content = f.read()

            plain_lyrics, synced_entries = parse_lrc_content(lrc_content)
            if plain_lyrics:
                # Remove existing USLT frames before adding
                for key in [k for k in audio_id3.keys() if k.startswith("USLT")]:
                    del audio_id3[key]
                audio_id3["USLT"] = USLT(
                    encoding=3,
                    lang="eng",
                    desc="",
                    text=plain_lyrics,
                )
                has_lyrics = True

            if synced_entries:
                for key in [k for k in audio_id3.keys() if k.startswith("SYLT")]:
                    del audio_id3[key]
                audio_id3["SYLT"] = SYLT(
                    encoding=3,
                    lang="eng",
                    format=2,  # Line-based timestamps
                    type=1,    # Lyrics
                    desc="",
                    text=synced_entries,
                )
                has_lyrics = True

        audio_id3.save()
        return True, has_lyrics
    except Exception as e:
        print(f"⚠️  Warning: Could not add ID3 tags to {mp3_path}: {e}")
        return False, False


def find_thumbnail(download_folder):
    """Find thumbnail image in download folder."""
    for ext in [".jpg", ".jpeg", ".png", ".webp"]:
        for file in os.listdir(download_folder):
            if file.lower().endswith(ext) and "thumbnail" not in file.lower():
                return os.path.join(download_folder, file)
    return None


def download_playlist(url, download_folder, artist, album_name, year, genre, js_runtimes):
    """Download YouTube playlist, convert to MP3, fetch LRC lyrics if available, and tag."""
    if not url or not url.startswith("http"):
        print(f"❌ Invalid URL for {artist} - {album_name}: {url}")
        return

    print(f"⬇️ Downloading: {artist} - {album_name}")
    print(f"   URL: {url}")

    postprocessors = [
        {
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        },
        {
            "key": "FFmpegSubtitlesConvertor",
            "format": "lrc",
        },
        {
            "key": "EmbedThumbnail",
        },
    ]

    ydl_opts = {
        "ignoreerrors": True,
        "continue": True,
        "format": "bestaudio/best",
        "writethumbnail": True,
        "embedthumbnail": True,
        "writesubtitles": True,
        "writeautomaticsub": INCLUDE_AUTO_CAPTIONS,
        "subtitlesformat": "lrc/best",
        "outtmpl": os.path.join(download_folder, "%(playlist_index)03d - %(title)s.%(ext)s"),
        "postprocessors": postprocessors,
        "extractaudio": False,
        "quiet": False,
        "no_warnings": False,
        "progress_hooks": [download_progress_hook],
    }

    if LYRIC_LANGS:
        ydl_opts["subtitleslangs"] = LYRIC_LANGS

    if js_runtimes:
        ydl_opts["js_runtimes"] = js_runtimes

    try:
        if COOKIE_OPTIONS:
            ydl_opts.update(COOKIE_OPTIONS)
    except NameError:
        pass

    info_opts = {"quiet": True, "extract_flat": True}
    if js_runtimes:
        info_opts["js_runtimes"] = js_runtimes

    try:
        with yt_dlp.YoutubeDL(info_opts) as ydl:
            playlist_info = ydl.extract_info(url, download=False)
            if playlist_info and "entries" in playlist_info:
                total_tracks = len(playlist_info["entries"])
                print(f"   Found {total_tracks} tracks in playlist")
            else:
                total_tracks = 1
                print("   Single track detected")

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        print(f"✅ Successfully downloaded: {artist} - {album_name}")

        thumbnail_path = find_thumbnail(download_folder)
        mp3_files = sorted([f for f in os.listdir(download_folder) if f.lower().endswith(".mp3")])

        print(f"   Adding ID3 tags to {len(mp3_files)} tracks...")
        lyrics_count = 0
        for idx, mp3_file in enumerate(mp3_files, 1):
            mp3_path = os.path.join(download_folder, mp3_file)
            lrc_path = find_matching_lrc(mp3_path, download_folder)

            success, has_lyrics = add_id3_tags(
                mp3_path=mp3_path,
                artist=artist,
                album=album_name,
                year=year,
                genre=genre,
                track_num=idx,
                total_tracks=len(mp3_files),
                thumbnail_path=thumbnail_path,
                lrc_path=lrc_path,
            )
            if has_lyrics:
                lyrics_count += 1

            if success:
                lyric_badge = " + LRC lyrics" if has_lyrics else ""
                print(f"   ✅ Tagged track {idx}/{len(mp3_files)}: {mp3_file}{lyric_badge}")
            else:
                print(f"   ⚠️  Failed to tag track {idx}: {mp3_file}")

        if thumbnail_path:
            try:
                os.remove(thumbnail_path)
                print("   🧹 Cleaned up thumbnail file")
            except OSError:
                pass

        if not KEEP_LRC_FILES:
            cleanup_lrc_files(download_folder)

        print(f"   Total: {len(mp3_files)} tracks processed ({lyrics_count} with embedded lyrics)")

    except Exception as e:
        msg = str(e)
        print(f"❌ Error downloading {artist} - {album_name}: {msg}")
        if "HTTP Error 403" in msg or "403" in msg:
            print("⚠️  HTTP 403 Forbidden — try using your browser cookies to authenticate.")


def download_progress_hook(d):
    """Progress hook for yt-dlp"""
    if d["status"] == "downloading":
        percent = d.get("_percent_str", "0%")
        speed = d.get("_speed_str", "N/A")
        print(f"   Downloading: {percent} at {speed}", end="\r")
    elif d["status"] == "finished":
        print("\n   Converting to MP3...")


def process_csv(csv_file, js_runtimes):
    """Process the CSV file and download all albums"""
    if not os.path.exists(csv_file):
        print(f"❌ CSV file not found: {csv_file}")
        print(f"   Create a file named '{csv_file}' with columns: artist,album_name,year,url,genre")
        return

    print(f"📖 Reading CSV file: {csv_file}")

    with open(csv_file, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        required_columns = ["artist", "album_name", "year", "url", "genre"]
        if not reader.fieldnames or not all(col in reader.fieldnames for col in required_columns):
            print(f"❌ CSV must contain these columns: {', '.join(required_columns)}")
            return
        albums = list(reader)

    print(f"🎵 Found {len(albums)} albums to process")

    for i, album in enumerate(albums, 1):
        artist = album["artist"].strip()
        album_name = album["album_name"].strip()
        year = album["year"].strip()
        url = album["url"].strip()
        genre = album["genre"].strip()

        print(f"\n{'='*60}")
        print(f"Album {i}/{len(albums)}: {artist} - {album_name}")
        print(f"{'='*60}")

        album_dir, already_exists = create_album_directory(artist, album_name)
        if not already_exists:
            download_playlist(url, album_dir, artist, album_name, year, genre, js_runtimes)


def fill_missing_playlist_urls(csv_path=csv_file_path):
    """Fill blank playlist URLs in the CSV without starting any downloads."""
    if not os.path.isfile(csv_path):
        raise RuntimeError(f"CSV file not found: {csv_path}")

    with open(csv_path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        required_columns = ["artist", "album_name", "year", "url", "genre"]
        if not reader.fieldnames or not all(
            column in reader.fieldnames for column in required_columns
        ):
            raise RuntimeError(
                f"CSV must contain these columns: {', '.join(required_columns)}"
            )
        fieldnames = reader.fieldnames
        albums = list(reader)

    if any(None in album for album in albums):
        raise RuntimeError("CSV contains rows with more values than header columns.")

    pending = [
        (row_number, album)
        for row_number, album in enumerate(albums, start=2)
        if not (album.get("url") or "").strip()
    ]
    if not pending:
        print(f"ℹ️  No missing playlist URLs in {csv_path}; file unchanged.")
        return 0
    if not YOUTUBE_API_KEY:
        raise RuntimeError(
            "YOUTUBE_API_KEY is not set; cannot search for missing playlist URLs."
        )

    lookup_cache = {}
    updated = 0
    for row_number, album in pending:
        artist = (album.get("artist") or "").strip()
        album_name = (album.get("album_name") or "").strip()
        if not artist or not album_name:
            raise RuntimeError(
                f"CSV row {row_number} is missing artist or album_name; "
                "file was not changed."
            )

        lookup_key = (artist.casefold(), album_name.casefold())
        if lookup_key not in lookup_cache:
            try:
                lookup_cache[lookup_key] = find_youtube_playlist(artist, album_name)
            except RuntimeError as error:
                raise RuntimeError(
                    f"Playlist lookup failed for {artist} - {album_name}; "
                    f"{csv_path} was not changed: {error}"
                ) from error

        playlist_url = lookup_cache[lookup_key]
        if playlist_url:
            album["url"] = playlist_url
            updated += 1
        else:
            print(
                f"⚠️  No confident playlist match for {artist} - {album_name}; "
                "URL left blank."
            )

    if not updated:
        print(f"ℹ️  No matching playlist URLs found; {csv_path} was not changed.")
        return 0

    absolute_path = os.path.abspath(csv_path)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            newline="",
            encoding="utf-8",
            dir=os.path.dirname(absolute_path),
            delete=False,
        ) as file:
            temporary_path = file.name
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(albums)
        os.chmod(temporary_path, stat.S_IMODE(os.stat(absolute_path).st_mode))
        os.replace(temporary_path, absolute_path)
    except (OSError, csv.Error) as error:
        raise RuntimeError(f"Could not update {csv_path}: {error}") from error
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.remove(temporary_path)

    print(f"✅ Added {updated} playlist URL(s) to {csv_path}.")
    return updated


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="Generate album CSVs or download albums.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--generate",
        metavar="REQUEST",
        help='generate a reviewable CSV, e.g. "Top 3 albums from Doja Cat"',
    )
    modes.add_argument(
        "--fill-missing-urls",
        action="store_true",
        help="fill blank playlist URLs in albums.csv, then exit without downloading",
    )
    parser.add_argument(
        "--output",
        default="albums_generated.csv",
        help="output CSV for --generate (default: albums_generated.csv)",
    )
    parser.add_argument(
        "--ollama-model",
        default=DEFAULT_OLLAMA_MODEL,
        help=f"Ollama model to use (default: {DEFAULT_OLLAMA_MODEL})",
    )
    parser.add_argument(
        "--provider",
        choices=("ollama", "gemini"),
        default="ollama",
        help="album suggestion provider (default: ollama)",
    )
    parser.add_argument(
        "--gemini-model",
        default=DEFAULT_GEMINI_MODEL,
        help=f"Gemini model to use (default: {DEFAULT_GEMINI_MODEL})",
    )
    args = parser.parse_args()

    if args.fill_missing_urls:
        try:
            fill_missing_playlist_urls(csv_file_path)
        except RuntimeError as error:
            parser.exit(1, f"❌ {error}\n")
        return

    if args.generate is not None:
        if not args.generate.strip():
            parser.error("--generate requires a non-empty request.")
        try:
            generate_album_csv(
                args.generate.strip(),
                os.path.expanduser(args.output),
                model=args.ollama_model,
                provider=args.provider,
                gemini_model=args.gemini_model,
            )
        except RuntimeError as error:
            parser.exit(1, f"❌ {error}\n")
        return

    print("🎵 Simple Music Downloader")
    print("=" * 40)

    global COOKIE_OPTIONS
    COOKIE_OPTIONS = {}

    for pkg in ("mutagen", "yt_dlp"):
        try:
            __import__(pkg)
            print(f"✅ {pkg} is available")
        except ImportError:
            print(f"❌ {pkg} is not installed. Installing...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])
            print(f"✅ {pkg} installed")

    js_runtimes = detect_js_runtimes()
    if js_runtimes:
        print(f"✅ JS runtimes detected: {', '.join(js_runtimes.keys())}")
    else:
        print("⚠️  No Deno or Node JS runtime found. Install Deno or Node + 'yt-dlp[default]' to avoid YouTube JS runtime warnings.")

    process_csv(csv_file_path, js_runtimes)

    print("\n" + "=" * 40)
    print("✅ All downloads completed!")
    print(f"🎶 Music saved to: {music_base_dir}")


if __name__ == "__main__":
    main()