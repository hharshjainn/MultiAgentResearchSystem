"""
ChromaDB vector store for document embeddings and similarity search
"""
import logging
from typing import List, Optional

import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer

from app.core.config import settings

logger = logging.getLogger(__name__)

chroma_client: Optional[chromadb.AsyncHttpClient] = None
embedding_model: Optional[SentenceTransformer] = None


def get_embedding_model() -> SentenceTransformer:
    global embedding_model
    if embedding_model is None:
        logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
        embedding_model = SentenceTransformer(
            settings.EMBEDDING_MODEL,
            device=settings.EMBEDDING_DEVICE,
        )
    return embedding_model


def get_chroma_client() -> chromadb.HttpClient:
    """Get synchronous ChromaDB client."""
    return chromadb.HttpClient(
        host=settings.CHROMA_HOST,
        port=settings.CHROMA_PORT,
        settings=ChromaSettings(anonymized_telemetry=False),
    )


class VectorStore:
    """Vector store operations for research documents."""

    def __init__(self):
        self.client = get_chroma_client()
        self.model = get_embedding_model()
        self._ensure_collection()

    def _ensure_collection(self):
        try:
            self.collection = self.client.get_or_create_collection(
                name=settings.CHROMA_COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB collection: {e}")
            raise

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        embeddings = self.model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()

    def add_documents(
        self,
        research_id: str,
        documents: List[str],
        metadatas: List[dict],
        ids: Optional[List[str]] = None,
    ) -> List[str]:
        if not documents:
            return []

        embeddings = self.embed_texts(documents)
        doc_ids = ids or [f"{research_id}_{i}" for i in range(len(documents))]

        # Add research_id to metadata for filtering
        for meta in metadatas:
            meta["research_id"] = research_id

        self.collection.add(
            ids=doc_ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        logger.info(f"Added {len(documents)} documents for research {research_id}")
        return doc_ids

    def query_similar(
        self,
        query: str,
        research_id: str,
        n_results: int = 5,
    ) -> List[dict]:
        query_embedding = self.embed_texts([query])[0]
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where={"research_id": research_id},
            include=["documents", "metadatas", "distances"],
        )

        docs = []
        if results["documents"] and results["documents"][0]:
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            ):
                docs.append({
                    "content": doc,
                    "metadata": meta,
                    "similarity_score": 1 - dist,  # Convert distance to similarity
                })
        return docs

    def delete_research_documents(self, research_id: str):
        try:
            results = self.collection.get(where={"research_id": research_id})
            if results["ids"]:
                self.collection.delete(ids=results["ids"])
                logger.info(f"Deleted {len(results['ids'])} documents for research {research_id}")
        except Exception as e:
            logger.error(f"Error deleting documents: {e}")


_vector_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store
