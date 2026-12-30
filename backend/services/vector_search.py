import textwrap
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from openai import OpenAI
from sections import load_sections

BACKEND = Path(__file__).resolve().parent.parent
MD_FILE = BACKEND / "data" / "schemes.md"
STORE = BACKEND / "data" / "vector_store"
MODEL = "text-embedding-3-small"
MAX_CHARS = 1000
OVERLAP = 150

load_dotenv(BACKEND / ".env")


def split_text(text):
    """Cut text into chunks of up to MAX_CHARS that share about OVERLAP characters."""
    parts, start = [], 0
    while start < len(text):
        end = start + MAX_CHARS
        if end < len(text):
            space = text.rfind(" ", start, end)
            if space > start + OVERLAP:
                end = space
        parts.append(text[start:end].strip())
        if end >= len(text):
            break
        space = text.find(" ", end - OVERLAP, end)
        start = space + 1 if space != -1 else end - OVERLAP
    return parts


def load_chunks():
    return [
        {
            "section": f"{s['state']} | {s['scheme']}",
            "text": f"State: {s['state']}\nScheme: {s['scheme']}\n{part}",
        }
        for s in load_sections()
        for part in split_text("\n".join(s["lines"]))
    ]


def embed(texts):
    response = OpenAI().embeddings.create(model=MODEL, input=texts)
    return [item.embedding for item in response.data]


def get_collection():
    client = chromadb.PersistentClient(path=str(STORE))
    return client.get_or_create_collection("schemes", metadata={"hnsw:space": "cosine"})


def build_index():
    chunks = load_chunks()
    collection = get_collection()

    # Remove old entries so a rebuild doesn't leave stale chunks
    old_ids = collection.get()["ids"]
    if old_ids:
        collection.delete(ids=old_ids)

    texts = [c["text"] for c in chunks]
    collection.add(
        ids=[f"chunk-{i}" for i in range(len(chunks))],
        documents=texts,
        embeddings=embed(texts),
        metadatas=[{"section": c["section"]} for c in chunks],
    )
    print(f"Indexed {len(chunks)} chunks")


def search(question, k=4):
    result = get_collection().query(query_embeddings=embed([question]), n_results=k)
    return [
        {"text": text, "section": meta["section"], "score": round(1 - distance, 3)}
        for text, meta, distance in zip(
            result["documents"][0], result["metadatas"][0], result["distances"][0]
        )
    ]


if __name__ == "__main__":
    build_index()
    for hit in search("What subsidy is available for farm machinery?"):
        print(f"\n[{hit['score']}] {hit['section']}\n{hit['text'][:200]}")