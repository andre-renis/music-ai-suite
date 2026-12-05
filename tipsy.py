#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
TIPSY.PY - Transcription & Lyrics Lookup/Translation Tool
=========================================================
Robuste Lyrics-Beschaffung, Transkription und Übersetzung von Audio/Video
mit mehrsprachiger Unterstützung.
Prüft bei Audio-Dateien zuerst Online-Datenbanken (LRCLIB / MusicBrainz)
auf vorhandene (synchronisierte) Lyrics, bevor lokal per Whisper transkribiert wird.

🎯 Hauptfunktionen:
------------------
• 🌐 Online-Lyrics-Vorstufe (LRCLIB + MusicBrainz-Normalisierung) vor Whisper
• 🎤 Intelligente Spracherkennung durch mehrfaches Sampling der Audiodatei
• 🌍 Per-Segment Spracherkennung für bilinguale Inhalte
• 🔄 Automatische Übersetzung in Zielsprache (default: keine, z. B. 'en' oder 'de')
• 📝 Mehrere Output-Formate: SRT (Untertitel), LRC (Lyrics), TXT (Transkript)
• 🏷️ Embedding mehrsprachiger Lyrics direkt in MP3-ID3-Tags (USLT)
• 🎬 Video-Support: Automatische Audio-Extraktion mit ffmpeg 
• 📁 Batch-Verarbeitung ganzer Verzeichnisse

📦 Installation:
---------------
pip install openai-whisper deep-translator mutagen langdetect requests

# Optional für MusicBrainz-Metadaten-Normalisierung:
pip install musicbrainzngs

USAGE:
---------------
# Einzelne Datei (Audio oder Video)
python tipsy.py konzert.mp4 de           # Übersetzung ins Deutsche
python tipsy.py song.mp3 en medium       # Mit medium Modell (falls Online-Lookup leer)
python tipsy.py song.mp3                 # Online-Lyrics / Whisper ohne Übersetzung

# Ganze Verzeichnisse verarbeiten
python tipsy.py /pfad/zum/musikordner/ es

# Whisper erzwingen (Online-Lyrics-Lookup überspringen):
python tipsy.py song.mp3 en medium --force-whisper

Dedicated to Nicki Nicole Music🎤
Porque tus letras merecen ser entendidas en todos los idiomas.
¡Viva la música sin fronteras! 🌎

