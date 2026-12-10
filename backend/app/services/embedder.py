import hashlib
import re
from collections import OrderedDict
from typing import List
import numpy as np
from tenacity import retry, stop_after_attempt, wait_exponential
from app.core.config import settings
from app.core.logging import logger

try:
    from google import genai
    HAS_GOOGLE_GENAI = True
except ImportError:
    HAS_GOOGLE_GENAI = False


class EmbeddingService:
    """Enterprise Bounded-LRU Cached & Batching Embedding Service."""

    def __init__(self, api_key: str = None, max_cache_size: int = 2048):
        self.api_key = api_key if api_key is not None else settings.GEMINI_API_KEY
        self.dimension = 768
        self.max_cache_size = max_cache_size
        self._cache: OrderedDict[str, List[float]] = OrderedDict()

        if self.api_key and HAS_GOOGLE_GENAI:
            self.client = genai.Client(api_key=self.api_key)
        else:
            if not self.api_key:
                logger.warning("GEMINI_API_KEY not configured. Falling back to deterministic local embeddings.")
            self.client = None

    def _get_cached(self, key: str):
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key]
        return None

    def _set_cached(self, key: str, vec: List[float]):
        self._cache[key] = vec
        self._cache.move_to_end(key)
        while len(self._cache) > self.max_cache_size:
            self._cache.popitem(last=False)

    def _fallback_embedding(self, text: str) -> List[float]:
        """Generates a deterministic 768-dimensional normalized feature vector using word and character n-gram hashing."""
        if not text or not text.strip():
            return [0.0] * self.dimension

        vec = np.zeros(self.dimension, dtype=np.float32)
        clean_text = text.lower()
        words = re.findall(r'\w+', clean_text)

        for word in words:
            if len(word) > 1:
                idx = int(hashlib.md5(word.encode("utf-8")).hexdigest(), 16) % self.dimension
                vec[idx] += 2.0

        for i in range(max(0, len(clean_text) - 2)):
            ngram = clean_text[i:i + 3]
            idx = int(hashlib.md5(ngram.encode("utf-8")).hexdigest(), 16) % self.dimension
            vec[idx] += 0.5

        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm

        return vec.tolist()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=False
    )
    def embed_single(self, text: str) -> List[float]:
        clean_t = text.strip()
        cache_key = hashlib.md5(clean_t.encode("utf-8")).hexdigest()
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        if not self.client:
            vec = self._fallback_embedding(clean_t)
            self._set_cached(cache_key, vec)
            return vec

        try:
            res = self.client.models.embed_content(
                model="text-embedding-004",
                contents=clean_t
            )
            vec = list(res.embeddings[0].values) if hasattr(res, "embeddings") else list(res.embedding.values)
            self._set_cached(cache_key, vec)
            return vec
        except Exception as e:
            logger.error(f"Gemini API embedding call failed: {e}. Using deterministic fallback vector.")
            vec = self._fallback_embedding(clean_t)
            self._set_cached(cache_key, vec)
            return vec

    def embed_documents(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        if not texts:
            return []
        logger.info(f"Generating embeddings for {len(texts)} document chunks in batches of {batch_size}...")
        all_embeddings: List[List[float]] = []

        for i in range(0, len(texts), batch_size):
            batch = [t.strip() for t in texts[i:i + batch_size]]
            if self.client:
                try:
                    res = self.client.models.embed_content(
                        model="text-embedding-004",
                        contents=batch
                    )
                    if hasattr(res, "embeddings") and len(res.embeddings) == len(batch):
                        for t, emb in zip(batch, res.embeddings):
                            vec = list(emb.values)
                            self._set_cached(hashlib.md5(t.encode("utf-8")).hexdigest(), vec)
                            all_embeddings.append(vec)
                        continue
                except Exception as e:
                    logger.warning(f"Batch embedding failed, falling back to item-level embed: {e}")

            for t in batch:
                all_embeddings.append(self.embed_single(t))

        logger.info(f"Successfully generated {len(all_embeddings)} embedding vectors.")
        return all_embeddings

    def embed_query(self, query: str) -> List[float]:
        return self.embed_single(query)
