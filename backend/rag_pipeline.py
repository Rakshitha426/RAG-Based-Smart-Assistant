"""
rag_pipeline.py — FIXED + STABLE RAG PIPELINE
"""

import os
from pathlib import Path
from dotenv import load_dotenv

import chromadb
from llama_index.core import VectorStoreIndex, StorageContext, Settings
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.readers import SimpleDirectoryReader
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.ollama import Ollama
from llama_index.vector_stores.chroma import ChromaVectorStore

load_dotenv()

# ── CONFIG ─────────────────────────────────────────────
OLLAMA_MODEL   = os.getenv("OLLAMA_MODEL", "llama3.1")
OLLAMA_URL     = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT", "120"))

EMBED_MODEL    = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
CHROMA_PATH    = os.getenv("CHROMA_PATH", "./chroma_db")
COLLECTION     = os.getenv("CHROMA_COLLECTION", "college_docs")

CHUNK_SIZE     = int(os.getenv("CHUNK_SIZE", "400"))   # 🔥 smaller = faster
CHUNK_OVERLAP  = int(os.getenv("CHUNK_OVERLAP", "30"))
TOP_K          = int(os.getenv("TOP_K", "2"))          # 🔥 reduced for speed
UPLOAD_DIR     = "./uploads"


class RAGPipeline:

    def __init__(self):
        print("Initializing RAG Pipeline...")

        # ── EMBEDDINGS ─────────────────────────────
        self.embed_model = HuggingFaceEmbedding(
            model_name=EMBED_MODEL
        )

        # ── LLM (OLLAMA OPTIMIZED) ─────────────────
        self.llm = Ollama(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_URL,
            request_timeout=OLLAMA_TIMEOUT,

            # 🔥 IMPORTANT SPEED FIX
            context_window=4096,   # reduce from 8k → faster
            temperature=0.2,
        )

        Settings.embed_model = self.embed_model
        Settings.llm = self.llm
        Settings.text_splitter = SentenceSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
        )

        # ── CHROMA DB ──────────────────────────────
        self.chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
        self.collection = self.chroma_client.get_or_create_collection(
            name=COLLECTION
        )

        self.vector_store = ChromaVectorStore(
            chroma_collection=self.collection
        )

        self.storage_context = StorageContext.from_defaults(
            vector_store=self.vector_store
        )

        self.index = self._load_index()

        print("RAG Pipeline ready.")

    # ── LOAD INDEX ─────────────────────────────────
    def _load_index(self):
        try:
            if self.collection.count() > 0:
                print(f"Loaded {self.collection.count()} chunks from ChromaDB")
                return VectorStoreIndex.from_vector_store(
                    self.vector_store,
                    embed_model=self.embed_model,
                )
        except Exception as e:
            print("Index load error:", e)

        return None

    # ── INGEST PDF ─────────────────────────────────
    def ingest_pdf(self, file_path: str) -> int:

        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(file_path)

        print(f"Ingesting: {file_path.name}")

        documents = SimpleDirectoryReader(
            input_files=[str(file_path)]
        ).load_data()

        for doc in documents:
            doc.metadata["file_name"] = file_path.name

        splitter = SentenceSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
        )

        nodes = splitter.get_nodes_from_documents(documents)

        print(f"Created {len(nodes)} chunks")

        if self.index is None:
            self.index = VectorStoreIndex(
                nodes,
                storage_context=self.storage_context,
                embed_model=self.embed_model,
            )
        else:
            for node in nodes:
                self.index.insert(node)

        return len(nodes)

    # ── QUERY (FIXED TIMEOUT SAFE) ─────────────────
    def query(self, question: str) -> dict:

        if self.index is None:
            return {
                "answer": "No documents uploaded yet.",
                "sources": []
            }

        try:
            query_engine = self.index.as_query_engine(
                llm=self.llm,
                similarity_top_k=TOP_K,
                streaming=False,
            )

            response = query_engine.query(question)

            sources = list({
                n.metadata.get("file_name", "Unknown")
                for n in response.source_nodes or []
            })

            return {
                "answer": str(response),
                "sources": sources
            }

        except Exception as e:
            return {
                "answer": f"Error generating response: {str(e)}",
                "sources": []
            }

    # ── STATS ─────────────────────────────────────
    def get_stats(self):
        return {
            "chunks": self.collection.count(),
            "model": OLLAMA_MODEL,
            "embed": EMBED_MODEL
        }

    # ── RESET ─────────────────────────────────────
    def reset(self):
        self.chroma_client.delete_collection(COLLECTION)
        self.collection = self.chroma_client.get_or_create_collection(COLLECTION)
        self.vector_store = ChromaVectorStore(self.collection)
        self.storage_context = StorageContext.from_defaults(
            vector_store=self.vector_store
        )
        self.index = None

        print("Index cleared")