👨‍💻 Credits:
© André Renis / DeepSeek
Berlin 2026
"""

import os
import re
import subprocess
import sys
from pathlib import Path

import requests
import whisper
from deep_translator import GoogleTranslator
from mutagen.easyid3 import EasyID3
from mutagen.id3 import ID3, USLT, TXXX
from mutagen.mp3 import MP3

# Optional lightweight text-language detector
try:
    from langdetect import detect_langs
except ImportError:
    detect_langs = None

# Optional MusicBrainz metadata resolver
try:
    import musicbrainzngs
    musicbrainzngs.set_useragent("TipsyLyricsTool", "1.1", "https://github.com/local/tipsy")
except ImportError:
    musicbrainzngs = None

# Language mapping
LANG_MAP = {
    # Major European languages
    "en": "eng",  # English
    "es": "spa",  # Spanish
    "de": "deu",  # German
    "fr": "fra",  # French
    "it": "ita",  # Italian
    "pt": "por",  # Portuguese
    "ru": "rus",  # Russian
    "nl": "nld",  # Dutch
    "pl": "pol",  # Polish
    "tr": "tur",  # Turkish
    "el": "ell",  # Greek
    "hu": "hun",  # Hungarian
    "cs": "ces",  # Czech
    "sv": "swe",  # Swedish
    "no": "nor",  # Norwegian
    "da": "dan",  # Danish
    "fi": "fin",  # Finnish
    "ro": "ron",  # Romanian
    "bg": "bul",  # Bulgarian
    "hr": "hrv",  # Croatian
    "sr": "srp",  # Serbian
    "sk": "slk",  # Slovak
    "sl": "slv",  # Slovenian
    "uk": "ukr",  # Ukrainian
    "be": "bel",  # Belarusian
    
    # Asian languages
    "zh": "zho",  # Chinese
    "ja": "jpn",  # Japanese
    "ko": "kor",  # Korean
    "hi": "hin",  # Hindi
    "ar": "ara",  # Arabic
    "fa": "fas",  # Persian
    "ur": "urd",  # Urdu
    "vi": "vie",  # Vietnamese
    "th": "tha",  # Thai
    "id": "ind",  # Indonesian
    "ms": "msa",  # Malay
    "tl": "tgl",  # Tagalog
    "my": "mya",  # Burmese
    "km": "khm",  # Khmer
    "lo": "lao",  # Lao
    
    # Other languages
    "he": "heb",  # Hebrew
    "yi": "yid",  # Yiddish
    "af": "afr",  # Afrikaans
    "sw": "swa",  # Swahili
    "so": "som",  # Somali
    "ha": "hau",  # Hausa
    "am": "amh",  # Amharic
    "yo": "yor",  # Yoruba
    "ig": "ibo",  # Igbo
    "zu": "zul",  # Zulu
    "xh": "xho",  # Xhosa
    
    # Indian subcontinent languages
    "bn": "ben",  # Bengali
    "te": "tel",  # Telugu
    "ta": "tam",  # Tamil
    "mr": "mar",  # Marathi
    "gu": "guj",  # Gujarati
    "kn": "kan",  # Kannada
    "ml": "mal",  # Malayalam
    "pa": "pan",  # Punjabi
    "or": "ori",  # Odia
    "as": "asm",  # Assamese
    "ne": "nep",  # Nepali
    "si": "sin",  # Sinhala
    
    # Additional European languages
    "ca": "cat",  # Catalan
    "eu": "eus",  # Basque
    "gl": "glg",  # Galician
    "is": "isl",  # Icelandic
    "ga": "gle",  # Irish
    "gd": "gla",  # Scottish Gaelic
    "cy": "cym",  # Welsh
    "mt": "mlt",  # Maltese
    "sq": "sqi",  # Albanian
    "bs": "bos",  # Bosnian
    "mk": "mkd",  # Macedonian
    "lv": "lav",  # Latvian
    "lt": "lit",  # Lithuanian
    "et": "est",  # Estonian
    
    # Fallback for unknown languages
    "unknown": "eng"
}

# Model preferences
MODEL_PREFERENCES = {
    "es": "medium", 
    "en": "medium", 
    "de": "medium",
    "fr": "medium", 
    "it": "medium", 
    "tr": "medium",
    "default": "small"
}

_model_cache = {}
LRCLIB_API_URL = "https://lrclib.net/api"

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def safe_filename(s: str) -> str:
    """Return a filesystem-safe version of s."""
    return re.sub(r'[\\/*?:"<>|]', "", s).strip()

def clean_track_title(raw_title: str) -> str:
    """Strip leading track numbers (e.g. '001 - ') and YouTube noise from title."""
    title = re.sub(r"^\d{1,3}\s*[-._]\s*", "", raw_title).strip()
    noise_patterns = [
        r"\(official\s*(music\s*)?video\)",
        r"\(official\s*audio\)",
        r"\(lyric\s*video\)",
        r"\(lyrics\)",
        r"\[official\s*(music\s*)?video\]",
        r"\[official\s*audio\]",
        r"\[lyrics?\]",
        r"\[hd\]|\[4k\]|\(hd\)|\(4k\)",
        r"\(visualizer\)|\[visualizer\]",
    ]
    for pattern in noise_patterns:
        title = re.sub(pattern, "", title, flags=re.IGNORECASE).strip()
    return title

def format_srt_timestamp(seconds):
    """Format seconds to SRT timestamp"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    milliseconds = int((secs - int(secs)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{int(secs):02d},{milliseconds:03d}"

