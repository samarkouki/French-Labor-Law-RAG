import json
import pandas as pd
from datetime import datetime, timezone
from dotenv import load_dotenv
import os
 
from extract_articles import extract_articles
 
load_dotenv()
 
RAW_DATA_PATH = os.environ["RAW_DATA_PATH"]
CORPUS_OUTPUT_PATH = os.environ.get("CORPUS_OUTPUT_PATH", "corpus_rag.csv")
 
 
def epoch_ms_to_date(epoch_ms):
    """Convertit un timestamp epoch en millisecondes (format LEGI) en date lisible."""
    if epoch_ms is None:
        return None
    try:
        dt = datetime.fromtimestamp(epoch_ms / 1000, tz=timezone.utc)
        return dt.strftime("%Y-%m-%d")
    except (OverflowError, OSError):
        # Valeurs "infinies" type 32472144000000 (~an 3000) utilisées par LEGI pour "pas de fin"
        return "2999-01-01"
 
 
def build_corpus(articles, code_title="Code du travail"):
    rows = []
    for a in articles:
        if a["etat"] != "VIGUEUR":
            continue  # on ne garde que les articles en vigueur (cf. README §3)
        if not a["texte"]:
            continue  # articles sans contenu (renvois, abrogés partiels, etc.)
 
        date_debut = epoch_ms_to_date(a["dateDebut"])
        date_fin = epoch_ms_to_date(a["dateFin"])
 
        # chunk_text : approche hybride définie dans le README
        # -> contexte de section injecté dans le texte embeddé, article comme unité de granularité
        chunk_text = f"{code_title} > {a['section_path']} - Article {a['num']}\n{a['texte']}"
 
        rows.append({
            "id": a["id"],
            "text": chunk_text,
            "source": a["num"],          # numéro d'article, ex: "L1111-1"
            "categorie": "Code du travail",
            "cid": a["cid"],
            "etat": a["etat"],
            "date_debut": date_debut,
            "date_fin": date_fin,
            "section_path": a["section_path"],
            "nota": a["nota"],
        })
 
    return pd.DataFrame(rows)
 
 
if __name__ == "__main__":
    with open(RAW_DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)
 
    all_articles = extract_articles(data)
    print(f"{len(all_articles)} articles extraits au total")
 
    corpus_df = build_corpus(all_articles)
    print(f"{len(corpus_df)} articles retenus après filtrage (VIGUEUR + texte non vide)")
    print(corpus_df.head())
 
    corpus_df.to_csv(CORPUS_OUTPUT_PATH, index=False)
    print(f"Corpus sauvegardé dans {CORPUS_OUTPUT_PATH}")