# music-ai-suite
# 🎶 Music AI Suite – Lokale Musiksammlung, Transkription &amp; Künstler-KI  
Die **Music AI Suite** ist ein **100 % lokales, datenschutzfreundliches Musik- und KI-Ökosystem**, das deine Musiksammlung nicht nur verwaltet, sondern sie zum Leben erweckt. Statt Songs nur abzuspielen, baut das System für jeden Künstler eine eigene lokale Wissensbasis auf
# 🎶 Music AI Suite – Lokale Musiksammlung, Transkription & Künstler-KI

Die **Music AI Suite** ist ein **100 % lokales, datenschutzfreundliches Musik- und KI-Ökosystem**, das deine Musiksammlung nicht nur verwaltet, sondern sie zum Leben erweckt. Statt Songs nur abzuspielen, baut das System für jeden Künstler eine eigene lokale Wissensbasis (`_ki_wissen`) aus Lyrics, Biografien und Interviews auf.

### Der Workflow im Überblick

1. **`looki`** lädt komplette Alben aus YouTube-Playlists herunter, sortiert sie sauber und versieht sie mit vollständigen ID3-Tags sowie Album-Covern.
2. **`tipsy`** transkribiert und übersetzt mehrsprachige Songs, Konzerte oder Videos per lokalem Whisper-Modell und bettet die Lyrics direkt in deine MP3-Dateien ein.
3. **`arty`** (unterstützt durch **`fetch_artist_data`** und **`artist_chat`**) sammelt Songtexte, Wikipedia-Artikel sowie YouTube-Interviews (mit automatischem `tipsy`-Fallback, falls Untertitel fehlen) und lässt dich per lokalem LLM direkt mit dem Künstler chatten.
4. **`smiley`** analysiert die gesammelten Wissensbasen all deiner Künstler, destilliert deren Kernphilosophie heraus und exportiert eine interaktive Wissens- und Ähnlichkeitskarte für **Gephi**.

---

## 1. Systemvoraussetzungen & VS Code + `venv` Setup

### Externe System-Tools

Damit Audioverarbeitung und lokale KI-Modelle laufen, müssen vorab zwei Programme systemweit installiert sein:

* **FFmpeg** (für Audio-/Videokonvertierung in `looki` und `tipsy`):
  * **Linux (Ubuntu/Debian):**
    ```bash
    sudo apt update && sudo apt install -y ffmpeg
    ```
  * **macOS:**
    ```bash
    brew install ffmpeg
    ```
  * **Windows:**
    ```powershell
    choco install ffmpeg
    ```

* **Ollama** (für die lokalen Sprachmodelle in `arty` und `smiley`):
  * Ollama installieren, Server starten und das Modell `llama3.2:3b` herunterladen:
    ```bash
    ollama serve
    ollama pull llama3.2:3b
    ```

### Projektordner & virtuelle Umgebung (`venv`) in VS Code

1. Lege alle 6 Python-Dateien (`looki.py`, `tipsy.py`, `arty.py`, `artist_chat.py`, `fetch_artist_data.py`, `smiley.py`) sowie die `albums.csv` gemeinsam in einen Projektordner (z. B. `~/music-ai-suite`).
2. Öffne das Terminal im Projektordner, erstelle die virtuelle Umgebung und aktiviere sie:
   ```bash
   cd ~/music-ai-suite
   python3 -m venv .venv
   source .venv/bin/activate
   ```
   *(Windows PowerShell: `.\.venv\Scripts\Activate.ps1`)*
3. Öffne den Ordner in **VS Code**:
   ```bash
   code .
   ```
4. Drücke `Strg + Shift + P` (macOS: `Cmd + Shift + P`), wähle **Python: Select Interpreter** und klicke auf `./.venv/bin/python`. Alle neu geöffneten Terminals in VS Code aktivieren ab sofort automatisch deine `.venv`.

---

## 2. Python-Pakete installieren

Installiere bei aktiver `.venv` alle benötigten Bibliotheken:

```bash
pip install --upgrade pip

# Download, Tagging & Transkription (looki & tipsy)
pip install yt-dlp mutagen requests openai-whisper deep-translator langdetect

# Lokales RAG, Daten-Fetcher & Graph-Analyse (arty, fetch_artist_data, artist_chat, smiley)
pip install llama-index-core llama-index-embeddings-huggingface llama-index-llms-openai-like "llama-index-llms-openai<0.8" nltk networkx numpy scikit-learn lyricsgenius wikipedia youtube-transcript-api
```

> **Hinweis zur Performance:** Falls du ohne dedizierte NVIDIA-GPU arbeitest, laufen Whisper (`tipsy.py`) und die HuggingFace-Embeddings (`smiley.py` / `arty.py`) auf der CPU – bei größeren Modellen wie `medium` oder sehr vielen Künstlern dauert die Verarbeitung entsprechend länger.

---

## 3. Wichtige Konfiguration vor dem ersten Start

Prüfe vor der ersten Ausführung kurz diese drei Stellen in den Skripten:

* **Musik-Basispfad (`looki.py` & `smiley.py`):** Beide Skripte zeigen standardmäßig auf `/home/andre/Musik`. Passe `music_base_dir` (in `looki.py`) und `MUSIC_BASE_DIR` (in `smiley.py`) an, falls deine Musiksammlung an einem anderen Ort liegt.
* **Deno-Pfad (`looki.py`):** In `ydl_opts` ist `'deno': {'path': '/home/andre/.deno/bin/deno'}` hinterlegt – passe diesen Pfad an dein System an oder entferne den `js_runtimes`-Block, falls `deno` nicht genutzt wird.
* **Genius API Key (`fetch_artist_data.py`):** Hinterlege deinen eigenen API-Key unter `GENIUS_API_KEY` (sollte der Standard-Key einmal ablaufen oder zurückgesetzt werden).