def format_lrc_timestamp(seconds):
    """Format seconds to LRC timestamp"""
    minutes = int(seconds // 60)
    seconds = seconds % 60
    return f"[{minutes:02d}:{seconds:05.2f}]"

def format_timestamp(seconds):
    """Format seconds to readable mm:ss"""
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"

def detect_text_language(text: str):
    """Detect language of text snippet using langdetect"""
    if not text or not detect_langs:
        return None
    try:
        langs = detect_langs(text)
        return langs[0].lang if langs else None
    except Exception:
        return None

def get_model(model_size: str):
    """Cache and return whisper model instance."""
    if model_size not in _model_cache:
        print(f"🔄 Loading Whisper model: {model_size}")
        _model_cache[model_size] = whisper.load_model(model_size)
    return _model_cache[model_size]

def extract_audio_from_video(video_path: Path) -> Path:
    """Extract audio to wav with ffmpeg"""
    audio_temp = video_path.parent / f"temp_audio_{video_path.stem}.wav"
    cmd = [
        "ffmpeg", "-y", "-i", str(video_path),
        "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(audio_temp)
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return audio_temp

# =============================================================================
# STAGE 1: ONLINE LYRICS PRE-STAGE (METADATA + MUSICBRAINZ + LRCLIB)
# =============================================================================

def extract_audio_metadata(audio_path: Path) -> dict:
    """Extract artist, album, title, and duration from ID3 tags or folder structure."""
    meta = {
        "artist": "",
        "album": "",
        "title": clean_track_title(audio_path.stem),
        "duration": None,
    }

    # Duration for MP3
    if audio_path.suffix.lower() == ".mp3":
        try:
            mp3_info = MP3(audio_path)
            if mp3_info.info and mp3_info.info.length:
                meta["duration"] = int(round(mp3_info.info.length))
        except Exception:
            pass

        try:
            tags = EasyID3(audio_path)
            if tags.get("artist"):
                meta["artist"] = tags["artist"][0].strip()
            if tags.get("album"):
                meta["album"] = tags["album"][0].strip()
            if tags.get("title"):
                meta["title"] = clean_track_title(tags["title"][0])
        except Exception:
            pass

    # Fallback to folder structure: .../Artist/Album/001 - Title.mp3
    if not meta["artist"] and len(audio_path.parents) >= 2:
        meta["album"] = meta["album"] or audio_path.parent.name
        meta["artist"] = audio_path.parent.parent.name

    return meta

def normalize_with_musicbrainz(artist: str, title: str, album: str = "") -> tuple[str, str, str]:
    """Use MusicBrainz to resolve canonical artist, track title, and release name."""
    if not musicbrainzngs or not artist or not title:
        return artist, title, album

    try:
        query = f'recording:"{title}" AND artist:"{artist}"'
        res = musicbrainzngs.search_recordings(query=query, limit=3)
        recordings = res.get("recording-list", [])
        if not recordings:
            return artist, title, album

        top = recordings[0]
        score = int(top.get("ext:score", 0))
        if score < 80:
            return artist, title, album

        mb_title = top.get("title", title)
        mb_artist = artist
        if top.get("artist-credit"):
            mb_artist = top["artist-credit"][0].get("artist", {}).get("name", artist)

        mb_album = album
        if top.get("release-list"):
            mb_album = top["release-list"][0].get("title", album)

        print(f"   🎼 MusicBrainz match ({score}%): {mb_artist} - {mb_title} [{mb_album}]")
        return mb_artist, mb_title, mb_album
    except Exception:
        return artist, title, album

def query_lrclib(artist: str, title: str, album: str = "", duration: int = None) -> dict | None:
    """Query LRCLIB API for exact or fuzzy synced/plain lyrics."""
    headers = {"User-Agent": "TipsyLyricsTool/1.1 (https://github.com/local/tipsy)"}

    # 1. Exact get endpoint (best when artist, title, album & duration match)
    if artist and title:
        params = {"artist_name": artist, "track_name": title}
        if album:
            params["album_name"] = album
        if duration:
            params["duration"] = duration

        try:
            resp = requests.get(f"{LRCLIB_API_URL}/get", params=params, headers=headers, timeout=8)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("syncedLyrics") or data.get("plainLyrics"):
                    return data
        except Exception:
            pass

    # 2. Search fallback on LRCLIB
    if artist and title:
        try:
            resp = requests.get(
                f"{LRCLIB_API_URL}/search",
                params={"artist_name": artist, "track_name": title},
                headers=headers,
                timeout=8,
            )
            if resp.status_code == 200:
                results = resp.json()
                for item in results:
                    if item.get("instrumental"):
                        return item
                    if item.get("syncedLyrics") or item.get("plainLyrics"):
                        # If duration is known, prefer tracks within +-6 seconds
                        if duration and item.get("duration"):
                            if abs(int(item["duration"]) - duration) <= 6:
                                return item
                        else:
                            return item
        except Exception:
            pass

    return None

def parse_lrc_lines(synced_lyrics: str) -> list[tuple[str, str]]:
    """Parse '[mm:ss.xx] line' into list of (timestamp_tag, lyric_text)."""
    parsed = []
    for raw_line in synced_lyrics.splitlines():
        match = re.match(r"^(\[\d{2}:\d{2}(?:\.\d{2,3})?\])\s*(.*)$", raw_line.strip())
        if match:
            parsed.append((match.group(1), match.group(2).strip()))
    return parsed

def translate_multiline_text(lines: list[str], source_lang: str, target_lang: str) -> list[str]:
    """Translate a list of lyric lines cleanly."""
    if not target_lang or not lines:
        return []
    src = source_lang if source_lang and source_lang != "unknown" else "auto"
    if src == target_lang:
        return []
    translator = GoogleTranslator(source=src, target=target_lang)
    translated_lines = []
    for line in lines:
        if not line.strip():
            translated_lines.append("")
            continue
        try:
            translated_lines.append(translator.translate(line))
        except Exception:
            translated_lines.append("[Translation unavailable]")
    return translated_lines

def try_online_lyrics_prestage(audio_path: Path, translate_to=None) -> tuple[bool, str | None]:
    """
    Pre-stage before Whisper:
    Checks ID3/folder metadata -> optional MusicBrainz normalization -> LRCLIB lookup.
    Writes .LYRICS.txt, .lrc (if synced available), and embeds USLT into MP3.
    Returns (True, detected_lang) if handled, else (False, None) to fall back to Whisper.
    """
    meta = extract_audio_metadata(audio_path)
    artist, title, album, duration = meta["artist"], meta["title"], meta["album"], meta["duration"]

    if not artist or not title:
        return False, None

    print(f"🌐 [Pre-Stage] Searching online lyrics for: {artist} - {title}...")
    mb_artist, mb_title, mb_album = normalize_with_musicbrainz(artist, title, album)

    lrc_data = query_lrclib(mb_artist, mb_title, mb_album, duration)
    if not lrc_data and (mb_artist != artist or mb_title != title):
        lrc_data = query_lrclib(artist, title, album, duration)

    if not lrc_data:
        print("   ℹ️  No online lyrics found -> falling back to local Whisper.")
        return False, None

    if lrc_data.get("instrumental"):
        print("   🎹 Track marked as instrumental on LRCLIB -> skipping Whisper.")
        lyrics_file = audio_path.with_suffix(".LYRICS.txt")
        lyrics_file.write_text("[Instrumental]\n", encoding="utf-8")
        return True, "instrumental"

    plain_lyrics = (lrc_data.get("plainLyrics") or "").strip()
    synced_lyrics = (lrc_data.get("syncedLyrics") or "").strip()

    if not plain_lyrics and synced_lyrics:
        plain_lyrics = "\n".join(text for _, text in parse_lrc_lines(synced_lyrics) if text)

    detected_lang = detect_text_language(plain_lyrics) or "unknown"
    print(f"   ✅ Online lyrics found! (Synced: {'Yes' if synced_lyrics else 'No'} | Lang: {detected_lang})")

    # 1. Save plain lyrics (.LYRICS.txt)
    lyrics_file = audio_path.with_suffix(".LYRICS.txt")
    lyrics_file.write_text(plain_lyrics, encoding="utf-8")
    print(f"   📝 Lyrics: {lyrics_file.name}")

    # 2. Embed into MP3 (USLT)
    if audio_path.suffix.lower() == ".mp3":
        embed_lyrics_to_mp3(audio_path, plain_lyrics, detected_lang, source_tag="lrclib")
        print("   🔗 Lyrics embedded to MP3")

    # 3. Save .lrc (with optional translation)
    if synced_lyrics:
        lrc_out_lines = []
        parsed_entries = parse_lrc_lines(synced_lyrics)
        texts_only = [t for _, t in parsed_entries]
        translated_texts = (
            translate_multiline_text(texts_only, detected_lang, translate_to)
            if translate_to
            else []
        )

        for idx, (ts, orig_line) in enumerate(parsed_entries):
            lrc_out_lines.append(f"{ts}[{detected_lang.upper()}] {orig_line}")
            if translated_texts and idx < len(translated_texts) and translated_texts[idx]:
                lrc_out_lines.append(f"{ts}[{translate_to.upper()}] {translated_texts[idx]}")

        lrc_file = audio_path.with_suffix(".lrc")
        lrc_file.write_text("\n".join(lrc_out_lines), encoding="utf-8")
        print(f"   ⏱  Synced LRC: {lrc_file.name}")
    elif translate_to:
        # Even without timestamps, save translated plain lyrics if requested
        orig_lines = plain_lyrics.splitlines()
        trans_lines = translate_multiline_text(orig_lines, detected_lang, translate_to)
        if trans_lines:
            trans_file = audio_path.with_suffix(f".LYRICS.{translate_to}.txt")
            trans_file.write_text("\n".join(trans_lines), encoding="utf-8")
            print(f"   🌍 Translated Lyrics: {trans_file.name}")

    return True, detected_lang

# =============================================================================
# STAGE 2: WHISPER TRANSCRIPTION & LANGUAGE DETECTION (FALLBACK / VIDEOS)
# =============================================================================

def detect_language_robust(model, audio_path, num_samples=3):
    """Robust language detection by sampling multiple audio points"""
    audio = whisper.load_audio(str(audio_path))
    audio_len = len(audio) / whisper.audio.SAMPLE_RATE
    
    if audio_len > 120:
        points = [0, audio_len * 0.33, audio_len * 0.66, max(0, audio_len - 30)]
    elif audio_len > 45:
        points = [0, audio_len / 2, max(0, audio_len - 15)]
    else:
        points = [0]

    lang_counts = {}
    lang_conf = {}

    for i, p in enumerate(points):
        start = int(p * whisper.audio.SAMPLE_RATE)
        end = min(start + 20 * whisper.audio.SAMPLE_RATE, len(audio))
        sample = audio[start:end]
        if len(sample) < 16000:
            continue
        sample = whisper.pad_or_trim(sample)
        mel = whisper.log_mel_spectrogram(sample).to(model.device)
        try:
            _, probs = model.detect_language(mel)
        except Exception:
            continue
        if not probs:
            continue
        lang = max(probs, key=probs.get)
        conf = probs[lang]
        lang_counts[lang] = lang_counts.get(lang, 0) + 1
        lang_conf[lang] = lang_conf.get(lang, 0) + conf
        print(f"   Sample {i+1}: {lang} (conf {conf:.2f})")

    if not lang_counts:
        audio_trim = whisper.pad_or_trim(audio)
        mel = whisper.log_mel_spectrogram(audio_trim).to(model.device)
        _, probs = model.detect_language(mel)
        return max(probs, key=probs.get)

    best = max(lang_counts.items(), key=lambda x: (x[1], lang_conf.get(x[0], 0)))[0]
    if len(lang_counts) > 1:
        print(f"🎭 Mixed languages detected: {list(lang_counts.keys())}")
    return best

def detect_language_and_transcribe(file_path: Path, translate_to=None, force_model_size=None, force_whisper=False):
    """Main pipeline: Online lyrics pre-stage for audio, then Whisper transcription."""
    is_video = file_path.suffix.lower() in ['.mp4', '.mkv', '.avi', '.mov']
    audio_temp = None

    # Pre-stage: Check online lyrics first for audio files (unless --force-whisper is set)
    if not is_video and not force_whisper:
        found_online, detected_lang = try_online_lyrics_prestage(file_path, translate_to=translate_to)
        if found_online:
            return detected_lang, "lrclib-online"

    try:
        if is_video:
            audio_temp = extract_audio_from_video(file_path)
            audio_for_processing = audio_temp
        else:
            audio_for_processing = file_path

        print("🔍 Running robust language detection...")
        detector = get_model("small")
        detected_lang = detect_language_robust(detector, audio_for_processing)

        model_size = force_model_size or MODEL_PREFERENCES.get(detected_lang, "small")
        model = get_model(model_size)

        audio = whisper.load_audio(str(audio_for_processing))
        audio_length = len(audio) / whisper.audio.SAMPLE_RATE
        use_auto = audio_length > 180 or detected_lang == "tr"

        print(f"🎯 Detected: {detected_lang} | model: {model_size} | auto-detect: {use_auto}")

        if use_auto:
            result = model.transcribe(str(audio_for_processing), language=None, word_timestamps=True, fp16=False)
        else:
            result = model.transcribe(str(audio_for_processing), language=detected_lang, word_timestamps=True)

        # Tag each segment with detected language
        for seg in result.get("segments", []):
            seg_text = seg.get("text", "").strip()
            seg_lang = detect_text_language(seg_text) or detected_lang or "unknown"
            seg["lang"] = seg_lang

        # Generate outputs
        if is_video:
            generate_video_outputs(result, file_path, detected_lang, translate_to)
        else:
            generate_audio_outputs(result, file_path, detected_lang, translate_to)

        return detected_lang, model_size

    finally:
        if audio_temp and audio_temp.exists():
            try:
                audio_temp.unlink()
            except Exception:
                pass

# =============================================================================
# OUTPUT GENERATION
# =============================================================================

def generate_video_outputs(result, video_path: Path, detected_lang, translate_to):
    """Create SRT and transcript for videos"""
    print("🎬 Generating video outputs...")
    
    srt = generate_srt_subtitles(result, detected_lang, translate_to)
    srt_file = video_path.with_suffix(f".{detected_lang}.srt")
    srt_file.write_text(srt, encoding="utf-8")
    print(f"   📝 SRT: {srt_file.name}")

    transcript = generate_detailed_transcript(result, detected_lang, translate_to)
    transcript_file = video_path.with_suffix(".TRANSCRIPT.txt")
    transcript_file.write_text(transcript, encoding="utf-8")
    print(f"   📄 Transcript: {transcript_file.name}")

def generate_audio_outputs(result, audio_path: Path, detected_lang, translate_to):
    """Create lyrics files and embed into MP3"""
    print("🎵 Generating audio outputs...")
    
    lyrics = generate_plain_lyrics(result)
    lyrics_file = audio_path.with_suffix(".LYRICS.txt")
    lyrics_file.write_text(lyrics, encoding="utf-8")
    print(f"   📝 Lyrics: {lyrics_file.name}")

    if audio_path.suffix.lower() == ".mp3":
        embed_lyrics_to_mp3(audio_path, lyrics, detected_lang, source_tag="whisper")
        print("   🔗 Lyrics embedded to MP3")

    lrc = generate_lrc_lyrics(result, detected_lang, translate_to)
    lrc_file = audio_path.with_suffix(".lrc")
    lrc_file.write_text(lrc, encoding="utf-8")
    print(f"   ⏱ LRC: {lrc_file.name}")

def embed_lyrics_to_mp3(mp3_path: Path, lyrics_text: str, language: str, source_tag: str = "whisper"):
    """Embed lyrics into MP3 as USLT tag"""
    try:
        try:
            audio = ID3(mp3_path)
        except Exception:
            audio = ID3()
        
        audio.delall("USLT")
        id3_lang = LANG_MAP.get(language, "eng")
        audio.add(USLT(encoding=3, lang=id3_lang, desc=f"Lyrics-{id3_lang}", text=lyrics_text))
        
        audio.delall("TXXX:LANG-DETECTION")
        audio.add(TXXX(encoding=3, desc="LANG-DETECTION", text=f"lang:{language};src:{source_tag}"))
        
        audio.save(mp3_path)
        return True
    except Exception as e:
        print(f"   ⚠️ Could not embed lyrics: {e}")
        return False

def generate_srt_subtitles(result, original_lang, translate_to=None):
    """Generate SRT with per-segment language tags"""
    lines = []
    translator = GoogleTranslator(source=original_lang, target=translate_to) if translate_to else None

    for i, seg in enumerate(result.get("segments", []), 1):
        start = format_srt_timestamp(seg["start"])
        end = format_srt_timestamp(seg["end"])
        text = seg.get("text", "").strip()
        seg_lang = seg.get("lang") or original_lang

        lines.append(str(i))
        lines.append(f"{start} --> {end}")
        lines.append(f"[{seg_lang}] {text}")

        if translator and seg_lang and seg_lang != translate_to:
            try:
                translated = translator.translate(text)
                lines.append(f"[{translate_to}] {translated}")
            except Exception:
                lines.append("[Translation unavailable]")

        lines.append("")

    return "\n".join(lines)

def generate_plain_lyrics(result):
    """Concatenate segment texts as plain lyrics"""
    return "\n".join(seg.get("text", "").strip() for seg in result.get("segments", []))

def generate_lrc_lyrics(result, original_lang, translate_to=None):
    """Generate LRC with language tags"""
    lines = []
    translator = GoogleTranslator(source=original_lang, target=translate_to) if translate_to else None
    
    for seg in result.get("segments", []):
        start = format_lrc_timestamp(seg["start"])
        text = seg.get("text", "").strip()
        seg_lang = seg.get("lang") or original_lang
        lines.append(f"{start}[{seg_lang.upper()}] {text}")
        
        if translator and seg_lang and seg_lang != translate_to:
            try:
                t = translator.translate(text)
                lines.append(f"{start}[{translate_to.upper()}] {t}")
            except Exception:
                lines.append(f"{start}[{translate_to.upper()}] [Translation unavailable]")
    
    return "\n".join(lines)

def generate_detailed_transcript(result, original_lang, translate_to=None):
    """Human-readable transcript with timestamps"""
    parts = [f"Transcript - detected language: {original_lang}", "=" * 50, ""]
    translator = GoogleTranslator(source=original_lang, target=translate_to) if translate_to else None
    
    for seg in result.get("segments", []):
        start = format_timestamp(seg["start"])
        text = seg.get("text", "").strip()
        seg_lang = seg.get("lang") or original_lang
        parts.append(f"[{start}] ({seg_lang}) {text}")
        
        if translator and seg_lang and seg_lang != translate_to:
            try:
                t = translator.translate(text)
                parts.append(f"      → {t}")
            except Exception:
                parts.append("      → [Translation unavailable]")
        parts.append("")
    
    return "\n".join(parts)

# =============================================================================
# MAIN INTERFACE
# =============================================================================

def tipsy_process_file(file_path, translate_to=None, model_size=None, force_whisper=False):
    """Unified entry point for a single file"""
    file_path = Path(file_path)
    if not file_path.exists():
        print(f"❌ File not found: {file_path}")
        return None, None

    print(f"🎵 Processing: {file_path.name} (type: {file_path.suffix})")
    detected_lang, model_used = detect_language_and_transcribe(
        file_path,
        translate_to=translate_to,
        force_model_size=model_size,
        force_whisper=force_whisper,
    )
    print(f"✅ Done: {file_path.name} | detected: {detected_lang} | source/model: {model_used}")
    return detected_lang, model_used

def main():
    """Main CLI entry point"""
    args = sys.argv[1:]
    force_whisper = False
    if "--force-whisper" in args:
        force_whisper = True
        args.remove("--force-whisper")

    if len(args) < 1:
        print("Usage: python tipsy.py <file_or_directory> [target_language] [model_size] [--force-whisper]")
        print("Examples:")
        print("  python tipsy.py concert.mp4 de")
        print("  python tipsy.py song.mp3 en medium")
        print("  python tipsy.py /path/to/music/ fr")
        print("  python tipsy.py song.mp3 en medium --force-whisper")
        return

    target = Path(args[0])
    translate_to = args[1] if len(args) > 1 else None
    model_size = args[2] if len(args) > 2 else None

    if target.is_file():
        tipsy_process_file(target, translate_to, model_size, force_whisper=force_whisper)
    elif target.is_dir():
        print(f"📁 Processing directory: {target}")
        extensions = ['*.mp3', '*.mp4', '*.mkv', '*.avi', '*.mov', '*.wav']
        for ext in extensions:
            for file_path in target.glob(f"**/{ext}"):
                if file_path.is_file():
                    tipsy_process_file(file_path, translate_to, model_size, force_whisper=force_whisper)
    else:
        print(f"❌ Path not found: {target}")

if __name__ == "__main__":
    main()
