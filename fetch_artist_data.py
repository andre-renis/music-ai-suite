"""
=============================================================================
ARTY - Automated Data Acquisition Module (with Tipsy & Whisper Fallback)
=============================================================================
DESCRIPTION:
  Fetches lyrics via Genius, biographies via Wikipedia, and interview 
  transcripts via YouTube. If YouTube videos lack text subtitles (e.g., Spanish 
  interviews), it automatically utilizes 'tipsy.py' for local Whisper 
  transcription and English translation.
=============================================================================
"""

import os
import re
import sys
import glob
from pathlib import Path
import lyricsgenius
from youtube_transcript_api import YouTubeTranscriptApi
import yt_dlp
import wikipedia

# Import local transcription module (tipsy.py must be in the same directory)
try:
  import tipsy
except ImportError:
  tipsy = None

# Insert your Genius API key here
GENIUS_API_KEY = "mHmtmjxKXowophjXQFxAbgYDDz85lZMI81X3QzYMw_-4Vdi_wEyDtdJ9X3lDD1Gm"


def clean_filename(title):
  """Removes invalid characters for safe file names."""
  return re.sub(r'[\\/*?:"<>|]', "", title).strip()


def fetch_lyrics(artist_name, output_dir, max_songs=30):
  """Downloads top songs of an artist using the Genius API with live status."""
  if GENIUS_API_KEY == "YOUR_GENIUS_API_KEY_HERE":
    print("⚠️  Genius API Key is missing! Please set it in fetch_artist_data.py. (Lyrics skipped)")
    return

  print(f"\n🎵 [Genius] Initializing connection for: '{artist_name}'...")
  
  genius = lyricsgenius.Genius(
      GENIUS_API_KEY,
      timeout=15.0,
      retries=3
  )
  genius.verbose = True
  genius.excluded_terms = ["Remix", "Live", "Instrumental", "Translation"]

  lyrics_dir = os.path.join(output_dir, "lyrics")
  os.makedirs(lyrics_dir, exist_ok=True)

  try:
    print(f"🔍 [Genius] Searching for artist profile and up to {max_songs} top songs...")
    artist = genius.search_artist(artist_name, max_songs=max_songs, sort="popularity")
    
    if not artist:
      print(f"⚠️ [Genius] Artist '{artist_name}' was not found.")
      return

    if not artist.songs:
      print(f"⚠️ [Genius] Artist found, but no songs were returned.")
      return

    print(f"✅ [Genius] Artist found: '{artist.name}'. Starting download of {len(artist.songs)} songs...\n")

    saved_count = 0
    for i, song in enumerate(artist.songs, 1):
      try:
        print(f"   ({i}/{len(artist.songs)}) Downloading song: '{song.title}'...", end="", flush=True)
        if not song.lyrics:
          print(" ⚠️ No lyrics available.")
          continue

        filename = clean_filename(f"{song.title}.txt")
        filepath = os.path.join(lyrics_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
          f.write(f"Title: {song.title}\nArtist: {artist.name}\n\n")
          f.write(song.lyrics)

        print(" ✅ Saved.")
        saved_count += 1
      except Exception as song_err:
        print(f" ❌ Error: {song_err}")

    print(f"\n✨ [Genius] Done! {saved_count} of {len(artist.songs)} lyrics successfully saved in: {lyrics_dir}")

  except Exception as e:
    print(f"❌ [Genius] Critical error while fetching lyrics: {e}")


def fetch_wikipedia(artist_name, output_dir):
  """Fetches the Wikipedia article of the artist as a biographical foundation."""
  print(f"\n📖 [Wikipedia] Searching Wikipedia entry for '{artist_name}'...")
  wikipedia.set_lang("en")

  try:
    search_results = wikipedia.search(artist_name)
    if not search_results:
      print("❌ [Wikipedia] No Wikipedia page found.")
      return

    page = wikipedia.page(search_results[0], auto_suggest=False)
    filepath = os.path.join(output_dir, "wikipedia_biography.txt")

    with open(filepath, "w", encoding="utf-8") as f:
      f.write(f"Source: {page.url}\nTitle: {page.title}\n\n")
      f.write(page.content)

    print(f"✅ [Wikipedia] Biography successfully saved: {filepath}")

  except Exception as e:
    print(f"❌ [Wikipedia] Error while loading: {e}")


def fetch_youtube_interviews_auto(artist_name, output_dir, max_videos=5, translate_to="en"):
  """
  Automatically searches YouTube for interviews. First tries text transcripts via API.
  If none are available, triggers tipsy.py (Whisper) for local speech-to-text and translation[cite: 1].
  """
  print(f"\n🎬 [YouTube + Tipsy] Searching for top {max_videos} interviews for '{artist_name}'...")
  
  search_query = f"ytsearch{max_videos}:{artist_name} interview"
  ydl_opts = {
      'quiet': True,
      'skip_download': True,
      'extract_flat': True,
  }

  interviews_dir = os.path.join(output_dir, "interviews")
  os.makedirs(interviews_dir, exist_ok=True)

  try:
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
      search_results = ydl.extract_info(search_query, download=False)
      
      if not search_results or 'entries' not in search_results:
        print("⚠️ [YouTube] No videos found for this search.")
        return

      entries = search_results['entries']
      print(f"🔎 [YouTube] {len(entries)} videos found. Checking transcript availability...")

      success_count = 0
      ytt_api = YouTubeTranscriptApi()

      for entry in entries:
        video_id = entry.get('id')
        video_title = entry.get('title', video_id)
        video_url = f"https://youtube.com/watch?v={video_id}"
        
        if not video_id:
          continue

        safe_title = clean_filename(video_title)[:40]
        transcript_filepath = os.path.join(interviews_dir, f"yt_{video_id}_{safe_title}.txt")

        print(f"   -> Checking video: '{video_title}'...")
        transcript_success = False

        # Attempt 1: Fast YouTube Transcript API check
        try:
          fetched_transcript = ytt_api.fetch(video_id, languages=["es", "en", "de"])
          full_text = " ".join([snippet.text for snippet in fetched_transcript])
          
          with open(transcript_filepath, "w", encoding="utf-8") as f:
            f.write(f"Title: {video_title}\n")
            f.write(f"Source: {video_url}\n\n")
            f.write(full_text)
          
          print(f"      ✅ Subtitles loaded directly via API!")
          transcript_success = True
        except Exception:
          print(f"      ⚠️ No direct subtitles found. Activating Tipsy.py (Whisper Fallback)...")

        # Attempt 2: Fallback to tipsy.py (Whisper local transcription & translation)
        if not transcript_success and tipsy is not None:
          try:
            temp_video_base = os.path.join(interviews_dir, f"temp_{video_id}")
            print(f"      📥 Downloading audio track temporarily...")
            
            with yt_dlp.YoutubeDL({'format': 'best[ext=mp4]/best', 'outtmpl': temp_video_base + '.%(ext)s', 'quiet': True}) as dyl_down:
              dyl_down.download([video_url])

            # Find the downloaded temporary media file
            downloaded_file = None
            for f in glob.glob(os.path.join(interviews_dir, f"temp_{video_id}*")):
              if not f.endswith('.txt'):
                downloaded_file = Path(f)
                break

            if downloaded_file and downloaded_file.exists():
              print(f"      🎙️ Running Tipsy.py (Whisper) transcription & translation to '{translate_to}'...")[cite: 1]
              
              detected_lang, _ = tipsy.tipsy_process_file(downloaded_file, translate_to=translate_to)
              
              # Grab the transcript generated by tipsy
              generated_transcript_file = downloaded_file.with_suffix(".TRANSCRIPT.txt")
              if generated_transcript_file.exists():
                content = generated_transcript_file.read_text(encoding="utf-8")
                with open(transcript_filepath, "w", encoding="utf-8") as out_f:
                  out_f.write(f"Title: {video_title}\nSource: {video_url}\nOriginal Language: {detected_lang}\nTranslated To: {translate_to}\n\n")
                  out_f.write(content)
                generated_transcript_file.unlink()
              
              # Clean up temp media file
              downloaded_file.unlink()
              print(f"      ✅ Tipsy transcript successfully saved!")
              transcript_success = True

          except Exception as tip_err:
            print(f"      ❌ Tipsy error for this video: {tip_err}")
        elif not transcript_success and tipsy is None:
          print(f"      ⚠️ Tipsy module not found. Skipping video.")

        if transcript_success:
          success_count += 1

      print(f"✅ [YouTube + Tipsy] A total of {success_count} interview transcripts prepared.")

  except Exception as e:
    print(f"❌ [YouTube] Error during search: {e}")


if __name__ == "__main__":
  if len(sys.argv) < 2:
    print("Usage: python fetch_artist_data.py <path_to_artist_folder>")
    sys.exit(1)

  artist_dir = os.path.abspath(os.path.expanduser(sys.argv[1]))
  artist_name = os.path.basename(artist_dir)
  knowledge_dir = os.path.join(artist_dir, "_ki_wissen")
  os.makedirs(knowledge_dir, exist_ok=True)

  fetch_lyrics(artist_name, knowledge_dir, max_songs=30)
  fetch_wikipedia(artist_name, knowledge_dir)
  fetch_youtube_interviews_auto(artist_name, knowledge_dir, max_videos=5)