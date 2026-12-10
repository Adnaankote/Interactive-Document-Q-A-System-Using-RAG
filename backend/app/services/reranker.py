import re
from typing import List, Dict, Any
from rank_bm25 import BM25Okapi
from app.core.logging import logger


class HybridReranker:
    """Enterprise Hybrid Search & Reranker combining calibrated Dense Vector Similarity, BM25 Keyword Scoring, Deduplication, and Grounded Filtering."""

    @staticmethod
    def tokenize(text: str) -> List[str]:
        return re.findall(r'\w+', text.lower())

    @classmethod
    def deduplicate_chunks(cls, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Removes exact and near-duplicate chunks based on text content and chunk IDs."""
        seen_texts = set()
        seen_ids = set()
        unique_chunks = []

        for chunk in chunks:
            cid = chunk.get("chunk_id")
            raw_text = chunk.get("text", "").strip()
            text_snippet = raw_text[:120].lower()

            if cid and cid in seen_ids:
                continue
            if text_snippet and text_snippet in seen_texts:
                continue

            if cid:
                seen_ids.add(cid)
            if text_snippet:
                seen_texts.add(text_snippet)

            unique_chunks.append(chunk)

        return unique_chunks

    @classmethod
    def _normalize_bm25(cls, scores: List[float]) -> List[float]:
        """Scales positive BM25 scores into [0.0, 1.0] without inflating all-zero arrays."""
        if not scores:
            return []
        max_s = max(scores)
        if max_s <= 0:
            return [0.0 for _ in scores]
        return [max(0.0, s / max_s) for s in scores]

    @classmethod
    def rerank(
        cls,
        query: str,
        retrieved_chunks: List[Dict[str, Any]],
        alpha: float = 0.65,
        min_relevance_threshold: float = 0.15
    ) -> List[Dict[str, Any]]:
        """Reranks candidates using raw calibrated cosine similarity + normalized BM25 without inflating irrelevant matches."""
        if not retrieved_chunks:
            return []

        deduped = cls.deduplicate_chunks(retrieved_chunks)
        tokenized_corpus = [cls.tokenize(chunk.get("text", "")) for chunk in deduped]
        tokenized_query = cls.tokenize(query)

        if not tokenized_corpus or not tokenized_query:
            return [c for c in deduped if c.get("similarity_score", 0.0) >= min_relevance_threshold]

        try:
            bm25 = BM25Okapi(tokenized_corpus)
            raw_bm25_scores = list(bm25.get_scores(tokenized_query))
            norm_bm25_scores = cls._normalize_bm25(raw_bm25_scores)

            # BM25Okapi yields 0 when corpus has <=2 chunks and terms appear in all chunks;
            # fall back to direct query-term overlap ratio so tiny corpora still score lexical matches.
            if max(norm_bm25_scores, default=0.0) == 0.0 and len(deduped) <= 2:
                q_set = set(tokenized_query)
                norm_bm25_scores = [
                    round(len(q_set & set(doc_tokens)) / max(1, len(q_set)), 4)
                    for doc_tokens in tokenized_corpus
                ]

            scored: List[Dict[str, Any]] = []
            for idx, chunk in enumerate(deduped):
                raw_vec_score = max(0.0, min(1.0, float(chunk.get("similarity_score", 0.0))))
                b_score = norm_bm25_scores[idx]

                # Hybrid blend using calibrated raw vector similarity (never stretched to 1.0)
                hybrid_score = (alpha * raw_vec_score) + ((1.0 - alpha) * b_score)

                # Reject unrelated noise where vector similarity is negligible AND BM25 is weak
                if raw_vec_score < min_relevance_threshold and hybrid_score < min_relevance_threshold:
                    continue

                chunk["raw_vector_score"] = round(raw_vec_score, 4)
                chunk["bm25_score"] = round(float(b_score), 4)
                chunk["hybrid_score"] = round(float(hybrid_score), 4)
                chunk["similarity_score"] = round(float(max(raw_vec_score, hybrid_score)), 4)

                fn = chunk.get("filename", "Document")
                pg = chunk.get("page_number", 1)
                sec = chunk.get("section") or chunk.get("heading") or "General"
                chunk["selection_reason"] = (
                    f"Selected from '{fn}' (Page {pg}, {sec}) — Hybrid Score: {chunk['hybrid_score']:.2f} "
                    f"(Cosine: {raw_vec_score*100:.0f}%, BM25: {b_score*100:.0f}%)."
                )
                scored.append(chunk)

            scored.sort(key=lambda x: x["hybrid_score"], reverse=True)
            return scored
        except Exception as e:
            logger.warning(f"Reranking fallback: {e}")
            filtered = [c for c in deduped if c.get("similarity_score", 0.0) >= min_relevance_threshold]
            for c in filtered:
                c["selection_reason"] = f"Selected from '{c.get('filename')}' (Page {c.get('page_number')}) via cosine similarity."
            filtered.sort(key=lambda x: x.get("similarity_score", 0.0), reverse=True)
            return filtered
