# 🎶 Music AI Suite

**Dein 100 % lokales, datenschutzfreundliches Ökosystem für Musiksammlung, Lyrics-Transkription, Künstler-KI und Musikphilosophie.**

🔗 **Repository:** [github.com/andre-renis/music-ai-suite](https://github.com/andre-renis/music-ai-suite)

Die **Music AI Suite** verwandelt einen Musikordner auf deiner Festplatte in eine lokale Wissens- und Forschungsdatenbank. Sie lädt Alben herunter, transkribiert und übersetzt Lyrics, ermöglicht Chats mit Künstlern und kartiert deren „Love-Axis“ für **Gephi**, d.h. der persönliche Umgang mit Entäuschung von Liebe. (Nur wenige Künstler schreiben über die 'glückliche' Zeit, meist ist es die pastens perspective.) Diese Love-Axis des Künstlers wird verbunden und interaktiv dargestellt/gewichtet mit der Axis der anderen Künstler deiner Sammlung. Die Möglichkeiten der Auswertung der strukturierten, wissenschaftlichen Datensammlung sind vielfältig. 

## 🗺️ Die Werkzeuge & der Workflow im Überblick

Der geplante Ablauf verbindet vier Hauptwerkzeuge. Er ist noch nicht vollständig automatisiert: Einige Übergaben und Arbeitsschritte erfolgen manuell.

### 1. `looki.py` – Alben vorbereiten und herunterladen

Liest `albums.csv` und lädt die eingetragenen YouTube-Playlists als getaggte MP3s herunter. Auf Wunsch erzeugt es mit `--generate` eine Vorschlagsdatei `albums_generated.csv`; die Vorschläge werden geprüft und bei Bedarf manuell nach `albums.csv` übernommen. Die Alben dienen Experementier- bzw, Testzwecken. Die max. Quality (leider eher selten) von yt-dlp liegt bei 192kb/s, das ist gerade mal die Hälfte von guten (384kb/s) mp3's, also LP/CD rips oder official downloads.

Looki kann dir eine `albums_generated.csv` erstellen zu beliebigen Themen. Most iconic metal records. Best reggae albums of all times. Worst albums from The Rolling Stones etc. Dafür wird Youtube durchsucht, nach URL's mit _playlist=._ 


_Fun facts: Jedes Smartphone nicht älter als ca. 20 Jahre hat die gleiche Klangqualität wie das neueste Modell. Gute Kopfhörer hat auch nicht der derzeitige Markt erst erfunden. Kabel klingen weit besser als bluetooth._    


![looki](screens/looki.png)


### 2. `tipsy.py` – Lyrics bearbeiten

Verarbeitet Musikdateien oder Videos, sucht verfügbare Lyrics und transkribiert bei Bedarf lokal mit Whisper. Lyrics und Übersetzungen können in Dateien und MP3-Tags gespeichert werden. Das zugrunde liegende lokale Sprachmodell, whisper, unterstützt **99+ Sprachen** und Idiome. Tipsy benötigt für flüssiges Arbeiten viel CPU/GPU und RAM. Funktioniert je nach modell auch auf schwächeren Rechnern, dauert aber bei vielen Alben (overnight processes).


![tipsy](screens/tipsy.png)


### 3. `arty.py` – Künstlerwissen und Chat

Nimmt einen Künstlerordner entgegen. Wenn dort noch keine Text-Wissensbasis liegt, sammelt `arty.py` Lyrics, Wikipedia-Biografie und YouTube-Interviews in `<Künstler>/_ki_wissen/` und startet anschließend den lokalen Künstler-Chat. Dabei nutzt es `fetch_artist_data.py` zum Sammeln und `artist_chat.py` für den Chat; bei Interviews ohne Untertitel kann der Sammler `tipsy.py` zur Transkription verwenden. Derzeit werden die top5 interviews auf YT verwendet. Die Anzahl kann man in `arty.py` auch erhöhen.


![arty](screens/arty..png)


### 4. `smiley.py` – Daten auswerten

Liest die `_ki_wissen/`-Ordner der Künstler aus, erstellt pro Künstler ein Kompass-Profil (LOVE.AXIS) und exportiert unter anderem eine CSV sowie ein Netzwerk aller Künstler deiner Sammlung für **Gephi**.

> **Aktueller Stand der Integration:** Die Werkzeuge bilden noch keine gemeinsame Pipeline. `tipsy.py` sammelt Lyrics, `looki.py` schreibt vorhandene Lyrics in MP3-Tags. Diese Daten werden derzeit weder von `tipsy.py` noch von `arty.py` automatisch weiterverwendet. `arty.py` sammelt Künstlerwissen separat aus Lyrics, Wikipedia und YouTube-Interviews. Die Schritte zwischen den Werkzeugen startest du manuell.

Die Grafik zeigt Main und secondary Axis für sieben Künstler, deren Zusammenhang, interaktiv 3D.
Die LOVE.AXIS muss bei jeder Veränderung neu durch das Material gehen. 


![smiley](screens/simley.png
)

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
_Hinweis: Dauert (nur einmal) je nach Modell, mehrere GB's_ 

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
   
   # 1. Für Downloader & Transkription (looki, tipsy)
   pip install yt-dlp mutagen requests openai-whisper deep-translator langdetect musicbrainzngs
   
   # 2. Für Künstler-Chat & Liebes-Kompass (arty mit Hilfsmodulen, smiley)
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
| **`smiley.py`** | `MUSIC_BASE_DIR` (ca. Zeile 178) | `Path("/home/andre/Musik")` | Ebenfalls auf deinen einheitlichen Musikordner anpassen. | 

Für Songtexte von Genius benötigt `fetch_artist_data.py` einen API-Key. Hinterlege ihn
nicht im Code und nicht in diesem Repository, sondern nur in der Umgebungsvariable
`GENIUS_API_KEY`:

```bash
export GENIUS_API_KEY="dein_neuer_genius_token"
```

In Windows PowerShell:

```powershell
$env:GENIUS_API_KEY = "dein_neuer_genius_token"
```

Einen eigenen Client Access Token erhältst du unter
[genius.com/api-clients](https://genius.com/api-clients). Wenn der Key fehlt, werden
Genius-Texte übersprungen; die übrigen Künstlerdaten können weiterhin geladen werden.

## 📂 3. So sieht deine Ordnerstruktur aus

Wenn du die Skripte nutzt, entsteht automatisch diese übersichtliche Struktur:

```text
Musik/
└── Miley Cyrus/                         <-- Künstlerordner
    ├── Endless Summer Vacation/         <-- Albumordner (von looki.py)
    │   ├── 001 - Flowers.mp3            <-- Mit ID3-Tags, Cover & eingebetteten Lyrics
    │   ├── 001 - Flowers.LYRICS.txt     <-- Reiner Songtext (von tipsy.py)
    │   ├── 001 - Flowers.lrc            <-- Zeitstempel-Lyrics (von tipsy.py)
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

Vorschläge kannst du lokal mit Ollama oder optional online mit Gemini erzeugen. Standardmäßig schreibt `looki.py` sie nach `albums_generated.csv`; prüfe die Einträge und übernimm passende Zeilen manuell nach `albums.csv`.

```bash
python looki.py --generate "Top 3 albums from Doja Cat"
```

Die Modi `--generate` und `--fill-missing-urls` schließen sich gegenseitig aus: `--generate` erzeugt eine Vorschlagsdatei, `--fill-missing-urls` ergänzt leere URLs in `albums.csv` und beendet das Programm. Beide Modi starten keine Downloads.

| Option | Wirkung | Beispiel / Hinweise |
| --- | --- | --- |
| `-h`, `--help` | Zeigt alle Optionen an. | `python looki.py --help` |
| `--generate "ANFRAGE"` | Erstellt Albumvorschläge in einer CSV. Playlist-URLs werden mit der YouTube Data API gesucht, wenn ein YouTube API-Key verfügbar ist. | `--generate "Top 3 albums from Joan Osborne"` |
| `--provider {ollama,gemini}` | Wählt den Vorschlagsdienst; Standard ist das lokale Ollama. | `--provider gemini` sendet die Anfrage an Googles Gemini API. |
| `--ollama-model MODELL` | Wählt das Ollama-Modell. | `--ollama-model llama3.1:8b` |
| `--gemini-model MODELL` | Wählt das Gemini-Modell; Standard ist `gemini-4-hydrogen`. Bei HTTP 503 wird einmal erneut versucht und anschließend `gemini-3.6-flash` als Fallback verwendet. | `--gemini-model gemini-3.6-flash` |
| `--output DATEI` | Legt die Ausgabedatei für `--generate` fest. Eine vorhandene Zieldatei wird überschrieben. | `--output joan_osborne.csv` |
| `--fill-missing-urls` | Sucht mit der YouTube Data API nach URLs für leere `url`-Felder in `albums.csv`. Vorhandene URLs bleiben unverändert; ohne sicheren Treffer bleibt das Feld leer. Danach beendet sich das Programm, ohne Downloads zu starten. | Benötigt `YOUTUBE_API_KEY` als Umgebungsvariable oder in `~/.config/looki/youtube_api_key`. |

Für Gemini brauchst du einen API-Key aus [Google AI Studio](https://aistudio.google.com/apikey), den du als Umgebungsvariable setzt:

```bash
export GEMINI_API_KEY="dein_api_key"
python looki.py --generate "Top 3 albums from Joan Osborne" --provider gemini
```

Das Modell `gemini-4-hydrogen` ist laut aktueller [Google-Preisliste](https://ai.google.dev/gemini-api/docs/pricing) im kostenlosen Tarif verfügbar; es gelten modellabhängige Limits. Gemini kann weiterhin falsche Albumangaben vorschlagen; prüfe daher Titel und Playlist-URLs vor dem Download. Besser ist das manuelle heraussuchen der korrekten URLs. 

*Bereits heruntergeladene Alben werden beim nächsten Durchlauf automatisch erkannt und übersprungen.*

### 2️⃣ `tipsy.py` – Lyrics finden, transkribieren & übersetzen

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

### 3️⃣ `arty.py` - Chat with your artist

`arty.py` ist der reguläre Einstiegspunkt. Es nutzt `fetch_artist_data.py` zum Aufbau der Wissensbasis und `artist_chat.py` zum Start des Chats. Die Hilfsmodule können bei Bedarf auch einzeln ausgeführt werden.

`fetch_artist_data.py` lädt für einen Künstlerordner bis zu 30 Songtexte (Genius), die englische Wikipedia-Biografie sowie bis zu 5 YouTube-Interviews herunter. Hat ein Interview keine Text-Untertitel, nutzt das Modul automatisch `tipsy.py` (Whisper), um die Audiospur lokal zu transkribieren und ins Englische zu übersetzen.

```bash
# Wichtig: Als Argument wird der Pfad zum Künstlerordner übergeben!
python fetch_artist_data.py "/home/dein_name/Musik/Ariana Grande"
```

`artist_chat.py` liest die Texte aus `<Künstler>/_ki_wissen/` ein, erstellt einen lokalen Vektor-Index (`BAAI/bge-small-en-v1.5`) und verbindet sich mit **Ollama** (`llama3.2:3b`). Normalerweise startest du diesen Chat über `arty.py`.

Liest alle Texte aus `<Künstler>/_ki_wissen/` ein, erstellt einen lokalen Vektor-Index (`BAAI/bge-small-en-v1.5`) [(Retrieval-Augmented Generation (RAG))](https://de.wikipedia.org/wiki/Retrieval-Augmented_Generation) und verbindet sich mit **Ollama** (`llama3.2:3b`). Du kannst nun Fragen zu Songs, Interviews oder der Biografie stellen – der Künstler antwortet in der Ich-Perspektive.

```bash
# Voraussetzung: 'ollama serve' läuft im Hintergrund
python artist_chat.py "/home/dein_name/Musik/Ariana Grande"
```

*(Beenden des Chats mit `exit`, `quit` oder `q`.)*

### 4️⃣ `smiley.py` – Artist-Mindset-Analysis & Gephi-Artists-Network

`smiley.py` untersucht die Wissensbasen all deiner Künstler unter einer philosophischen Leitfrage: *Wie gehen Popsongs mit der Desillusionierung von Liebe um?*
Jeder Künstler wird auf der Hauptachse **`love_compass`** eingeordnet (**`Idolatrie`**, **`Glaube`** oder **`Entzug`**) sowie nach Facetten wie `ex_stance`, `conflict_style` und kontrollierten `ethical_practices` profiliert.

```bash
# Alle Künstler mit _ki_wissen analysieren & Gephi-Graph + CSV bauen:
python smiley.py

# Nur einen bestimmten Künstler analysieren:
python smiley.py --artist "Robbie Williams"

# Einen einzelnen Song isoliert testen (ohne Künstler-Durchschnitt):
python smiley.py --song "Angels" --artist "Robbie Williams"
# Main-Axis von Angels sollte 'Glaube' sein auch wenn das Künstlerprofil 'Entzug' (Entsagung) herausfiltert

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

* **Langsame Verarbeitung bei `tipsy.py` oder `smiley.py`:** Ohne NVIDIA-Grafikkarte (CUDA) laufen Whisper und die lokalen Embeddings auf dem Prozessor (CPU). Das funktioniert problemlos, braucht bei vielen Alben oder dem `medium`-Modell aber etwas Geduld. Je mehr GPU/TPU desto größere Modelle können verwendet werden (Bedarf der Anpassung jeweils). 

* **Künstler wird von `smiley.py` nicht gefunden:** Prüfe, ob im Künstlerordner bereits der Unterordner `_ki_wissen` existiert (wird durch `fetch_artist_data.py` angelegt).

## 💖 Credits & Widmungen

© Berlin 2026 **André Renis**

* **`looki.py`** – *Dedicated to artista Young Miko, her [classy](https://youtu.be/cD5T1Y4b7wA?si=nQhcY_k6VzIyXIjS) saying "looki" 🎵* 

* **`tipsy.py`** – *Dedicado a la belleza de la música de [Nicki Nicole](https://youtu.be/kh1sF-sbkbw?si=Lc9zmRxETImM4Yk9) 🎤 – ¡Viva la música sin fronteras! 🌎*

* **`arty.py`** – *Dedicated to 'nomen est omen' Ariana Grande (["State of Mind"](https://youtu.be/ffxKSjUwKdU?si=jt1JgWGrIvQ8Xh8s))✨*

* **`smiley.py`** – *Dedicated to the incredible works of Miley Cyrus ([Let's Dance (?!)](https://youtu.be/PqFYaR7XB9M?si=KZ8CUg-OValGKTnB)) 💖*

**AI assistance** – Copilot, DeepSeek and Gemini