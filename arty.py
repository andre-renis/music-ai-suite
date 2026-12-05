#!/usr/bin/env python3
"""
=============================================================================
ARTY - Local Artist Chatbot Orchestration Script
=============================================================================

AUTHOR: André & Gemini

WHAT DOES IT DO?
  Arty is a 100% offline, privacy-first Retrieval-Augmented Generation (RAG) 
  system that lets you chat directly with your favorite music artists. 
  It automatically compiles a local knowledge base using real song lyrics, 
  Wikipedia biographies, and YouTube interview transcripts, then spins up a 
  local Large Language Model (via Ollama) instructed to respond authentically 
  in character from that artist's perspective.

HOW TO ADD YOUR OWN MATERIAL TO '_ki_wissen':
  If you want to manually add custom interviews, fan notes, or extra lyrics 
  without relying on the automated downloaders:
  1. Go to your artist's directory: e.g., ~/Musik/<ArtistName>/_ki_wissen/
  2. Drop your plain text files (.txt) directly into this folder or inside 
     subfolders (like 'lyrics/' or 'interviews/'). The script reads recursively.
  3. Format & Languages:
     - File Format: Plain text (.txt) files encoded in UTF-8.
     - Structure: You can optionally include a header (e.g., "Title: ...") or 
       just raw text blocks; LlamaIndex indexes everything cleanly.
     - Languages: Works great with English, German, and other languages since 
       the underlying embedding model and Llama 3 handle multilingual text smoothly.

-----------------------------------------------------------------------------
PREREQUISITES & INSTALLATION:
-----------------------------------------------------------------------------
1. Ensure Ollama is installed and running locally:
   $ ollama serve
   $ ollama pull llama3.2:3b

2. Create and activate a Python virtual environment:
   $ python3 -m venv .venv
   $ source .venv/bin/activate

3. Install required Python packages:
   $ pip install llama-index-core llama-index-embeddings-huggingface llama-index-llms-openai-like
   $ pip install lyricsgenius wikipedia yt-dlp youtube-transcript-api
   $ pip install "llama-index-llms-openai<0.8"

4. Set your Genius API key inside 'fetch_artist_data.py':
   GENIUS_API_KEY = "YOUR_API_KEY_HERE"

-----------------------------------------------------------------------------
USAGE:
-----------------------------------------------------------------------------
Run the script from your project root directory pointing to an artist folder:
   $ python arty.py ~/Musik/Miley\\ Cyrus/
   $ python arty.py ~/Musik/Dua\\ Lipa/

=============================================================================

dedicated to the works of Ariana Grande


"""

import os
import sys

from artist_chat import run_chat
from fetch_artist_data import (
    fetch_lyrics,
    fetch_wikipedia,
    fetch_youtube_interviews_auto,
)


def main():
  if len(sys.argv) < 2:
    print("=" * 65)
    print("🎵 ARTY - Local Artist Chatbot (All-in-One Orchestrator)")
    print("=" * 65)
    print("Usage:    python arty.py <path_to_artist_folder>")
    print("Example:  python arty.py ~/Musik/Miley\\ Cyrus")
    print("=" * 65)
    sys.exit(1)

  artist_dir = os.path.abspath(os.path.expanduser(sys.argv[1]))
  artist_name = os.path.basename(artist_dir)
  knowledge_dir = os.path.join(artist_dir, "_ki_wissen")

  print(f"\n🎯 Target Artist: '{artist_name}'")
  print(f"📂 Directory:     {artist_dir}")

  # Check if _ki_wissen exists and contains at least one .txt file
  has_knowledge = False
  if os.path.exists(knowledge_dir):
    txt_files = []
    for root, dirs, files in os.walk(knowledge_dir):
      for file in files:
        if file.endswith(".txt"):
          txt_files.append(file)
    
    if txt_files:
      has_knowledge = True

  if has_knowledge:
    print(f"✅ Knowledge base found in '{knowledge_dir}'!")
    print("🚀 Launching chat session directly...\n")
  else:
    print(f"⚠️  No knowledge base found – starting automated data fetching...")
    os.makedirs(knowledge_dir, exist_ok=True)

    # Automatically fetch data sources
    fetch_lyrics(artist_name, knowledge_dir, max_songs=30)
    fetch_wikipedia(artist_name, knowledge_dir)
    fetch_youtube_interviews_auto(artist_name, knowledge_dir, max_videos=5)
    print("\n✨ Data collection completed successfully! Handing over to chat...\n")

  # Launch the chat interface
  run_chat(artist_dir)


if __name__ == "__main__":
  main()