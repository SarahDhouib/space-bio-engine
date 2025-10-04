# src/nlp_extract.py
import spacy
from pathlib import Path
import pandas as pd
import re
import json
from collections import Counter

nlp = spacy.load("en_core_web_sm")  # fallback; can replace with larger model

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"
INPUT = DATA_DIR / "publications_processed.csv"
OUT = DATA_DIR / "publications_enriched.json"

# heuristics for instruments / acronyms: all-caps tokens 2-5 chars
def find_instruments(text):
    if not isinstance(text, str): return []
    candidates = set(re.findall(r'\b([A-Z]{2,5})\b', text))
    # filter common non-instruments (e.g., NASA, JPL)
    blacklist = {"NASA","JPL","ESA","ETC","DOI"}
    return [c for c in candidates if c not in blacklist]

# simple biological keywords list to look for
BIO_KEYWORDS = [
  "radiation","microgravity","muscle","bone","immune","immune system","microbial",
  "microbe","cells","cell","gene","dna","protein","growth","degradation","sleep",
  "psychology","behavior","health","astronaut","habitat","habitation"
]
def find_bio_tags(text):
    if not isinstance(text, str): return []
    text_l = text.lower()
    return list({k for k in BIO_KEYWORDS if k in text_l})

def extract_entities(row):
    text = f"{row.title}. {row.summary}"
    doc = nlp(text)
    people = list({ent.text for ent in doc.ents if ent.label_ in ("PERSON","ORG")})
    places = list({ent.text for ent in doc.ents if ent.label_ in ("GPE","LOC")})
    instruments = find_instruments(text)
    bio_tags = find_bio_tags(text)
    return {
        "node_id": row.node_id,
        "title": row.title,
        "year": int(row.year) if not pd.isna(row.year) else None,
        "authors": row.authors_list,
        "document_type": row.document_type,
        "mission": row.mission,
        "summary": row.summary,
        "doi": row.doi,
        "entities_people_orgs": people,
        "entities_places": places,
        "instruments": instruments,
        "bio_tags": bio_tags
    }

def run():
    df = pd.read_csv(INPUT)
    enriched = []
    for _, r in df.iterrows():
        enriched.append(extract_entities(r))
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(enriched, f, indent=2, ensure_ascii=False)
    print("Enriched saved to:", OUT)
    return enriched

if __name__ == "__main__":
    run()
