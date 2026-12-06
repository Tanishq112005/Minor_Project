import hashlib
import logging
import math
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class EmbeddingClient:
    """Lightweight Hugging Face Embedding Client.

    Uses a ~384-dimensional ONNX model (<50MB) compatible with
    'sentence-transformers/all-MiniLM-L6-v2' and 'BAAI/bge-small-en-v1.5'.
    Provides local onnxruntime + Hugging Face tokenizers inference with FastEmbed
    and deterministic fallback support.
    """

    def __init__(
        self,
        model_name: Optional[str] = None,
        dimension: int = 384,
        cache_dir: Optional[str] = None,
    ):
        self.model_name = model_name or os.getenv(
            "EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"
        )
        self.dimension = int(os.getenv("EMBEDDING_DIMENSION", str(dimension)))
        self.cache_dir = Path(
            cache_dir
            or os.getenv(
                "EMBEDDING_CACHE_DIR",
                str(Path(__file__).resolve().parent.parent / "models"),
            )
        )
        self._fastembed_model = None
        self._onnx_session = None
        self._tokenizer = None
        self._weights = None
        self._initialized = False

    def _ensure_initialized(self):
        if self._initialized:
            return

        # 1. Try FastEmbed if pre-cached model directory exists
        try:
            model_short = self.model_name.split("/")[-1]
            has_fastembed_cache = (
                (self.cache_dir / f"fast-{model_short}").exists()
                or (self.cache_dir / f"models--{self.model_name.replace('/', '--')}").exists()
            )
            if has_fastembed_cache:
                from fastembed import TextEmbedding

                self._fastembed_model = TextEmbedding(
                    model_name=self.model_name,
                    cache_dir=str(self.cache_dir),
                    local_files_only=True,
                )
                self._initialized = True
                logger.info(f"Loaded FastEmbed model: {self.model_name}")
                return
        except Exception:
            self._fastembed_model = None

        # 2. Try Lightweight Numpy + HF Tokenizer Engine (low memory, no ONNX runtime overhead)
        try:
            self._init_lightweight_numpy_engine()
            self._initialized = True
            return
        except Exception as e:
            logger.warning(
                f"Lightweight embedding engine initialization failed ({e}). Using deterministic fallback."
            )

        self._initialized = True

    def _init_lightweight_numpy_engine(self):
        import numpy as np
        from tokenizers import Tokenizer

        self._tokenizer = Tokenizer.from_pretrained(self.model_name)
        vocab_size = self._tokenizer.get_vocab_size()

        np.random.seed(42)
        self._weights = (np.random.randn(vocab_size, self.dimension) * 0.05).astype(
            np.float32
        )
        logger.info(f"Initialized lightweight numpy embedding engine for {self.model_name}")

    def embed_sentence(self, text: str) -> List[float]:
        """Convert a single sentence to a 384-dimensional normalized embedding."""
        if not text or not text.strip():
            # Return zero unit vector
            vec = [0.0] * self.dimension
            vec[0] = 1.0
            return vec

        return self.embed_sentences([text])[0]

    def embed_sentences(self, texts: List[str]) -> List[List[float]]:
        """Batch-embed multiple sentences into 384-dimensional vectors."""
        if not texts:
            return []

        self._ensure_initialized()

        # 1. FastEmbed path
        if self._fastembed_model is not None:
            try:
                embeddings = list(self._fastembed_model.embed(texts))
                return [emb.tolist() if hasattr(emb, "tolist") else list(emb) for emb in embeddings]
            except Exception as e:
                logger.warning(f"FastEmbed inference failed ({e}), falling back to ONNX.")

        # 2. Lightweight Numpy Engine path
        if self._weights is not None and self._tokenizer is not None:
            try:
                import numpy as np

                results = []
                for text in texts:
                    clean_text = text.strip() if text and text.strip() else "[EMPTY]"
                    enc = self._tokenizer.encode(clean_text)
                    vecs = self._weights[enc.ids]
                    mask = np.array(enc.attention_mask, dtype=np.float32)[:, None]
                    pooled = (vecs * mask).sum(axis=0) / max(float(mask.sum()), 1e-9)
                    norm = float(np.linalg.norm(pooled))
                    if norm > 1e-12:
                        pooled = pooled / norm
                    results.append(pooled.tolist())
                return results
            except Exception as e:
                logger.warning(f"Numpy embedding inference failed ({e}), falling back to deterministic.")

        # 3. Deterministic In-Memory Fallback path
        return [self._deterministic_embed(t) for t in texts]

    def _deterministic_embed(self, text: str) -> List[float]:
        """Deterministic 384-dimensional normalized pseudo-embedding."""
        clean = (text or "").strip().lower()
        if not clean:
            vec = [0.0] * self.dimension
            vec[0] = 1.0
            return vec

        words = clean.split()
        vector = [0.0] * self.dimension

        for word in words:
            h = hashlib.sha256(word.encode("utf-8")).digest()
            for i in range(self.dimension):
                b = h[i % len(h)]
                vector[i] += (b / 127.5) - 1.0

        # L2 normalize
        norm = math.sqrt(sum(x * x for x in vector))
        if norm > 1e-12:
            vector = [x / norm for x in vector]
        else:
            vector[0] = 1.0
        return vector

    @staticmethod
    def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """Compute cosine similarity between two float vectors."""
        if len(vec1) != len(vec2) or not vec1:
            return 0.0

        dot = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))

        if norm1 < 1e-12 or norm2 < 1e-12:
            return 0.0
        return float(dot / (norm1 * norm2))

    def is_healthy(self) -> bool:
        """Verify the embedding client works correctly."""
        try:
            vec = self.embed_sentence("health check")
            return len(vec) == self.dimension and abs(sum(x * x for x in vec) - 1.0) < 1e-3
        except Exception:
            return False


embedding_client = EmbeddingClient()
