import json
import sys

from openai import OpenAI

from knowledge_graph import MODEL, search_graph
from vector_search import search

PROMPT = """You answer questions about paddy farming schemes.
Use only the context given. If the answer is not there, say you don't know.
Name the scheme and its state for each point. Keep the answer short and clear.
The source page is old, so remind the user to confirm amounts with the official."""


def allowed_states(question):
    """Tamil Nadu and Central schemes, unless another state is named."""
    named = [s for s in ("Tamil Nadu", "Kerala", "Karnataka") if s.lower() in question.lower()]
    return set(named or ["Tamil Nadu"]) | {"Central Schemes"}


def retrieve(question, use_vector=True, use_kg=True, k=4):
    chunks, facts = [], []
    if use_vector:
        states = allowed_states(question)
        hits = search(question, k=20)  # fetch extra, then filter by state
        chunks = [h for h in hits if h["section"].split(" | ")[0] in states][:k]
    if use_kg:
        facts = search_graph(question)
    return chunks, facts


def answer(question, use_vector=True, use_kg=True):
    chunks, facts = retrieve(question, use_vector, use_kg)

    parts = []
    if chunks:
        parts.append("DOCUMENT TEXT:\n" + "\n\n".join(c["text"] for c in chunks))
    if facts:
        parts.append("KNOWLEDGE GRAPH FACTS:\n" + json.dumps(facts, indent=2, ensure_ascii=False))

    if not parts:
        text = "I found nothing to answer from. Check that a retrieval option is turned on."
    else:
        response = OpenAI().responses.create(
            model=MODEL,
            instructions=PROMPT,
            input="\n\n".join(parts) + f"\n\nQUESTION: {question}",
        )
        text = response.output_text

    return {"answer": text, "sources": chunks, "graph_facts": facts}


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "What subsidy is available for farm machinery?"
    result = answer(question)
    print(result["answer"])
    print("\nVector sources:", [c["section"] for c in result["sources"]])
    print("Graph matches:", [f["scheme"] for f in result["graph_facts"]])