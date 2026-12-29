#!/usr/bin/env python3
"""
=============================================================================
SMILEY - Love compass of music
EROS - AGAPE - SOPHIA
Idolatrie - Glaube - Entzug
Dedicated to works of: Miley Cyrus 💖
=============================================================================
"""
"""
AUTOR:   André Renis & DeepSeek, Berlin 2026
ZWECK:   Kartiert, wie Popsongs mit der Desillusionierung von Liebe umgehen —
         nicht *ob* sie enttäuscht sind (das sind fast alle), sondern *was
         danach kommt*. Ergebnis ist ein interaktiver Gephi-fähiger Graph plus CSV.

-----------------------------------------------------------------------------
1. PHILOSOPHISCHE GRUNDLAGE (warum dieses Schema)
-----------------------------------------------------------------------------
Die westliche Kultur lehrt "den Einen" als einziges echtes Liebesmodell. Die
Statistik (Scheidungsraten, Resentiment, Frustration) ist nicht die Krankheit,
sondern das Symptom einer Überladung: Der "Eine" nimmt die Stelle Gottes ein.
Wenn er scheitert, hasst man ihn für sein Menschsein.

Die zentrale Frage ist daher nicht "Festhalten oder Loslassen?", sondern:

    WORAN HÄNGT DER GLAUBE — AM OBJEKT ODER AN DER FÄHIGKEIT ZU GLAUBEN?

Daraus ergibt sich die Main-Axis `love_compass` mit genau drei Werten:

  Idolatrie   Der Glaube hängt am Objekt. Scheitern wird zur Schuld.
              Folge: Ressentiment, "ich super, du scheisse".
              Die Statistik gewinnt, das Lied macht eine Pose daraus.

  Glaube      Der Glaube hängt an der Fähigkeit zu glauben. Das Du wechselt,
              der Glaube bleibt. ("Your faith was not without reason / you
              just get a new 'You'" — Robbie Williams, Angels)
              Das ist agape-fähig: der Verlust wird nicht zur Schuld.

  Entzug      Der Glaube wird aufgegeben, oft als Selbstschutz. Nicht
              automatisch unehrlich — kann ehrlicher sein als Idolatrie.
              Aber: "universal lieben" kann auch der bequemste Weg sein,
              nie wieder verletzlich zu werden.

Wichtig: "Wachsen" ist kein automatisches Gut. Maßstab ist TRAGFÄHIGKEIT
nach der Desillusionierung. Ein Lied, das die Erweiterung nur behauptet,
ohne die Last zu zeigen, ist genauso illusionär wie die Hochzeitsfantasie.

-----------------------------------------------------------------------------
2. DATENBANK-DENKE (Schema first, Freitext nie in Filterfeldern)
-----------------------------------------------------------------------------
Das Schema ist facettiert (inspiriert von Ranganathan's PMEST). Jede Achse
ist eine unabhängige Dimension mit kontrolliertem Vokabular. Der LLM füllt
aus, aber Werte werden gegen die Enums validiert und normalisiert.

  Main-Axis:      love_compass    {Idolatrie, Glaube, Entzug}
  Facetten:       love_scope      {Singular, Universal, Torn, Unknown}
                  ex_stance       {Graceful, Boundary-Setting, Confrontational,
                                   Bitter, Detached, Idealizing, Ambivalent}
                  conflict_style  {Truth-Telling, Forgiving, Withdrawing,
                                   Retaliating, Negotiating, Self-Protecting}
                  change_response {Accepting, Grieving, Resisting,
                                   Liberating, Blaming}
                  ethical_practices  Kontrollierte Schlüssel (siehe Liste unten)
  Lesetext:       compass_rule    Ein Satz. NICHT für Suche/Graph — nur zum Lesen.

Warum kein Freitext in den Filtern? Weil aus 50 Künstlern sonst 200
Schreibvarianten von "names harm without revenge" werden und keine
Joinbarkeit mehr existiert. Freitext gehört in `admired_behaviors` und
`condemned_behaviors` — das ist Kommentar, nicht Struktur.

-----------------------------------------------------------------------------
3. WORKFLOW
-----------------------------------------------------------------------------
  a) Scanne ~/Musik/*/_ki_wissen/
  b) Pro Künstler: Dokumente laden, Index bauen, mit Few-Shot-Prompt
     einen Profil-JSON extrahieren.
  c) Normalisieren: Enum-Werte gegen Vokabular prüfen, unbekannte
     Practices verwerfen, fehlende Werte auf Default setzen.
  d) Confidence prüfen: bei "low" landet der Eintrag in review_queue.json.
  e) Fingerprint einbetten (compass_rule + practices + stances) —
     NICHT die Lyrics selbst, sonst verschmutzen Klassenattribute den Vektor.
  f) Cache schreiben — pro Künstler in _ki_wissen/compass.json UND
     als Aggregat in artist_compass_cache_v2.json (für den Graph).
  g) Gephi-Graph bauen: Ähnlichkeit + geteilte Practices + optionale
     Kontrast-Kanten (Bitter ↔ Graceful).
  h) CSV exportieren für Excel/SQLite/whatever.

-----------------------------------------------------------------------------
4. FEW-SHOT-PRIMING (warum der Algorithmus "Be the One" nicht nach einem
   Song versteht — und warum das okay ist)
-----------------------------------------------------------------------------
Ein 3B-Modell ohne Beispiele taggt ambivalente Songs instabil. Deshalb
enthält der Prompt drei kompakte Muster (Idolatrie / Glaube / Entzug) als
Anker. Das ist kein Training, das ist Kontext. Bei niedriger Confidence
entscheidet der Mensch — Active Learning. Nach 10-15 Review-Songs ist die
Trefferquote deutlich besser.

Der Mensch hört Dua Lipas "Be the One" einmal und versteht. Der Algorithmus braucht
30 Songs für dasselbe Urteil — aber die 30 Songs ergeben ein statistisch
robusteres Künstlerprofil als jede Einzelklassifikation.

--song-Modus: Klassifiziert einen einzelnen Song isoliert (ohne Künstler-
Aggregat). Damit prüfst du, ob das Aggregat einen Ausreißer verschluckt.
Beispiel: "Angels" sollte im Einzelmodus 'Glaube' sein, auch wenn das
Künstlerprofil 'Entzug' sagt.

-----------------------------------------------------------------------------
5. EMBEDDINGS (e5-small, mit Prefix-Pflicht)
-----------------------------------------------------------------------------
Modell: intfloat/multilingual-e5-small (384 Dim., schnell, lokal).
E5 erwartet Prefixe:
    "query: "    für Suchanfragen
    "passage: "  für Dokumente/Fingerprints
Ohne Prefixe verliert das Modell spürbar Qualität. Gekapselt in
_embed_passage() / _embed_query().

Bekannte Einschränkung — Language Bias: Viele multilinguale Encoder
gruppieren Texte auch nach Sprache, nicht nur nach Bedeutung. Wenn deine
Wissensbasis gemischt DE/EN ist, kann das Ähnlichkeiten verzerren. Für
den Anfang: `language` als Metadatenfeld mitführen, später bei Bedarf
pro Sprache einen eigenen Index bauen.

-----------------------------------------------------------------------------
6. OUTPUTS
-----------------------------------------------------------------------------
  <Artist>/_ki_wissen/compass.json   Pro Künstler: das Kompass-Profil.
                                      Fakten gehören zum Künstler, nicht zum
                                      Skript. Überlebt Projekt-Umzüge.
  artist_compass_cache_v2.json       Aggregat aller Künstler (für den Graph).
                                      Wird aus den compass.json-Dateien
                                      materialisiert.
  review_queue.json                  Künstler mit Confidence "low"/"medium" —
                                      bitte prüfen. Auch im Künstlerordner
                                      gespiegelt.
  relationship_compass_map.gexf      Gephi-Graph (Knoten = Künstler, Kanten =
                                      geteilte Praxis / geteilter Kompass /
                                      thematische Nähe / ethischer Kontrast)
  artist_compass.csv                 Flache Tabelle für Excel/SQLite

-----------------------------------------------------------------------------
7. VORAUSSETZUNGEN
-----------------------------------------------------------------------------
  ollama serve
  ollama pull llama3.2:3b

  pip install llama-index-core llama-index-embeddings-huggingface \
              llama-index-llms-openai-like networkx scikit-learn \
              numpy sentence-transformers

-----------------------------------------------------------------------------
8. NUTZUNG
-----------------------------------------------------------------------------
  python smiley.py
  python smiley.py --artist "Robbie Williams"     # nur ein Künstler
  python smiley.py --song "Angels" --artist "Robbie Williams"
                                                   # Einzelsong prüfen
  python smiley.py --report                       # nur Cache-Zusammenfassung
  python smiley.py --threshold 0.72               # Ähnlichkeits-Schwelle
  python smiley.py --rebuild                      # Cache aus compass.json
                                                   # neu materialisieren

=============================================================================
"""

