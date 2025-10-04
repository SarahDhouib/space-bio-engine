# src/neo4j_import.py
from neo4j import GraphDatabase
import os, json, pathlib

URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
USER = os.getenv("NEO4J_USER", "neo4j")
PWD = os.getenv("NEO4J_PWD", "test")

driver = GraphDatabase.driver(URI, auth=(USER, PWD))

def clear_db(tx):
    tx.run("MATCH (n) DETACH DELETE n")

def create_nodes_and_rels(tx, rec):
    pub_id = rec['node_id']
    tx.run("MERGE (p:Publication {id:$id}) "
           "SET p.title=$title, p.year=$year, p.summary=$summary, p.document_type=$document_type, p.doi=$doi",
           id=pub_id, title=rec['title'], year=rec['year'],
           summary=rec.get('summary'), document_type=rec.get('document_type'), doi=rec.get('doi'))
    # authors
    for a in rec.get('authors', []):
        tx.run("MERGE (au:Author {name:$name})", name=a)
        tx.run("MATCH (p:Publication {id:$pid}), (au:Author {name:$name}) MERGE (au)-[:WROTE]->(p)", pid=pub_id, name=a)
    # mission
    mission = rec.get('mission') or "Unknown"
    tx.run("MERGE (m:Mission {name:$name})", name=mission)
    tx.run("MATCH (p:Publication {id:$pid}), (m:Mission {name:$name}) MERGE (p)-[:PART_OF]->(m)", pid=pub_id, name=mission)
    # instruments
    for inst in rec.get('instruments', []):
        tx.run("MERGE (i:Instrument {name:$name})", name=inst)
        tx.run("MATCH (p:Publication {id:$pid}), (i:Instrument {name:$name}) MERGE (p)-[:USES]->(i)", pid=pub_id, name=inst)
    # bio tags
    for tag in rec.get('bio_tags', []):
        tx.run("MERGE (b:BioTag {name:$name})", name=tag)
        tx.run("MATCH (p:Publication {id:$pid}), (b:BioTag {name:$name}) MERGE (p)-[:AFFECTS]->(b)", pid=pub_id, name=tag)

def import_all(records):
    with driver.session() as session:
        session.write_transaction(clear_db)
        for rec in records:
            session.write_transaction(create_nodes_and_rels, rec)
    print("Imported into Neo4j")

if __name__ == "__main__":
    records = json.load(open(pathlib.Path(__file__).resolve().parents[1] / "data/processed/publications_enriched.json", 'r'))
    import_all(records)
