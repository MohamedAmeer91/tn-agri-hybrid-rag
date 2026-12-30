# TN Agri Schemes: Hybrid RAG Chatbot

A chatbot that answers questions about paddy schemes from the
[TNAU Agritech Portal](https://agritech.tnau.ac.in/expert_system/paddy/Schemes.html).
It combines vector search with a knowledge graph.

## How it works

1. **Scrape:** `scrape.py` saves the page as `schemes.md`.
2. **Vector search:** the text is split by state and scheme into chunks
   (1000 characters, 150 overlap), embedded with `text-embedding-3-small`
   and stored in ChromaDB.
3. **Knowledge graph:** `gpt-6-luna` extracts subsidies, eligibility and
   officials for each scheme, linked with NetworkX.
4. **Hybrid retrieval:** results from both are given to the model,
   which answers only from that context.
5. **App:** a FastAPI backend and a Streamlit chat screen, with toggles for
   vector retrieval, knowledge graph and sources.

## Project structure

```
backend/
  api/main.py            FastAPI app
  services/              scraper, retrieval and graph code
  data/                  schemes.md, graph.json, vector_store/
frontend/app.py          Streamlit chat
docker-compose.yml
```

## Setup

Create `backend/.env`:

```
OPENAI_API_KEY=your-key-here
```

### Run with Docker

```
docker compose build
docker compose run --rm backend python services/vector_search.py
docker compose up
```

Open http://localhost:8501. API docs are at http://localhost:8000/docs.

### Run without Docker (Windows PowerShell)

```
py -m venv myenv
.\myenv\Scripts\activate
pip install -r backend\requirements.txt -r frontend\requirements.txt
python backend\services\vector_search.py
uvicorn main:app --app-dir backend\api --reload
```

In a second terminal, with `myenv` active:

```
streamlit run frontend\app.py
```

To rebuild the data, run `scrape.py`, `vector_search.py` and
`knowledge_graph.py` from `backend/services`, in that order.

## Sample questions

- What subsidy is available for farm machinery?
- Who should I contact for the pumpset replacement scheme?
- What is the Kerala crop insurance scheme?

## Limitations

- The source page is old, so confirm amounts with the listed officials.
- The page also includes Kerala and Karnataka schemes, and some text in it
  mixes up state names. Answers use Tamil Nadu and Central schemes unless
  another state is named.
- Each question is answered on its own, with no chat memory.
- Scheme titles are detected with rules written for this page.