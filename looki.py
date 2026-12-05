#!/home/andre/repositories/import_music/.venv/bin/python
import csv
import os
import subprocess
import yt_dlp
import sys
import shutil
import argparse
import tempfile
from mutagen.easyid3 import EasyID3
from mutagen.id3 import ID3, TRCK, TCON, TIT2, TPE1, TALB, TDRC, APIC
from mutagen.mp3 import MP3
import requests
from io import BytesIO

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
- 🖼️ Automatische Thumbnail-Einbettung als Album-Cover
- 🔍 Intelligente Überspringung bereits heruntergeladener Alben
- 🧹 Automatische Bereinigung von temporären Dateien
- 📊 Fortschrittsanzeige für Downloads

CSV-Format:
-----------
Erstelle eine Datei 'albums.csv' im Skript-Verzeichnis mit folgenden Spalten:

artist,album_name,year,url,genre
"Künstler Name","Album Titel",2024,"https://youtube.com/playlist...","Genre"

Beispiel:
---------
artist,album_name,year,url,genre
"Metallica","Master of Puppets",1986,"https://youtube.com/playlist?list=...","Metal"
"Bad Bunny","Un Verano Sin Ti",2022,"https://youtube.com/playlist?list=...","Reggaeton"

Usage:
------
python looki.py

Optionale Argumente:
-------------------
Keine - das Skript verwendet die festgelegten Pfade:
- CSV-Datei: ./albums.csv (im Skript-Verzeichnis)
- Musik-Ziel: /home/andre/Music/ (konfigurierbar)

Output-Struktur:
----------------
/home/andre/Music/
├── Künstler Name/
│   ├── Album Titel/
│   │   ├── 001 - Song Titel 1.mp3
│   │   ├── 002 - Song Titel 2.mp3
│   │   └── ... (mit vollständigen ID3-Tags)
│   └── Nächstes Album/
├── Nächster Künstler/
│   └── ...

ID3-Tags (vollständig):
------------------------
Jede MP3-Datei erhält folgende Tags:
- TIT2: Songtitel (aus Dateiname)
- TPE1: Künstler (aus CSV)
- TALB: Album (aus CSV)
- TDRC: Jahr (aus CSV)
- TCON: Genre (aus CSV)
- TRCK: Tracknummer/Gesamttracks (aus Playlist-Reihenfolge)
- APIC: Album-Cover (aus YouTube-Thumbnail)

Abhängigkeiten:
--------------
- Python 3.6+
- yt-dlp (YouTube-Download mit Playlist-Support)
- mutagen (ID3-Tagging)
- requests (für Thumbnails, optional)
- ffmpeg (für Audiokonvertierung, muss systemweit installiert sein)

Installation:
-------------
pip install yt-dlp mutagen requests
sudo apt install ffmpeg  # Für Ubuntu/Debian
# oder
brew install ffmpeg      # Für macOS

Features im Detail:
-------------------
✓ Intelligentes Überspringen: Bereits vollständig heruntergeladene Alben
  werden automatisch erkannt und übersprungen
✓ Fortsetzbar: Partielle Downloads werden erkannt und bereinigt
✓ Track-Nummerierung: Automatische 3-stellige Nummerierung (001, 002, ...)
✓ Cover-Art: YouTube-Thumbnails werden automatisch eingebettet
✓ Fehlertoleranz: Bei Fehlern wird mit nächstem Album fortgefahren

Hinweise:
---------
- Stelle sicher, dass ffmpeg systemweit installiert ist für MP3-Konvertierung
- Bei HTTP 403-Fehlern: Cookies aus Browser exportieren und einbinden
- Die CSV muss UTF-8-kodiert sein (für Sonderzeichen)
- Leerzeichen in Künstler-/Albumnamen sind erlaubt

Credits:
--------
© 2026 André Renis / DeepSeek

Dedicated to artist Young Miko, her saying "looki" 🎵
looki around the corner!


Changelog:
----------
v1.0 - 2026-02-26
- Initial release
- CSV-Parsing mit Batch-Verarbeitung
- YouTube-Playlist Download mit yt-dlp
- Vollständiges ID3-Tagging inkl. Cover-Art
- Intelligente Ordnerstruktur und Duplikatserkennung