import argparse
import json
import re
import sys
from pathlib import Path

import networkx as nx
import numpy as np
from llama_index.core import (
    Settings,
    SimpleDirectoryReader,
    VectorStoreIndex,
)
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.openai_like import OpenAILike
from sklearn.metrics.pairwise import cosine_similarity


# ============================================================================
# KONSTANTEN
# ============================================================================

MUSIC_BASE_DIR = Path("/home/andre/Musik")
CACHE_FILE = Path("artist_compass_cache_v2.json")
REVIEW_FILE = Path("review_queue.json")
OUTPUT_GEXF = Path("relationship_compass_map.gexf")
OUTPUT_CSV = Path("artist_compass.csv")

PER_ARTIST_FILE = "compass.json"   # liegt in <Artist>/_ki_wissen/

SCHEMA_VERSION = 2
SIMILARITY_THRESHOLD = 0.74
CONTRAST_SIM_THRESHOLD = 0.66

EMBED_MODEL_NAME = "intfloat/multilingual-e5-small"


# --- Main-Axis --------------------------------------------------------------
LOVE_COMPASS = ["Idolatrie", "Glaube", "Entzug"]

# --- Facetten (kontrolliertes Vokabular) ------------------------------------
LOVE_SCOPE = ["Singular", "Universal", "Torn", "Unknown"]
EX_STANCE = [
    "Graceful", "Boundary-Setting", "Confrontational",
    "Bitter", "Detached", "Idealizing", "Ambivalent",
]
CONFLICT_STYLE = [
    "Truth-Telling", "Forgiving", "Withdrawing",
    "Retaliating", "Negotiating", "Self-Protecting",
]
CHANGE_RESPONSE = [
    "Accepting", "Grieving", "Resisting", "Liberating", "Blaming",
]