---

## 4. Module & Usage im Detail

### 📥 `looki.py` – MP3-Album-Downloader & ID3-Tagger
Liest eine `albums.csv` aus dem Projektverzeichnis, lädt komplette YouTube-Playlists als MP3s herunter, nummeriert Tracks (`001 - ...`), setzt vollständige ID3-Tags samt eingebettetem Cover und überspringt bereits heruntergeladene Alben intelligent.

* **CSV-Format (`albums.csv`):**
  ```csv
  artist,album_name,year,url,genre
  "Metallica","Master of Puppets",1986,"https://youtube.com/playlist?list=...","Metal"
  "Bad Bunny","Un Verano Sin Ti",2022,"https://youtube.com/playlist?list=...","Reggaeton"
  ```
* **Aufruf:**
  ```bash
  python looki.py
  ```
* **Output:** `Musik/<Künstler>/<Album>/001 - Songtitel.mp3`

---

### 🎙️ `tipsy.py` – Mehrsprachige Transkription, Lyrics & Übersetzung
Erkennt Sprachen durch Multi-Point-Sampling sowie pro Segment (ideal für bilinguale Songs und Konzerte) mithilfe von Whisper, übersetzt optional per GoogleTranslator und bettet reine Lyrics als `USLT`-Tag direkt in MP3-Dateien ein.

* **Aufruf:**
  ```bash
  python tipsy.py <datei_oder_ordner> [zielsprache] [modellgroesse]
  ```
* **Beispiele:**
  ```bash
  python tipsy.py song.mp3 en medium
  python tipsy.py konzert.mp4 de
  python tipsy.py ~/Musik/Künstler/Album/ es
  ```
* **Output:**
  * Für Audio: `.LYRICS.txt`, `.lrc` (zeitstempel-synchronisiert) sowie eingebetteter MP3-`USLT`-Tag
  * Für Video: `.<lang>.srt` (Untertitel) und `.TRANSCRIPT.txt`

---

### 💬 `arty.py` – Lokaler RAG-Chatbot mit dem Künstler
Der Haupt-Orchestrator für den Künstler-Chat. Prüft, ob `<Künstler>/_ki_wissen` bereits Textdaten enthält. Falls nicht, startet er automatisch die Datensammlung und öffnet danach eine interaktive Chat-Session mit einem lokalen LLM (`llama3.2:3b`) in der Ich-Perspektive des Künstlers.

* **Aufruf:**
  ```bash
  python arty.py ~/Musik/Miley\ Cyrus/
  ```
* **Zugehörige Submodule (können auch standalone gestartet werden):**
  * **`fetch_artist_data.py`**: Lädt bis zu 30 Top-Lyrics (Genius), die englische Wikipedia-Biografie und bis zu 5 YouTube-Interviews. Fehlen bei einem Video Text-Untertitel, wird automatisch `tipsy.py` für die lokale Audio-Transkription & Übersetzung ausgelöst.
    ```bash
    python fetch_artist_data.py ~/Musik/Miley\ Cyrus/
    ```
  * **`artist_chat.py`**: Indiziert alle `.txt`-Dateien in `_ki_wissen` mittels `BAAI/bge-small-en-v1.5`, lädt benötigte NLTK-Daten nach und startet die Konversation (`exit` zum Beenden).
    ```bash
    python artist_chat.py ~/Musik/Miley\ Cyrus/
    ```

> **Eigene Materialien ergänzen:** Du kannst jederzeit eigene `.txt`-Dateien (UTF-8), Fan-Notizen oder weitere Interviews in `~/Musik/<Künstler>/_ki_wissen/` (oder Unterordner) legen – sie werden beim nächsten Start automatisch mitindiziert.

---

### 🕸️ `smiley.py` – Philosophie- & Ähnlichkeits-Netzwerk (Gephi)
Scannt alle Künstlerordner in deinem Musikverzeichnis, die einen `_ki_wissen`-Ordner besitzen. Extrahiert per Ollama einen philosophischen Archetyp, die Grundhaltung (`stance_axis`) sowie Top-Themen, speichert die Ergebnisse inkrementell in einem Cache und berechnet über Kosinus-Ähnlichkeit (`BAAI/bge-small-en-v1.5`) und gemeinsame Themen Verknüpfungen zwischen deinen Künstlern.

* **Aufruf:**
  ```bash
  python smiley.py
  ```
* **Output:**
  * `artist_philosophies_cache.json` (inkrementeller Zwischenspeicher)
  * `music_philosophers_map.gexf` (Netzwerk-Datei zum direkten Öffnen und Visualisieren in **Gephi**)

---

## 5. Typischer Praxis-Ablauf

1. **Musik holen:** Alben in `albums.csv` eintragen und `python looki.py` starten.
2. **Lyrics einbetten:** `python tipsy.py ~/Musik/Künstler/Album/ en` über die neuen Tracks laufen lassen.
3. **Mit dem Künstler sprechen:** `python arty.py ~/Musik/Künstler/` aufrufen – beim ersten Start wird `_ki_wissen` automatisch befüllt, danach startet der Chat sofort.
4. **Verbindungen entdecken:** Sobald mindestens 2 Künstler über `_ki_wissen` verfügen, `python smiley.py` ausführen und `music_philosophers_map.gexf` in **Gephi** erkunden.