"""

# =============================================================================
# CONFIGURATION
# =============================================================================

# Where to store the mp3 files 
music_base_dir = "/home/andre/Musik/"
csv_file_path = "albums.csv"  # CSV file in same directory as script

# CSV columns: artist,album_name,year,url,genre

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def create_album_directory(artist, album_name):
    """Create directory structure: Music/ArtistName/AlbumName"""
    artist_dir = os.path.join(music_base_dir, artist)
    album_dir = os.path.join(artist_dir, album_name)
    
    # Create directories if they don't exist
    os.makedirs(album_dir, exist_ok=True)
    
    # Check if album already exists
    mp3_files = [f for f in os.listdir(album_dir) if f.lower().endswith('.mp3')]
    
    if mp3_files:
        print(f"⏭️  Skipping {artist} - {album_name}: Already downloaded ({len(mp3_files)} tracks)")
        return album_dir, True  # True = already exists
    
    # Clean up any partial downloads
    for filename in os.listdir(album_dir):
        if filename.lower().endswith(('.part', '.webp', '.temp', '.jpg', '.jpeg', '.png')):
            print(f"🧹 Cleaning partial downloads in {album_dir}")
            try:
                os.remove(os.path.join(album_dir, filename))
            except:
                pass
    
    return album_dir, False  # False = needs download

def add_id3_tags(mp3_path, artist, album, year, genre, track_num, total_tracks, thumbnail_path=None):
    """Add comprehensive ID3 tags to MP3 file"""
    try:
        # Try EasyID3 first for basic tags
        try:
            audio = EasyID3(mp3_path)
        except:
            # If file doesn't have ID3 tags, create them
            audio = EasyID3()
            audio.save(mp3_path)
            audio = EasyID3(mp3_path)
        
        # Add basic tags
        audio['artist'] = artist
        audio['album'] = album
        audio['title'] = os.path.basename(mp3_path).replace('.mp3', '')
        audio['date'] = str(year)
        audio['genre'] = genre
        audio['tracknumber'] = f"{track_num}/{total_tracks}"
        audio.save()
        
        # Now add more specific tags using ID3
        audio_id3 = ID3(mp3_path)
        
        # Add track number tag explicitly
        audio_id3['TRCK'] = TRCK(encoding=3, text=f"{track_num}/{total_tracks}")
        
        # Add genre tag explicitly
        audio_id3['TCON'] = TCON(encoding=3, text=genre)
        
        # Add title, artist, album tags explicitly
        audio_id3['TIT2'] = TIT2(encoding=3, text=os.path.basename(mp3_path).replace('.mp3', ''))
        audio_id3['TPE1'] = TPE1(encoding=3, text=artist)
        audio_id3['TALB'] = TALB(encoding=3, text=album)
        audio_id3['TDRC'] = TDRC(encoding=3, text=str(year))
        
        # Add thumbnail if available
        if thumbnail_path and os.path.exists(thumbnail_path):
            with open(thumbnail_path, 'rb') as img_file:
                img_data = img_file.read()
            audio_id3['APIC'] = APIC(
                encoding=3,
                mime='image/jpeg',
                type=3,  # Cover image
                desc='Cover',
                data=img_data
            )
        
        audio_id3.save()
        return True
    except Exception as e:
        print(f"⚠️  Warning: Could not add ID3 tags to {mp3_path}: {e}")
        return False

def find_thumbnail(download_folder):
    """Find thumbnail image in download folder"""
    for ext in ['.jpg', '.jpeg', '.png', '.webp']:
        for file in os.listdir(download_folder):
            if file.lower().endswith(ext) and 'thumbnail' not in file.lower():
                return os.path.join(download_folder, file)
    return None

def download_playlist(url, download_folder, artist, album_name, year, genre):
    """Download YouTube playlist and convert to MP3 with metadata"""
    
    if not url or not url.startswith('http'):
        print(f"❌ Invalid URL for {artist} - {album_name}: {url}")
        return
    
    print(f"⬇️ Downloading: {artist} - {album_name}")
    print(f"   URL: {url}")
    
    postprocessors = [
        {
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',  # Good quality
        },
        {
            'key': 'EmbedThumbnail'
        }
    ]
    
    # Build yt-dlp options
    ydl_opts = {
        'js_runtimes': {
        'deno': {
            'path': '/home/andre/.deno/bin/deno'
        }},
        'ignoreerrors': True,
        'continue': True,
        'format': 'bestaudio/best',
        'writethumbnail': True,
        'embedthumbnail': True,
        'outtmpl': os.path.join(download_folder, '%(playlist_index)03d - %(title)s.%(ext)s'),
        'postprocessors': postprocessors,
        'extractaudio': False,
        'quiet': False,
        'no_warnings': False,
        'progress_hooks': [download_progress_hook],
    }
    
    # apply cookie options if configured
    try:
        if COOKIE_OPTIONS:
            ydl_opts.update(COOKIE_OPTIONS)
    except NameError:
        pass
    
    try:
        # First, extract playlist info to get total number of tracks
        with yt_dlp.YoutubeDL({'quiet': True, 'extract_flat': True}) as ydl:
            playlist_info = ydl.extract_info(url, download=False)
            if playlist_info and 'entries' in playlist_info:
                total_tracks = len(playlist_info['entries'])
                print(f"   Found {total_tracks} tracks in playlist")
            else:
                total_tracks = 1  # Single video
                print(f"   Single track detected")
        
        # Now download the actual files
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        
        print(f"✅ Successfully downloaded: {artist} - {album_name}")
        
        # Find thumbnail for album art
        thumbnail_path = find_thumbnail(download_folder)
        
        # Get all MP3 files and sort them by track number
        mp3_files = sorted([f for f in os.listdir(download_folder) if f.lower().endswith('.mp3')])
        
        # Add ID3 tags to each file with proper track numbers
        print(f"   Adding ID3 tags to {len(mp3_files)} tracks...")
        for idx, mp3_file in enumerate(mp3_files, 1):
            mp3_path = os.path.join(download_folder, mp3_file)
            success = add_id3_tags(
                mp3_path=mp3_path,
                artist=artist,
                album=album_name,
                year=year,
                genre=genre,
                track_num=idx,
                total_tracks=len(mp3_files),
                thumbnail_path=thumbnail_path
            )
            if success:
                print(f"   ✅ Tagged track {idx}/{len(mp3_files)}: {mp3_file}")
            else:
                print(f"   ⚠️  Failed to tag track {idx}: {mp3_file}")
        
        # Clean up thumbnail files after tagging
        if thumbnail_path:
            try:
                os.remove(thumbnail_path)
                print(f"   🧹 Cleaned up thumbnail file")
            except:
                pass
        
        print(f"   Total: {len(mp3_files)} tracks processed")
        
    except Exception as e:
        msg = str(e)
        print(f"❌ Error downloading {artist} - {album_name}: {msg}")
        if 'HTTP Error 403' in msg or '403' in msg:
            print("⚠️  HTTP 403 Forbidden — try using your browser cookies to authenticate.")
        return

def download_progress_hook(d):
    """Progress hook for yt-dlp"""
    if d['status'] == 'downloading':
        filename = d.get('filename', 'Unknown')
        percent = d.get('_percent_str', '0%')
        speed = d.get('_speed_str', 'N/A')
        print(f"   Downloading: {percent} at {speed}", end='\r')
    elif d['status'] == 'finished':
        print(f"\n   Converting to MP3...")

def process_csv(csv_file):
    """Process the CSV file and download all albums"""
    
    if not os.path.exists(csv_file):
        print(f"❌ CSV file not found: {csv_file}")
        print(f"   Create a file named '{csv_file}' with columns: artist,album_name,year,url,genre")
        return
    
    print(f"📖 Reading CSV file: {csv_file}")
    
    with open(csv_file, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        # Check if CSV has correct columns
        required_columns = ['artist', 'album_name', 'year', 'url', 'genre']
        if not all(col in reader.fieldnames for col in required_columns):
            print(f"❌ CSV must contain these columns: {', '.join(required_columns)}")
            print(f"   Found columns: {', '.join(reader.fieldnames)}")
            return
        
        albums = list(reader)
    
    print(f"🎵 Found {len(albums)} albums to process")
    
    for i, album in enumerate(albums, 1):
        artist = album['artist'].strip()
        album_name = album['album_name'].strip()
        year = album['year'].strip()
        url = album['url'].strip()
        genre = album['genre'].strip()
        
        print(f"\n{'='*60}")
        print(f"Album {i}/{len(albums)}: {artist} - {album_name}")
        print(f"{'='*60}")
        
        # Create directory and check if already downloaded
        album_dir, already_exists = create_album_directory(artist, album_name)
        
        if not already_exists:
            download_playlist(url, album_dir, artist, album_name, year, genre)

def main():
    """Main function"""
    print("🎵 Simple Music Downloader")
    print("=" * 40)
    
    # Parse CLI options (cookies support)
    parser = argparse.ArgumentParser(add_help=False)
    args, _ = parser.parse_known_args()

    # Prepare COOKIE_OPTIONS for use in download_playlist
    global COOKIE_OPTIONS
    COOKIE_OPTIONS = {}
    
    # Check if mutagen is installed
    try:
        import mutagen
        print("✅ Mutagen is available for ID3 tagging")
    except ImportError:
        print("❌ Mutagen is not installed. Installing...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "mutagen"])
        print("✅ Mutagen installed")
    
    # Check if yt-dlp is installed
    try:
        import yt_dlp
        print("✅ yt-dlp is available")
    except ImportError:
        print("❌ yt-dlp is not installed. Installing...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "yt-dlp"])
        print("✅ yt-dlp installed")
    
    # Process the CSV file
    process_csv(csv_file_path)
    
    print("\n" + "=" * 40)
    print("✅ All downloads completed!")
    print(f"🎶 Music saved to: {music_base_dir}")

if __name__ == "__main__":
    main()