ETHICAL_PRACTICES = [
    "names_harm_without_revenge",
    "sets_boundary_calmly",
    "chooses_not_to_hurt_back",
    "accepts_people_change",
    "forgives_without_forgetting",
    "speaks_truth_to_closed_minds",
    "protects_own_dignity",
    "grieves_openly",
    "refuses_to_beg",
    "leaves_without_drama",
    "owns_own_mistakes",
    "calls_out_lies_directly",
    "keeps_tenderness_despite_betrayal",
    "rejects_idealized_fantasy",
    "chooses_distance_over_contempt",
]

CONFIDENCE_LEVELS = ["high", "medium", "low"]

STANCE_POLARITY = {
    "Graceful": +1, "Boundary-Setting": +1,
    "Confrontational": -1, "Bitter": -1,
    "Idealizing": 0, "Detached": 0, "Ambivalent": 0,
}


# --- Few-Shot-Anker ---------------------------------------------------------

FEW_SHOT_EXAMPLES = """
BEISPIELE FÜR love_compass (Muster, keine vollständigen Zitate):

[Idolatrie] — Der Glaube hängt am Objekt; Scheitern wird zur Schuld.
  Muster: "Ohne dich bin ich nichts / Ich hasse dich dafür, dass du gehst"
  Muster: "Du warst mein Glaube, jetzt bist du nur ein Mensch"
  → Ressentiment, Strafe, Strafe als Liebesbeweis.

[Glaube] — Der Glaube hängt an der Fähigkeit zu glauben; das Du wechselt.
  Muster: "Dein Glaube war nicht ohne Grund / Du bekommst nur ein neues Du"
  Muster: "Die Liebe war echt, der Mensch hat sich verändert, ich kann
           wieder lieben"
  → Der Verlust wird nicht zur Schuld; agape-fähig.

[Entzug] — Der Glaube wird aufgegeben, oft als Selbstschutz.
  Muster: "Ich brauche deine Liebe nicht, um ganz zu sein"
  Muster: "Ich habe die Tür endgültig geschlossen / Ich bin besser allein"
  → Nicht automatisch unehrlich; kann ehrlicher sein als Idolatrie.
"""


# ============================================================================
# HILFSFUNKTIONEN
# ============================================================================

def _norm_enum(value, allowed, default):
    if value is None:
        return default
    key = re.sub(r"[^a-z]", "", str(value).lower())
    for a in allowed:
        if re.sub(r"[^a-z]", "", a.lower()) == key:
            return a
    return default


def _extract_json(raw_text: str) -> dict:
    match = re.search(r"\{.*\}", raw_text, re.DOTALL)
    if not match:
        raise ValueError("Kein JSON in der Antwort gefunden.")
    return json.loads(match.group(0))


def _embed_passage(model, text: str) -> list:
    return model.get_text_embedding(f"passage: {text}")


def _embed_query(model, text: str) -> list:
    return model.get_text_embedding(f"query: {text}")


