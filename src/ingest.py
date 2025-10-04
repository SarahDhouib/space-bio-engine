import pandas as pd
from pathlib import Path
import re

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RAW = DATA_DIR / "raw.csv"
PROCESSED_DIR = DATA_DIR / "processed"
PROCESSED_DIR.mkdir(exist_ok=True)

def parse_authors(a: str):
    if pd.isna(a): 
        return []
    if ';' in a:
        parts = [p.strip() for p in a.split(';') if p.strip()]
    else:
        parts = [p.strip() for p in a.split(',') if p.strip()]
    return parts

def load_and_clean():
    print("Loading raw data from:", RAW)
    df = pd.read_csv(RAW)
    df.columns = [c.strip() for c in df.columns]
    df['year'] = pd.to_numeric(df['year'], errors='coerce').astype('Int64')
    df['authors_list'] = df['authors'].apply(parse_authors)
    df['node_id'] = df['id'].apply(lambda x: f"PUB_{int(x)}")
    
    def find_doi(s):
        if pd.isna(s): return None
        m = re.search(r'(http[s]?://hdl\.handle\.net/\d+/\d+)', s)
        return m.group(1) if m else None
    
    df['doi'] = df['summary'].apply(find_doi)
    
    csv_path = PROCESSED_DIR / "publications_processed.csv"
    json_path = PROCESSED_DIR / "publications_processed.json"
    
    df.to_csv(csv_path, index=False)
    print("CSV saved to:", csv_path)
    
    df.to_json(json_path, orient="records", force_ascii=False, indent=2)
    print("JSON saved to:", json_path)
    
    return df

if __name__ == "__main__":
    load_and_clean()
