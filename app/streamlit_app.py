# app/streamlit_app.py
import streamlit as st
import json
from pyvis.network import Network
import networkx as nx
from pathlib import Path
import streamlit.components.v1 as components
from transformers import pipeline

DATA = Path(__file__).resolve().parents[1] / "data" / "processed" / "graph_export" / "spacebio_graph.json"

@st.cache_data
def load_graph():
    with open(DATA, 'r', encoding='utf-8') as f:
        data = json.load(f)
    G = nx.node_link_graph(data)
    return G

st.set_page_config(layout="wide", page_title="Space Biology Knowledge Engine")

st.title("🚀 Space Biology Knowledge Engine — Hackathon Demo")
G = load_graph()

# Sidebar: filters
st.sidebar.header("Filters & Search")
query = st.sidebar.text_input("Search title / summary / tags")
years = sorted({G.nodes[n].get('year') for n in G.nodes if G.nodes[n].get('type')=='Publication' and G.nodes[n].get('year') is not None})
ymin, ymax = min(years), max(years)
year_range = st.sidebar.slider("Publication year range", ymin, ymax, (ymin,ymax))

# optional summarizer (small model; may be slow)
if st.sidebar.checkbox("Enable AI Summaries (local transformer)"):
    summarizer = pipeline("summarization", model="sshleifer/distilbart-cnn-12-6")
else:
    summarizer = None

# Build filtered list of publications
pub_nodes = [n for n in G.nodes if G.nodes[n].get('type')=='Publication']
def pub_matches(n):
    p = G.nodes[n]
    if p.get('year') is not None and not (year_range[0] <= p['year'] <= year_range[1]):
        return False
    txt = f"{p.get('title','')} {p.get('summary','')} {' '.join(G[nbr].get('name','') for nbr in G[n] if G.nodes[nbr].get('type')=='BioTag')}"
    if query.strip()=='':
        return True
    return query.lower() in txt.lower()

matches = [n for n in pub_nodes if pub_matches(n)]
st.sidebar.markdown(f"Publications found: **{len(matches)}**")

# Main: left = list, right = visualization
left, right = st.columns([1,2])
with left:
    st.subheader("Publications")
    for nid in matches:
        node = G.nodes[nid]
        st.markdown(f"**{node.get('title')}** ({node.get('year')})")
        st.write(node.get('summary')[:350] + "...")
        if summarizer:
            try:
                s = summarizer(node.get('summary'), max_length=60, min_length=20, do_sample=False)
                st.markdown(f"*AI summary:* {s[0]['summary_text']}")
            except Exception as e:
                st.write("Summarizer error:", e)
        # show linked tags & instruments
        tags = [G.nodes[nbr]['name'] for nbr in G[nid] if G.nodes[nbr].get('type') == 'BioTag']
        insts = [G.nodes[nbr]['name'] for nbr in G[nid] if G.nodes[nbr].get('type') == 'Instrument']
        st.markdown(f"**Tags:** {', '.join(tags) if tags else '—'}  \n**Instruments:** {', '.join(insts) if insts else '—'}")
        st.markdown("---")

with right:
    st.subheader("Interactive graph (publications + related nodes)")
    # Build subgraph of matched publications + neighbors
    nodes_to_keep = set()
    for nid in matches:
        nodes_to_keep.add(nid)
        nodes_to_keep.update(G.neighbors(nid))
    H = G.subgraph(nodes_to_keep).copy()
    net = Network(height="800px", width="100%", notebook=False)
    # add nodes
    for n, d in H.nodes(data=True):
        label = d.get('title') if d.get('type')=='Publication' else d.get('name')
        title = d.get('summary','') if d.get('type')=='Publication' else ''
        color = "#97C2FC" if d.get('type')=='Publication' else "#FB7E81"
        size = 20 if d.get('type')=='Publication' else 12
        net.add_node(n, label=label if len(label)<50 else label[:47]+"...", title=title, color=color, size=size)
    for u,v,d in H.edges(data=True):
        net.add_edge(u,v)
    net.set_options("""
    var options = {
      "physics": {"stabilization": true}
    }
    """)
    net.save_graph("tmp_graph.html")
    # embed
    HtmlFile = open("tmp_graph.html", 'r', encoding='utf-8')
    source_code = HtmlFile.read()
    components.html(source_code, height=800)