# ============================================================================
# PERSISTENZ — pro Künstler + Aggregat
# ============================================================================

def per_artist_path(artist_dir: Path) -> Path:
    """Pfad zur künstler-eigenen compass.json."""
    return artist_dir / "_ki_wissen" / PER_ARTIST_FILE


def save_artist_profile(artist_dir: Path, profile: dict):
    """Schreibt das Profil in den Künstlerordner. Daten gehören zum Künstler."""
    target = per_artist_path(artist_dir)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "_schema_version": SCHEMA_VERSION,
        "_artist": artist_dir.name,
        "profile": profile,
    }
    target.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"   💾 Profil gespeichert: {target}")


def load_artist_profile(artist_dir: Path) -> dict | None:
    """Liest das Profil aus dem Künstlerordner, wenn vorhanden."""
    target = per_artist_path(artist_dir)
    if not target.exists():
        return None
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    if data.get("_schema_version") != SCHEMA_VERSION:
        return None
    return data.get("profile")


def load_aggregate_cache() -> dict:
    """Lädt das Aggregat. Bei fehlendem/kaputtem Cache: leer starten."""
    if not CACHE_FILE.exists():
        return {}
    try:
        data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        print(f"⚠️  Aggregat '{CACHE_FILE}' korrupt — starte leer.")
        return {}
    if data.get("_schema_version") != SCHEMA_VERSION:
        print(
            f"⚠️  Aggregat-Schema {data.get('_schema_version')} != "
            f"{SCHEMA_VERSION}. Wird aus compass.json neu gebaut."
        )
        return {}
    return data.get("artists", {})


def save_aggregate_cache(artists: dict):
    payload = {"_schema_version": SCHEMA_VERSION, "artists": artists}
    CACHE_FILE.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def materialize_aggregate(artist_folders: list) -> dict:
    """Baut das Aggregat aus den compass.json-Dateien der Künstler neu auf.

    Nützlich nach manuellen Edits oder wenn der Aggregat-Cache verloren ging.
    """
    print("🔧 Materialisiere Aggregat aus compass.json-Dateien...")
    artists = {}
    for artist_dir in artist_folders:
        profile = load_artist_profile(artist_dir)
        if profile:
            artists[artist_dir.name] = profile
            print(f"   ✅ {artist_dir.name}")
        else:
            print(f"   ⏭️  {artist_dir.name} (keine compass.json)")
    save_aggregate_cache(artists)
    return artists


# ============================================================================
# ANALYSE — Künstler
# ============================================================================

def analyze_single_artist(artist_path: Path, embed_model) -> dict | None:
    knowledge_dir = artist_path / "_ki_wissen"
    if not knowledge_dir.exists():
        return None

    documents = SimpleDirectoryReader(
        str(knowledge_dir), recursive=True
    ).load_data()
    if not documents:
        return None

    index = VectorStoreIndex.from_documents(documents)
    query_engine = index.as_query_engine(
        similarity_top_k=10,
        response_mode="tree_summarize",
    )

    practices_list = ", ".join(ETHICAL_PRACTICES)
    prompt = (
        f"Du analysierst die Songs, Biografie und Interviews von "
        f"{artist_path.name} als Moralphilosoph:in der Liebe und Trennung.\n\n"
        f"{FEW_SHOT_EXAMPLES}\n"
        "Fokussiere NUR auf Beziehungen: Erwartung an große Liebe, "
        "Enttäuschung, Umgang mit Ex-Partnern, Lügen, Misstrauen, "
        "geschlossene Menschen, Veränderung von Menschen — und vor allem: "
        "welches Verhalten die Songs als RICHTIG oder FALSCH darstellen "
        "(ein ethischer Kompass).\n\n"
        "Antworte NUR mit gültigem JSON, kein Markdown, kein Kommentar. "
        "Schema:\n"
        "{\n"
        f'  "love_compass": "einer von: {", ".join(LOVE_COMPASS)}",\n'
        f'  "love_scope": "einer von: {", ".join(LOVE_SCOPE)}",\n'
        f'  "ex_stance": "einer von: {", ".join(EX_STANCE)}",\n'
        f'  "conflict_style": "einer von: {", ".join(CONFLICT_STYLE)}",\n'
        f'  "change_response": "einer von: {", ".join(CHANGE_RESPONSE)}",\n'
        '  "compass_rule": "EIN Satz: die Regel, die der Künstler für '
        'richtiges Handeln in Liebe und Trennung vorschlägt",\n'
        f'  "ethical_practices": ["wähle 2-5 exakte Schlüssel aus: '
        f'{practices_list}"],\n'
        '  "admired_behaviors": ["2-4 kurze Freitext-Beispiele für '
        'Verhalten, das die Songs preisen"],\n'
        '  "condemned_behaviors": ["2-4 kurze Freitext-Beispiele für '
        'Verhalten, das die Songs verurteilen"],\n'
        '  "topics": ["3-5 Themen wie Vertrauen, Eifersucht, Wachstum, '
        'Ehrlichkeit"],\n'
        '  "confidence": "einer von: high, medium, low",\n'
        '  "confidence_reason": "kurze Begründung, max. 1 Satz"\n'
        "}\n"
        "Wenn unsicher: wähle den nächstliegenden Enum-Wert und setze "
        "confidence auf 'low'. Erfinde keine Practices außerhalb der Liste."
    )

    response = query_engine.query(prompt)
    raw = str(response)

    try:
        profile = _extract_json(raw)
    except (ValueError, json.JSONDecodeError) as e:
        print(f"   ⚠️  JSON-Extraktion fehlgeschlagen: {e}")
        print(f"   Rohantwort (erste 300 Zeichen): {raw[:300]}")
        return None

    return _normalize_profile(profile, embed_model)


