import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="TN Agri Schemes Chatbot", page_icon="🌾")
st.title("🌾 TN Paddy Schemes Chatbot")
st.caption("Hybrid RAG: vector search + knowledge graph")

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("Retrieval settings")
    use_vector = st.toggle("Vector retrieval", value=True)
    use_kg = st.toggle("Knowledge Graph enrichment", value=True)
    show_sources = st.toggle("Show sources", value=True)
    if st.button("Clear chat"):
        st.session_state.messages = []


def show_details(data):
    """Show what each retrieval method found."""
    if data["sources"]:
        with st.expander(f"Vector sources ({len(data['sources'])})"):
            for source in data["sources"]:
                st.markdown(f"**{source['section']}** (score {source['score']})")
                st.text(source["text"])
    if data["graph_facts"]:
        with st.expander(f"Knowledge graph facts ({len(data['graph_facts'])})"):
            for fact in data["graph_facts"]:
                st.markdown(f"**{fact['state']} | {fact['scheme']}**")
                st.json({k: fact[k] for k in ("subsidies", "eligibility", "officials")})


for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if show_sources and message.get("data"):
            show_details(message["data"])

if not (use_vector or use_kg):
    st.warning("Turn on vector retrieval or the knowledge graph to ask a question.")

question = st.chat_input("Ask about paddy schemes", disabled=not (use_vector or use_kg))

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        data = None
        try:
            with st.spinner("Searching schemes..."):
                response = requests.post(
                    f"{API_URL}/chat",
                    json={"question": question, "use_vector": use_vector, "use_kg": use_kg},
                    timeout=120,
                )
                response.raise_for_status()
                data = response.json()
            reply = data["answer"]
        except requests.RequestException:
            reply = "I couldn't reach the backend. Check that the API is running."
        st.markdown(reply)
        if show_sources and data:
            show_details(data)

    st.session_state.messages.append({"role": "assistant", "content": reply, "data": data})