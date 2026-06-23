"""
main.py
FastAPI backend for Smart College Assistant.
All fixes applied:
  - /ask uses POST not GET (privacy fix)
  - CORS restricted to frontend URL only
  - File type validation
  - Empty question validation
  - /health endpoint added
  - Proper error handling and HTTP status codes
"""

import os
import shutil
from pathlib import Path
from dotenv import load_dotenv

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from rag_pipeline import RAGPipeline

load_dotenv()

# ── Configuration ──────────────────────────────────────────────
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
UPLOAD_DIR   = "./uploads"
ALLOWED_EXTS = {".pdf"}
# ───────────────────────────────────────────────────────────────

app = FastAPI(
    title="Smart College Assistant API",
    description="RAG-based question answering over college documents.",
    version="1.0.0",
)

# FIX 9: CORS restricted to frontend URL only (was allow_origins=["*"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialise RAG pipeline on startup
rag = RAGPipeline()
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ── Request / Response models ──────────────────────────────────
class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[str]


# ── Routes ─────────────────────────────────────────────────────

@app.get("/")
def home():
    return {"message": "Smart College Assistant API is running."}


# FIX 17: /health endpoint to verify Ollama + ChromaDB are connected
@app.get("/health")
def health():
    stats = rag.get_stats()
    return {
        "status"      : "ok",
        "ollama_model": stats["ollama_model"],
        "embed_model" : stats["embed_model"],
        "chunks_indexed": stats["total_chunks"],
    }


@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    """
    Upload a PDF document.
    Extracts text, chunks it, generates embeddings, stores in ChromaDB.
    """
    # FIX 12: Validate file type
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type '{ext}'. Only PDF files are supported."
        )

    # Save uploaded file to uploads directory
    file_path = Path(UPLOAD_DIR) / file.filename
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Ingest into RAG pipeline
    try:
        chunks = rag.ingest_pdf(str(file_path))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process PDF: {str(e)}"
        )

    return {
        "message" : f"{file.filename} uploaded and indexed successfully.",
        "filename": file.filename,
        "chunks"  : chunks,
    }


# FIX 5: Changed from GET to POST — question no longer exposed in URL/logs
@app.post("/ask", response_model=QueryResponse)
async def ask_question(request: QueryRequest):
    """
    Ask a question. RAG retrieves relevant chunks from ChromaDB,
    passes them to LLaMA 3.1 via Ollama, and returns the answer.
    """
    # FIX 15: Validate question is not empty
    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:
        result = rag.query(request.question)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate answer: {str(e)}"
        )

    return QueryResponse(
        question=request.question,
        answer=result["answer"],
        sources=result["sources"],
    )


@app.get("/stats")
def stats():
    """Returns info about what is currently indexed in ChromaDB."""
    return rag.get_stats()


@app.delete("/reset")
def reset_index():
    """Clears all indexed documents from ChromaDB. Use with caution."""
    rag.reset()
    return {"message": "All indexed documents have been cleared."}