# ============================================================================
# ANALYSE — Einzelsong (gegen das Aggregat)
# ============================================================================

def analyze_single_song(artist_path: Path, song_title: str, embed_model) -> dict | None:
    """Klassifiziert einen einzelnen Song isoliert.

    Nützlich, um zu prüfen, ob das Künstler-Aggregat einen Ausreißer
    verschluckt. Beispiel: 'Angels' sollte einzeln 'Glaube' sein.
    """
    lyrics_dir = artist_path / "_ki_wissen" / "lyrics"
    if not lyrics_dir.exists():
        print(f"❌ Kein lyrics/-Ordner in {artist_path}")
        return None

    # Suche nach der Datei (Groß/Klein, exakt/enthält)
    candidates = list(lyrics_dir.glob("*.txt"))
    match = None
    for c in candidates:
        if c.stem.lower() == song_title.lower():
            match = c
            break
    if match is None:
        for c in candidates:
            if song_title.lower() in c.stem.lower():
                match = c
                break
    if match is None:
        print(f"❌ Song '{song_title}' nicht in {lyrics_dir} gefunden.")
        print(f"   Verfügbar: {', '.join(sorted(c.stem for c in candidates)[:10])} ...")
        return None

    print(f"🎵 Einzelsong-Analyse: '{match.stem}'")
    text = match.read_text(encoding="utf-8")

    # Kleiner Trick: Wir bauen einen Mini-Index mit nur diesem Song.
    # Damit ist der Kontext garantiert nur der eine Song.
    from llama_index.core import Document
    index = VectorStoreIndex.from_documents([Document(text=text)])
    query_engine = index.as_query_engine(similarity_top_k=1)

    practices_list = ", ".join(ETHICAL_PRACTICES)
    prompt = (
        f"Analysiere NUR diesen Song von {artist_path.name} als "
        "Moralphilosoph:in der Liebe. Fokussiere auf Beziehungen: "
        "Erwartung, Enttäuschung, Umgang mit Ex-Partnern, Lügen, "
        "Misstrauen, Veränderung — und welches Verhalten der Song als "
        "RICHTIG oder FALSCH darstellt.\n\n"
        f"{FEW_SHOT_EXAMPLES}\n"
        "Antworte NUR mit gültigem JSON (gleiches Schema wie beim Künstler):\n"
        "{\n"
        f'  "love_compass": "einer von: {", ".join(LOVE_COMPASS)}",\n'
        f'  "love_scope": "einer von: {", ".join(LOVE_SCOPE)}",\n'
        f'  "ex_stance": "einer von: {", ".join(EX_STANCE)}",\n'
        f'  "conflict_style": "einer von: {", ".join(CONFLICT_STYLE)}",\n'
        f'  "change_response": "einer von: {", ".join(CHANGE_RESPONSE)}",\n'
        '  "compass_rule": "EIN Satz",\n'
        f'  "ethical_practices": ["2-5 aus: {practices_list}"],\n'
        '  "admired_behaviors": ["2-4"], "condemned_behaviors": ["2-4"],\n'
        '  "topics": ["3-5"],\n'
        '  "confidence": "high|medium|low",\n'
        '  "confidence_reason": "1 Satz"\n'
        "}"
    )

    response = query_engine.query(prompt)
    raw = str(response)
    try:
        profile = _extract_json(raw)
    except (ValueError, json.JSONDecodeError) as e:
        print(f"   ⚠️  JSON-Extraktion fehlgeschlagen: {e}")
        print(f"   Rohantwort: {raw[:300]}")
        return None

    return _normalize_profile(profile, embed_model, embed=False)


