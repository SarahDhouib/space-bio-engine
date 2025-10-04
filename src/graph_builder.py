# src/graph_builder.py
import json
from pathlib import Path
import networkx as nx
from tqdm import tqdm

DATA_DIR = Path(__file__).resolve().parents[1] / "data/processed"
IN = DATA_DIR / "publications_enriched.json"
OUT_DIR = DATA_DIR / "graph_export"
OUT_DIR.mkdir(exist_ok=True)

def build_graph(records):
    G = nx.Graph()
    for rec in records:
        pub_id = rec['node_id']
        # Publication node
        G.add_node(pub_id, type='Publication', title=rec['title'], year=rec['year'],
                   doi=rec.get('doi'), summary=rec.get('summary'), document_type=rec.get('document_type'))
        # Authors
        for a in rec.get('authors', []):
            aid = f"AUTH_{a.replace(' ','_')}"
            G.add_node(aid, type='Author', name=a)
            G.add_edge(pub_id, aid, rel='written_by')
        # Mission
        mission = rec.get('mission') or "Unknown"
        mid = f"MISSION_{mission.replace(' ','_')}"
        G.add_node(mid, type='Mission', name=mission)
        G.add_edge(pub_id, mid, rel='is_part_of')
        # Instruments
        for instr in rec.get('instruments', []):
            iid = f"INST_{instr}"
            G.add_node(iid, type='Instrument', name=instr)
            G.add_edge(pub_id, iid, rel='uses_instrument')
        # Bio tags
        for tag in rec.get('bio_tags', []):
            tid = f"BIO_{tag.replace(' ','_')}"
            G.add_node(tid, type='BioTag', name=tag)
            G.add_edge(pub_id, tid, rel='related_to_bio')
    return G

def export_graph(G):
    # save graph as graphml and json for visualization
    nx.write_graphml(G, OUT_DIR / "spacebio.graphml")
    data = nx.node_link_data(G)
    with open(OUT_DIR / "spacebio_graph.json", 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print("Exported graph to", OUT_DIR)

def main():
    records = json.load(open(IN, 'r', encoding='utf-8'))
    G = build_graph(records)
    export_graph(G)
    print("Nodes:", G.number_of_nodes(), "Edges:", G.number_of_edges())

if __name__ == "__main__":
    main()
