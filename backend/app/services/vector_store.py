import chromadb
from chromadb.config import Settings as ChromaSettings
from typing import List, Dict, Any, Optional
from app.core.config import settings
from app.core.logging import logger
from app.services.chunker import ChunkObject


class VectorStoreService:
    def __init__(self, collection_name: str = "document_chunks"):
        self.persist_directory = str(settings.VECTOR_DB_DIR)
        logger.info(f"Initializing ChromaDB vector store at: {self.persist_directory}")

        self.client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def insert_chunks(self, chunks: List[ChunkObject], embeddings: List[List[float]]) -> int:
        if not chunks or not embeddings or len(chunks) != len(embeddings):
            raise ValueError("Chunks and embeddings must be non-empty and equal in length.")

        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.text for chunk in chunks]
        metadatas = [chunk.metadata for chunk in chunks]

        logger.info(f"Inserting {len(chunks)} chunks into ChromaDB collection '{self.collection.name}'...")
        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )
        logger.info(f"Successfully upserted {len(chunks)} chunks.")
        return len(chunks)

    def get_document_text(self, document_id: str, max_chars: int = 8000) -> str:
        """Retrieves already-indexed document text from ChromaDB ordered by chunk_number."""
        try:
            res = self.collection.get(where={"document_id": document_id}, include=["documents", "metadatas"])
            docs = res.get("documents") or []
            metas = res.get("metadatas") or []
            if not docs:
                return ""
            paired = sorted(zip(metas, docs), key=lambda pair: int(pair[0].get("chunk_number", 0)))
            joined = "\n\n".join(text for _, text in paired)
            return joined[:max_chars]
        except Exception as e:
            logger.warning(f"Failed to read cached chunks for document {document_id}: {e}")
            return ""

    def delete_document_chunks(self, document_id: str) -> int:
        logger.info(f"Deleting chunks for document_id '{document_id}' from vector store...")
        try:
            results = self.collection.get(where={"document_id": document_id})
            ids_to_delete = results.get("ids", [])
            if ids_to_delete:
                self.collection.delete(ids=ids_to_delete)
                logger.info(f"Deleted {len(ids_to_delete)} chunks for document_id '{document_id}'.")
                return len(ids_to_delete)
            return 0
        except Exception as e:
            logger.error(f"Error deleting chunks for document_id {document_id}: {e}")
            return 0

    def similarity_search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        document_ids: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        total_count = self.count()
        if total_count == 0:
            return []

        where_filter = None
        if document_ids:
            if len(document_ids) == 1:
                where_filter = {"document_id": document_ids[0]}
            else:
                where_filter = {"$or": [{"document_id": doc_id} for doc_id in document_ids]}

        safe_n = min(max(1, top_k), total_count)
        logger.info(f"Performing vector similarity search with top_k={safe_n}, filter={where_filter}")
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=safe_n,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )

        search_results = []
        if results and results.get("documents") and len(results["documents"]) > 0:
            docs = results["documents"][0]
            metas = results["metadatas"][0]
            distances = results["distances"][0]

            for i in range(len(docs)):
                distance = float(distances[i]) if distances else 0.0
                similarity_score = max(0.0, min(1.0, 1.0 - distance))
                meta = metas[i] or {}

                search_results.append({
                    "chunk_id": meta.get("chunk_id", f"c_{i}"),
                    "document_id": meta.get("document_id", ""),
                    "filename": meta.get("filename", "Unknown Document"),
                    "page_number": meta.get("page_number", 1),
                    "chunk_number": meta.get("chunk_number", 1),
                    "heading": meta.get("heading", "General Overview"),
                    "section": meta.get("section", "Section 1"),
                    "text": docs[i],
                    "similarity_score": round(similarity_score, 4),
                    "metadata": meta
                })

        search_results.sort(key=lambda x: x["similarity_score"], reverse=True)
        return search_results

    def hybrid_search(
        self,
        query: str,
        query_embedding: List[float],
        top_k: int = 5,
        document_ids: Optional[List[str]] = None,
        use_hybrid: bool = True
    ) -> List[Dict[str, Any]]:
        from app.services.reranker import HybridReranker
        candidates = self.similarity_search(
            query_embedding=query_embedding,
            top_k=max(top_k, min(20, top_k * 3)),
            document_ids=document_ids
        )
        if not candidates:
            return []
        if not use_hybrid:
            deduped = HybridReranker.deduplicate_chunks(candidates)
            return [c for c in deduped if c.get("similarity_score", 0.0) >= 0.15][:top_k]

        reranked = HybridReranker.rerank(query=query, retrieved_chunks=candidates)
        return reranked[:top_k]

    def count(self) -> int:
        return self.collection.count()

    def clear(self):
        logger.warning("Clearing all vector store collections...")
        self.client.delete_collection(self.collection.name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection.name,
            metadata={"hnsw:space": "cosine"}
        )