# ============================================================================
# NORMALISIERUNG (gemeinsam für Künstler und Song)
# ============================================================================

def _normalize_profile(profile: dict, embed_model, embed: bool = True) -> dict:
    profile["love_compass"] = _norm_enum(
        profile.get("love_compass"), LOVE_COMPASS, "Entzug"
    )
    profile["love_scope"] = _norm_enum(
        profile.get("love_scope"), LOVE_SCOPE, "Unknown"
    )
    profile["ex_stance"] = _norm_enum(
        profile.get("ex_stance"), EX_STANCE, "Ambivalent"
    )
    profile["conflict_style"] = _norm_enum(
        profile.get("conflict_style"), CONFLICT_STYLE, "Negotiating"
    )
    profile["change_response"] = _norm_enum(
        profile.get("change_response"), CHANGE_RESPONSE, "Accepting"
    )
    profile["confidence"] = _norm_enum(
        profile.get("confidence"), CONFIDENCE_LEVELS, "low"
    )

    raw_practices = profile.get("ethical_practices", [])
    profile["ethical_practices"] = [
        p for p in raw_practices if p in ETHICAL_PRACTICES
    ][:5]
    if not profile["ethical_practices"]:
        profile["confidence"] = "low"
        profile["confidence_reason"] = (
            (profile.get("confidence_reason", "") + " | ")
            + "Keine gültigen ethical_practices extrahiert."
        ).strip(" |")

    if embed:
        fingerprint = (
            f"{profile.get('compass_rule', '')} "
            f"Kompass: {profile['love_compass']}. "
            f"Ex-Haltung: {profile['ex_stance']}. "
            f"Konflikt: {profile['conflict_style']}. "
            f"Praktiken: {', '.join(profile['ethical_practices'])}"
        )
        profile["embedding"] = _embed_passage(embed_model, fingerprint)
        profile["_fingerprint_text"] = fingerprint

    return profile


# ============================================================================
# GEPHI-GRAPH
# ============================================================================

def build_gephi_graph(cache: dict, threshold: float = SIMILARITY_THRESHOLD):
    print("\n🕸️  Baue Gephi-Netzwerk...")
    G = nx.Graph()

    valid = [
        (name, d) for name, d in cache.items()
        if d and "embedding" in d
    ]
    if len(valid) < 2:
        print("⚠️  Mindestens 2 analysierte Künstler nötig.")
        return

    for name, d in valid:
        practices = d.get("ethical_practices", [])
        love_compass = d.get("love_compass", "Entzug")
        G.add_node(
            name,
            label=f"{love_compass} | {name}",
            love_compass=love_compass,
            love_scope=d.get("love_scope", "Unknown"),
            ex_stance=d.get("ex_stance", "Ambivalent"),
            conflict_style=d.get("conflict_style", "Negotiating"),
            change_response=d.get("change_response", "Accepting"),
            compass_rule=d.get("compass_rule", ""),
            practices=" | ".join(practices),
            primary_practice=practices[0] if practices else "None",
            top_themes=" | ".join(d.get("topics", [])),
            admired=" | ".join(d.get("admired_behaviors", [])),
            condemned=" | ".join(d.get("condemned_behaviors", [])),
            confidence=d.get("confidence", "low"),
        )

    names = [n for n, _ in valid]
    embeddings = np.array([d["embedding"] for _, d in valid])
    sim_matrix = cosine_similarity(embeddings)

    edge_count = 0
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            sim = float(sim_matrix[i][j])
            di, dj = valid[i][1], valid[j][1]

            shared = (
                set(di.get("ethical_practices", []))
                & set(dj.get("ethical_practices", []))
            )
            relation = None
            weight = 0.0
            polarity = "affinity"

            if shared:
                relation = "Shared Ethical Practice"
                weight = round(0.45 * sim + 0.12 * len(shared), 4)
            elif (
                di.get("love_compass") == dj.get("love_compass")
                and di.get("ex_stance") == dj.get("ex_stance")
            ):
                relation = "Shared Compass"
                weight = round(0.30 + 0.40 * sim, 4)
            elif sim >= threshold:
                relation = "Thematic Kinship"
                weight = round(sim, 4)
            elif sim >= CONTRAST_SIM_THRESHOLD:
                pi = STANCE_POLARITY.get(di.get("ex_stance", ""), 0)
                pj = STANCE_POLARITY.get(dj.get("ex_stance", ""), 0)
                if pi * pj < 0:
                    relation = "Ethical Contrast"
                    weight = round(sim * 0.6, 4)
                    polarity = "contrast"

            if relation:
                G.add_edge(
                    names[i], names[j],
                    weight=weight,
                    relation_type=relation,
                    polarity=polarity,
                    shared_practices=", ".join(sorted(shared)),
                    similarity=round(sim, 4),
                )
                edge_count += 1

    nx.write_gexf(G, OUTPUT_GEXF)
    print(f"✅ Gephi exportiert: {OUTPUT_GEXF.resolve()}")
    print(f"📊 Knoten: {G.number_of_nodes()} | Kanten: {edge_count}")

    print("\n🎯 Verteilung auf der Main-Axis:")
    for compass in LOVE_COMPASS:
        artists = [
            n for n, d in valid if d.get("love_compass") == compass
        ]
        print(f"   {compass:12s}: {len(artists):3d} Künstler")


