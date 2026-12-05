# 🎶 Music AI Suite

**Dein 100 % lokales, datenschutzfreundliches Ökosystem für Musiksammlung, Lyrics-Transkription, Künstler-KI und Musikphilosophie.**

🔗 **Repository:** [github.com/andre-renis/music-ai-suite](https://github.com/andre-renis/music-ai-suite)

Die **Music AI Suite** verwandelt einen einfachen Musikordner auf deiner Festplatte in eine interaktive Wissens- und Forschungsdatenbank. Statt Songs nur abzuspielen, lädt die Suite Alben herunter, bettet mehrsprachige Songtexte ein, sucht digitale CD-Booklets, lässt dich direkt mit deinen Lieblingskünstlern chatten und kartiert über alle Künstler hinweg deren „Liebes-Kompass“ für die Visualisierung in **Gephi**.

## 🗺️ Die Werkzeuge & der Workflow im Überblick

Alle Skripte arbeiten auf derselben, sauberen Ordnerstruktur (`Musik/<Künstler>/<Album>/`) und erweitern jeden Künstler um einen eigenen lokalen Wissensordner (`_ki_wissen/`):

1. **`looki.py` (Musik-Downloader & Tagger):** Liest eine `albums.csv`, lädt komplette YouTube-Playlists als MP3s herunter, nummeriert Tracks (`001 - ...`) und bettet vollständige ID3-Tags samt Cover-Art ein.

2. **`import_booklets.py` (Booklet-Finder):** Durchsucht das Internet Archive (`archive.org`) automatisch nach passenden digitalen CD-Booklets (`booklet.pdf`) für alle Alben in deiner Sammlung.

3. **`tipsy.py` (Lyrics-Lookup, Whisper-Transkription & Übersetzung):** Prüft bei Audio-Dateien zuerst blitzschnell Online-Datenbanken (**LRCLIB** + **MusicBrainz**). Falls dort nichts liegt (oder bei Konzert-Videos), transkribiert es lokal per **OpenAI Whisper**, erkennt Sprachwechsel pro Zeile, übersetzt optional und bettet die Lyrics direkt in die MP3-Datei (`USLT`-Tag) ein.

4. **`fetch_artist_data.py` (Wissens-Sammler):** Baut den Ordner `<Künstler>/_ki_wissen/` auf. Es lädt Top-Songtexte von **Genius**, die Biografie von **Wikipedia** sowie **YouTube-Interviews** (inklusive automatischem `tipsy.py`-Whisper-Fallback, falls ein Interview keine Text-Untertitel hat).

5. **`artist_chat.py` / `arty.py` (Künstler-Chatbot):** Indiziert das gesammelte Wissen aus `_ki_wissen/` lokal und lässt dich per **Ollama** (`llama3.2:3b`) im Terminal direkt in der Ich-Perspektive mit dem Künstler chatten.

6. **`smiley.py` (Love-Compass & Gephi-Netzwerk):** Analysiert die Texte deiner Künstler als Moralphilosoph der Liebe (`Idolatrie` – `Glaube` – `Entzug`), speichert ein Profil (`compass.json`) pro Künstler und exportiert sowohl eine CSV-Tabelle als auch ein fertig verknüpftes Netzwerk (`relationship_compass_map.gexf`) für **Gephi**.

## 🛠️ 1. Schritt-für-Schritt-Installation (Für Einsteiger)

### Schritt A: Externe System-Programme installieren

Damit Audio/Video umgewandelt und lokale KI-Modelle ausgeführt werden können, installiere zuerst diese zwei kostenlosen Programme auf deinem Rechner:

1. **FFmpeg** (zuständig für MP3-Umwandlung und Audio-Extraktion aus Videos):

   * **Linux (Ubuntu / Debian):**

     ```bash
     sudo apt update && sudo apt install -y ffmpeg
     ```

   * **macOS (mit Homebrew):**

     ```bash
     brew install ffmpeg
     ```

   * **Windows (mit Chocolatey oder Winget):**

     ```powershell
     winget install Gyan.FFmpeg
     ```

2. **Ollama** (führt das lokale Sprachmodell `llama3.2:3b` auf deinem PC aus):

   * Lade Ollama von [ollama.com](https://ollama.com) herunter und installiere es.

   * Öffne ein Terminal, starte den Ollama-Dienst und lade das benötigte Sprachmodell herunter:

     ```bash
     ollama serve
     ollama pull llama3.2:3b
     ```

### Schritt B: Repository klonen & virtuelle Umgebung (`venv`) einrichten

Eine virtuelle Umgebung (`venv`) sorgt dafür, dass alle Python-Pakete sauber in einem eigenen Projektordner landen und dein restliches System nicht durcheinanderbringen.

1. **Repository herunterladen:**

   ```bash
   git clone https://github.com/andre-renis/music-ai-suite.git
   cd music-ai-suite
   ```

2. **Virtuelle Umgebung erstellen und aktivieren:**

   * **Linux / macOS:**

     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

   * **Windows (PowerShell):**

     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```

   *(Du erkennst an dem `(.venv)` am Anfang deiner Terminal-Zeile, dass die Umgebung aktiv ist.)*

3. **Python-Bibliotheken installieren:**

   ```bash
   pip install --upgrade pip
   
   # 1. Für Downloader, Booklet-Import & Transkription (looki, import_booklets, tipsy)
   pip install yt-dlp mutagen requests openai-whisper deep-translator langdetect musicbrainzngs
   
   # 2. Für Wissens-Sammler, Künstler-Chat & Liebes-Kompass (fetch_artist_data, artist_chat, smiley)
   pip install llama-index-core llama-index-embeddings-huggingface llama-index-llms-openai-like nltk networkx numpy scikit-learn sentence-transformers lyricsgenius wikipedia youtube-transcript-api
   ```

> **💡 Tipp für VS Code Nutzer:** Öffne den Ordner mit `code .`, drücke `Strg + Shift + P` (macOS: `Cmd + Shift + P`), wähle **Python: Select Interpreter** und klicke auf `./.venv/bin/python`.

## ⚙️ 2. Wichtig: Feste Pfade & API-Keys vor dem ersten Start anpassen!

Da die Skripte ursprünglich auf einem Linux-System entwickelt wurden, stehen an einigen Stellen noch feste Pfade (`/home/andre/...`) im Code. **Passe diese Stellen vor dem ersten Start an deinen eigenen Benutzernamen und Ordner an:**

| Datei | Zeile / Variable | Aktueller Standardwert | Was du anpassen musst | 
| ----- | ----- | ----- | ----- | 
| **`looki.py`** | `music_base_dir` (ca. Zeile 114) | `"/home/andre/Musik/"` | Dein gewünschter Zielordner für Musik (z. B. `"/home/DEIN_NAME/Musik/"` oder `"C:/Users/DEIN_NAME/Music/"`). | 
| **`looki.py`** | `js_runtimes` -> `deno` (ca. Zeile 221) | `'/home/andre/.deno/bin/deno'` | Falls du kein `deno` installiert hast, **lösche** den Block `'js_runtimes': { ... },` einfach aus `ydl_opts` oder passe den Pfad an. | 
| **`looki.py`** | Zeile 1 (Shebang) | `#!/home/andre/repositories/...` | Kein Problem beim Aufruf über `python looki.py`. Wenn du `./looki.py` direkt ausführst, durch `#!/usr/bin/env python3` ersetzen. | 
| **`import_booklets.py`** | `music_base_dir` (Zeile 4) | `"/home/andre/Music"` | Auf denselben Musikordner wie in `looki.py` setzen (Achtung: Schreibweise `Musik` vs. `Music` angleichen!). | 
| **`smiley.py`** | `MUSIC_BASE_DIR` (ca. Zeile 178) | `Path("/home/andre/Musik")` | Ebenfalls auf deinen einheitlichen Musikordner anpassen. | 
| **`fetch_artist_data.py`** | `GENIUS_API_KEY` (Zeile 27) | *(Hinterlegter Key)* | Falls das Rate-Limit erreicht wird, hole dir kostenlos unter [genius.com/api-clients](https://genius.com/api-clients) einen eigenen Client Access Token und trage ihn hier ein. | 

## 📂 3. So sieht deine Ordnerstruktur aus

Wenn du die Skripte nutzt, entsteht automatisch diese übersichtliche Struktur:

```text
Musik/
└── Miley Cyrus/                         <-- Künstlerordner
    ├── Endless Summer Vacation/         <-- Albumordner (von looki.py)
    │   ├── 001 - Flowers.mp3            <-- Mit ID3-Tags, Cover & eingebetteten Lyrics
    │   ├── 001 - Flowers.LYRICS.txt     <-- Reiner Songtext (von tipsy.py)
    │   ├── 001 - Flowers.lrc            <-- Zeitstempel-Lyrics (von tipsy.py)
    │   └── booklet.pdf                  <-- CD-Booklet (von import_booklets.py)
    └── _ki_wissen/                      <-- Wissensbasis für Chat & Kompass
        ├── wikipedia_biography.txt      <-- Biografie (von fetch_artist_data.py)
        ├── compass.json                 <-- Liebes-Kompass-Profil (von smiley.py)
        ├── lyrics/                      <-- Top-Songtexte von Genius
        │   └── Flowers.txt
        └── interviews/                  <-- Transkribierte YouTube-Interviews
            └── yt_xyz123_Interview.txt
```

## 🚀 4. Alle Module & Befehle im Detail

### 1️⃣ `looki.py` – Alben aus YouTube-Playlists herunterladen

Trage deine gewünschten Alben in die Datei `albums.csv` im Projektordner ein:

```csv
artist,album_name,year,url,genre
"Metallica","Master of Puppets",1986,"https://youtube.com/playlist?list=...","Metal"
"Bad Bunny","Un Verano Sin Ti",2022,"https://youtube.com/playlist?list=...","Reggaeton"
```

Starte danach den Download:

```bash
python looki.py
```

*Bereits heruntergeladene Alben werden beim nächsten Durchlauf automatisch erkannt und übersprungen.*

### 2️⃣ `import_booklets.py` – CD-Booklets (PDF) ergänzen

Durchsucht `archive.org` für jeden Künstler- und Albumordner in deinem Musikverzeichnis nach offiziellen PDF-Booklets und speichert sie als `booklet.pdf` direkt im jeweiligen Albumordner:

```bash
python import_booklets.py
```

### 3️⃣ `tipsy.py` – Lyrics finden, transkribieren & übersetzen

Verarbeitet einzelne Audio-/Videodateien oder rekursiv ganze Musikordner. Bei Audiodateien wird zuerst online auf **LRCLIB** nach synchronisierten Lyrics gesucht (inklusive Metadaten-Abgleich über **MusicBrainz**). Nur wenn online nichts existiert – oder bei Videos – startet das lokale **Whisper**-Modell.

```bash
# Syntax:
python tipsy.py <datei_oder_ordner> [zielsprache] [whisper_modell] [--force-whisper]

# Beispiele:
python tipsy.py song.mp3                          # Online-Lyrics / Whisper ohne Übersetzung
python tipsy.py song.mp3 en medium               # Mit Übersetzung ins Englische
python tipsy.py konzert.mp4 de                   # Video transkribieren & ins Deutsche übersetzen (.srt + .TXT)
python tipsy.py /home/dein_name/Musik/ es        # Ganzen Musikordner verarbeiten & ins Spanische übersetzen
python tipsy.py song.mp3 en medium --force-whisper  # Online-Datenbank überspringen & Whisper erzwingen
```

### 4️⃣ `fetch_artist_data.py` – Wissensbasis (`_ki_wissen`) aufbauen

Lädt für einen Künstlerordner bis zu 30 Songtexte (Genius), die englische Wikipedia-Biografie sowie bis zu 5 YouTube-Interviews herunter. Hat ein Interview keine Text-Untertitel, nutzt das Skript automatisch `tipsy.py` (Whisper), um die Audiospur lokal zu transkribieren und ins Englische zu übersetzen.

```bash
# Wichtig: Als Argument wird der Pfad zum Künstlerordner übergeben!
python fetch_artist_data.py "/home/dein_name/Musik/Miley Cyrus"
```

### 5️⃣ `artist_chat.py` (ARTY) – Direkt mit dem Künstler chatten

Liest alle Texte aus `<Künstler>/_ki_wissen/` ein, erstellt einen lokalen Vektor-Index (`BAAI/bge-small-en-v1.5`) und verbindet sich mit **Ollama** (`llama3.2:3b`). Du kannst nun Fragen zu Songs, Interviews oder der Biografie stellen – der Künstler antwortet in der Ich-Perspektive.

```bash
# Voraussetzung: 'ollama serve' läuft im Hintergrund
python artist_chat.py "/home/dein_name/Musik/Miley Cyrus"
```

*(Beenden des Chats mit `exit`, `quit` oder `q`.)*

### 6️⃣ `smiley.py` – Der „Love-Compass“ & Gephi-Netzwerk

`smiley.py` untersucht die Wissensbasen all deiner Künstler unter einer philosophischen Leitfrage: *Wie gehen Popsongs mit der Desillusionierung von Liebe um?*
Jeder Künstler wird auf der Hauptachse **`love_compass`** eingeordnet (**`Idolatrie`**, **`Glaube`** oder **`Entzug`**) sowie nach Facetten wie `ex_stance`, `conflict_style` und kontrollierten `ethical_practices` profiliert.

```bash
# Alle Künstler mit _ki_wissen analysieren & Gephi-Graph + CSV bauen:
python smiley.py

# Nur einen bestimmten Künstler analysieren:
python smiley.py --artist "Robbie Williams"

# Einen einzelnen Song isoliert testen (ohne Künstler-Durchschnitt):
python smiley.py --song "Angels" --artist "Robbie Williams"

# Nur den aktuellen Zwischenstand im Terminal anzeigen:
python smiley.py --report

# Gesamt-Cache aus den einzelnen compass.json-Dateien neu zusammenbauen:
python smiley.py --rebuild
```

**Erzeugte Dateien:**

* `<Künstler>/_ki_wissen/compass.json` – Das dauerhafte Profil direkt beim Künstler.

* `relationship_compass_map.gexf` – Netzwerkdatei zum Öffnen und Visualisieren in [**Gephi**](https://gephi.org/) (Knoten = Künstler, Kanten = geteilte Praktiken, gleicher Kompass, thematische Nähe oder ethischer Kontrast).

* `artist_compass.csv` – Übersichtliche Tabelle für Excel, LibreOffice oder SQLite.

* `review_queue.json` – Künstler mit niedriger/mittlerer Konfidenz zur manuellen Prüfung.

## ❓ Häufige Stolpersteine (Troubleshooting)

* **`Connection refused` bei `artist_chat.py` oder `smiley.py`:** Ollama läuft noch nicht im Hintergrund. Öffne ein zweites Terminal und starte `ollama serve`.

* **`HTTP Error 403` bei `looki.py`:** YouTube blockiert vereinzelt Downloads ohne Anmeldung. Stelle sicher, dass `yt-dlp` aktuell ist (`pip install -U yt-dlp`).

* **Langsame Verarbeitung bei `tipsy.py` oder `smiley.py`:** Ohne NVIDIA-Grafikkarte (CUDA) laufen Whisper und die lokalen Embeddings auf dem Prozessor (CPU). Das funktioniert problemlos, braucht bei vielen Alben oder dem `medium`-Modell aber etwas Geduld.

* **Künstler wird von `smiley.py` nicht gefunden:** Prüfe, ob im Künstlerordner bereits der Unterordner `_ki_wissen` existiert (wird durch `fetch_artist_data.py` angelegt).

## 💖 Credits & Widmungen

© 2026 **André Renis**

* **`looki.py`** – *Dedicated to Young Miko, her saying "looki" 🎵*

* **`tipsy.py`** – *Dedicated to Nicki Nicole Music 🎤 – ¡Viva la música sin fronteras! 🌎*

* **`arty.py`** – *Dedicated to Ariana Grande ✨*

* **`smiley.py`** – *Dedicated to works of Miley Cyrus 💖*
