from functools import lru_cache
from app.services.embedder import EmbeddingService
from app.services.vector_store import VectorStoreService
from app.services.chunker import DocumentChunker
from app.services.rag_pipeline import RAGPipeline


@lru_cache(maxsize=1)
def get_embedder_service() -> EmbeddingService:
    return EmbeddingService()


@lru_cache(maxsize=1)
def get_vector_store_service() -> VectorStoreService:
    return VectorStoreService()


@lru_cache(maxsize=1)
def get_chunker_service() -> DocumentChunker:
    return DocumentChunker()


@lru_cache(maxsize=1)
def get_rag_pipeline() -> RAGPipeline:
    return RAGPipeline(
        embedder=get_embedder_service(),
        vector_store=get_vector_store_service(),
    )