# ============================================================================
# CSV-EXPORT
# ============================================================================

def export_csv(cache: dict):
    import csv
    fields = [
        "artist", "love_compass", "love_scope", "ex_stance",
        "conflict_style", "change_response", "compass_rule",
        "ethical_practices", "admired_behaviors", "condemned_behaviors",
        "topics", "confidence",
    ]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for name, d in cache.items():
            if not d:
                continue
            w.writerow({
                "artist": name,
                "love_compass": d.get("love_compass", ""),
                "love_scope": d.get("love_scope", ""),
                "ex_stance": d.get("ex_stance", ""),
                "conflict_style": d.get("conflict_style", ""),
                "change_response": d.get("change_response", ""),
                "compass_rule": d.get("compass_rule", ""),
                "ethical_practices": " | ".join(d.get("ethical_practices", [])),
                "admired_behaviors": " | ".join(d.get("admired_behaviors", [])),
                "condemned_behaviors": " | ".join(d.get("condemned_behaviors", [])),
                "topics": " | ".join(d.get("topics", [])),
                "confidence": d.get("confidence", ""),
            })
    print(f"✅ CSV exportiert: {OUTPUT_CSV.resolve()}")


# ============================================================================
# REVIEW-QUEUE — jetzt inkl. "medium"
# ============================================================================

