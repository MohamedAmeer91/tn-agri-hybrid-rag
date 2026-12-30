import logging
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# Let this file import the modules in backend/services
sys.path.append(str(Path(__file__).resolve().parent.parent / "services"))

from hybrid_retrieval import answer

app = FastAPI(title="TN Agri Hybrid RAG API")


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)
    use_vector: bool = True
    use_kg: bool = True


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat")
def chat(request: ChatRequest):
    try:
        return answer(request.question, request.use_vector, request.use_kg)
    except Exception:
        logging.exception("Chat request failed")
        raise HTTPException(status_code=500, detail="Could not answer. Check the backend terminal.")