def write_review_queue(cache: dict, artist_folders: list):
    review = {
        name: {
            "love_compass": d.get("love_compass"),
            "compass_rule": d.get("compass_rule"),
            "confidence": d.get("confidence"),
            "confidence_reason": d.get("confidence_reason", ""),
            "ethical_practices": d.get("ethical_practices", []),
        }
        for name, d in cache.items()
        if d and d.get("confidence") in ("low", "medium")
    }
    if review:
        REVIEW_FILE.write_text(
            json.dumps(review, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"⚠️  {len(review)} Künstler in Review-Queue: {REVIEW_FILE.resolve()}")
        # Spiegel in den Künstlerordner
        for artist_dir in artist_folders:
            if artist_dir.name in review:
                mirror = artist_dir / "_ki_wissen" / REVIEW_FILE.name
                mirror.write_text(
                    json.dumps(
                        {artist_dir.name: review[artist_dir.name]},
                        indent=2, ensure_ascii=False,
                    ),
                    encoding="utf-8",
                )


# ============================================================================
# REPORT
# ============================================================================

def print_report(cache: dict):
    if not cache:
        print("Cache ist leer.")
        return
    print(f"\n📊 Cache-Report ({len(cache)} Künstler)\n" + "=" * 65)
    for name, d in sorted(cache.items()):
        if not d:
            continue
        print(
            f"\n{name}\n"
            f"  Kompass:    {d.get('love_compass', '?')}\n"
            f"  Scope:      {d.get('love_scope', '?')}\n"
            f"  Ex-Haltung: {d.get('ex_stance', '?')}\n"
            f"  Konflikt:   {d.get('conflict_style', '?')}\n"
            f"  Wandel:     {d.get('change_response', '?')}\n"
            f"  Regel:      {d.get('compass_rule', '')}\n"
            f"  Praktiken:  {', '.join(d.get('ethical_practices', []))}\n"
            f"  Confidence: {d.get('confidence', '?')}"
        )


# ============================================================================
# MAIN
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="SMILEY - Liebes-Kompass der Popsongs"
    )
    parser.add_argument("--artist", type=str, default=None,
                        help="Nur einen Künstler analysieren (Ordnername)")
    parser.add_argument("--song", type=str, default=None,
                        help="Einzelsong analysieren (braucht --artist)")
    parser.add_argument("--report", action="store_true",
                        help="Nur Cache-Report ausgeben")
    parser.add_argument("--threshold", type=float, default=SIMILARITY_THRESHOLD,
                        help=f"Ähnlichkeits-Schwelle (default {SIMILARITY_THRESHOLD})")
    parser.add_argument("--rebuild", action="store_true",
                        help="Aggregat aus compass.json-Dateien neu bauen")
    args = parser.parse_args()

    if args.song and not args.artist:
        print("❌ --song benötigt --artist.")
        sys.exit(1)

    print("🏛️  SMILEY - Der Liebes-Kompass der Popsongs")
    print("=" * 65)

    # --- Künstler finden ----------------------------------------------------
    if args.artist:
        target = MUSIC_BASE_DIR / args.artist
        if not (target / "_ki_wissen").exists():
            print(f"❌ Kein '_ki_wissen' in {target}")
            sys.exit(1)
        artist_folders = [target]
    else:
        artist_folders = sorted([
            p for p in MUSIC_BASE_DIR.iterdir()
            if p.is_dir() and (p / "_ki_wissen").exists()
        ])

    # --- Modelle ------------------------------------------------------------
    print(f"⏳ Lade Embedding-Modell ({EMBED_MODEL_NAME})...")
    embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL_NAME)
    Settings.embed_model = embed_model

    # --- Einzelsong-Modus ---------------------------------------------------
    if args.song:
        song_profile = analyze_single_song(
            artist_folders[0], args.song, embed_model
        )
        if song_profile:
            print("\n" + "=" * 65)
            print(f"🎵 Song: {args.song}")
            print(f"   Kompass:    {song_profile['love_compass']}")
            print(f"   Scope:      {song_profile['love_scope']}")
            print(f"   Ex-Haltung: {song_profile['ex_stance']}")
            print(f"   Konflikt:   {song_profile['conflict_style']}")
            print(f"   Wandel:     {song_profile['change_response']}")
            print(f"   Regel:      {song_profile['compass_rule']}")
            print(f"   Praktiken:  {', '.join(song_profile['ethical_practices'])}")
            print(f"   Confidence: {song_profile['confidence']}")
            print("=" * 65)
        return

    # --- Aggregat laden / neu bauen ----------------------------------------
    if args.rebuild:
        cache = materialize_aggregate(artist_folders)
    else:
        cache = load_aggregate_cache()
        if not cache:
            # Aggregat fehlt oder kaputt -> aus compass.json bauen
            cache = materialize_aggregate(artist_folders)

    if args.report:
        print_report(cache)
        return

    print("⏳ Verbinde zu Ollama (llama3.2:3b)...")
    Settings.llm = OpenAILike(
        model="llama3.2:3b",
        api_base="http://localhost:11434/v1",
        api_key="ollama",
        is_chat_model=True,
        timeout=600.0,
    )

    print(f"\n📂 {len(artist_folders)} Künstler mit '_ki_wissen' gefunden.")
    print(f"💾 Bereits im Aggregat: {len(cache)}\n")

    # --- Analyse ------------------------------------------------------------
    for idx, artist_path in enumerate(artist_folders, 1):
        name = artist_path.name

        # 1) Per-Artist-Datei prüfen
        per_profile = load_artist_profile(artist_path)
        if per_profile:
            print(f"[{idx}/{len(artist_folders)}] ⏭️  '{name}' (compass.json)")
            cache[name] = per_profile
            continue

        # 2) Aggregat prüfen (Rückwärtskompatibilität)
        if name in cache and cache[name]:
            print(f"[{idx}/{len(artist_folders)}] ⏭️  '{name}' (Aggregat)")
            # Aggregat -> compass.json spiegeln, damit der Künstlerordner
            # die Wahrheit hält
            save_artist_profile(artist_path, cache[name])
            continue

        print(f"[{idx}/{len(artist_folders)}] 🧠 Analysiere '{name}'...")
        try:
            profile = analyze_single_artist(artist_path, embed_model)
            if profile:
                cache[name] = profile
                save_artist_profile(artist_path, profile)
                save_aggregate_cache(cache)
                print(
                    f"   ✅ {profile['love_compass']} "
                    f"| Scope: {profile['love_scope']} "
                    f"| Ex: {profile['ex_stance']} "
                    f"| Confidence: {profile['confidence']}"
                )
        except Exception as e:
            print(f"   ❌ Fehlgeschlagen für '{name}': {e}")

    # --- Exporte ------------------------------------------------------------
    save_aggregate_cache(cache)
    build_gephi_graph(cache, threshold=args.threshold)
    export_csv(cache)
    write_review_queue(cache, artist_folders)


if __name__ == "__main__":
    main()