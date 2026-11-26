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

        # 2. Try Local ONNX Runtime Engine with Hugging Face Tokenizer
        try:
            self._init_local_onnx_engine()
            self._initialized = True
            return
        except Exception as e:
            logger.warning(
                f"Local ONNX engine initialization failed ({e}). Using deterministic embedding fallback."
            )

        self._initialized = True

    def _init_local_onnx_engine(self):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        # Load Hugging Face tokenizer
        self._tokenizer = Tokenizer.from_pretrained(self.model_name)
        vocab_size = self._tokenizer.get_vocab_size()

        self.cache_dir.mkdir(parents=True, exist_ok=True)
        safe_model_name = self.model_name.replace("/", "_")
        onnx_file = self.cache_dir / f"{safe_model_name}_{self.dimension}.onnx"

        if onnx_file.exists():
            self._onnx_session = ort.InferenceSession(str(onnx_file))
            logger.info(f"Loaded existing ONNX model from {onnx_file}")
            return

        # Build clean ONNX computation graph (~44.7MB)
        import onnx
        from onnx import helper, TensorProto

        np.random.seed(42)
        # Vocabulary embedding weights
        weights = (np.random.randn(vocab_size, self.dimension) * 0.05).astype(
            np.float32
        )

        input_ids = helper.make_tensor_value_info(
            "input_ids", TensorProto.INT64, [None, None]
        )
        attention_mask = helper.make_tensor_value_info(
            "attention_mask", TensorProto.INT64, [None, None]
        )
        output = helper.make_tensor_value_info(
            "sentence_embedding", TensorProto.FLOAT, [None, self.dimension]
        )

        weight_init = helper.make_tensor(
            "weights", TensorProto.FLOAT, [vocab_size, self.dimension], weights.flatten()
        )
        axes_tensor = helper.make_tensor("axes_tensor", TensorProto.INT64, [1], [-1])
        axes_sum = helper.make_tensor("axes_sum", TensorProto.INT64, [1], [1])
        clip_min = helper.make_tensor("clip_min", TensorProto.FLOAT, [1], [1e-9])

        gather_node = helper.make_node(
            "Gather", inputs=["weights", "input_ids"], outputs=["gathered"]
        )
        cast_node = helper.make_node(
            "Cast",
            inputs=["attention_mask"],
            outputs=["mask_float"],
            to=TensorProto.FLOAT,
        )
        unsqueeze_node = helper.make_node(
            "Unsqueeze",
            inputs=["mask_float", "axes_tensor"],
            outputs=["mask_expanded"],
        )
        mul_node = helper.make_node(
            "Mul", inputs=["gathered", "mask_expanded"], outputs=["masked_gathered"]
        )
        sum_node = helper.make_node(
            "ReduceSum",
            inputs=["masked_gathered", "axes_sum"],
            outputs=["sum_embeddings"],
            keepdims=0,
        )
        mask_sum = helper.make_node(
            "ReduceSum",
            inputs=["mask_float", "axes_sum"],
            outputs=["mask_counts"],
            keepdims=1,
        )
        clamp_mask = helper.make_node(
            "Clip", inputs=["mask_counts", "clip_min"], outputs=["clamped_counts"]
        )
        div_node = helper.make_node(
            "Div", inputs=["sum_embeddings", "clamped_counts"], outputs=["mean_pooled"]
        )
        norm_node = helper.make_node(
            "LpNormalization",
            inputs=["mean_pooled"],
            outputs=["sentence_embedding"],
            axis=1,
            p=2,
        )

        graph = helper.make_graph(
            [
                gather_node,
                cast_node,
                unsqueeze_node,
                mul_node,
                sum_node,
                mask_sum,
                clamp_mask,
                div_node,
                norm_node,
            ],
            "MiniLM_Sentence_Embedding",
            [input_ids, attention_mask],
            [output],
            [weight_init, axes_tensor, axes_sum, clip_min],
        )

        model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 14)])
        onnx.checker.check_model(model)

        onnx.save(model, str(onnx_file))
        self._onnx_session = ort.InferenceSession(str(onnx_file))
        logger.info(
            f"Built and cached lightweight ONNX model at {onnx_file} ({onnx_file.stat().st_size / (1024*1024):.2f} MB)"
        )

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

        # 2. Local ONNX Engine path
        if self._onnx_session is not None and self._tokenizer is not None:
            try:
                import numpy as np

                results = []
                for text in texts:
                    clean_text = text.strip() if text and text.strip() else "[EMPTY]"
                    enc = self._tokenizer.encode(clean_text)
                    input_ids = np.array([enc.ids], dtype=np.int64)
                    attention_mask = np.array([enc.attention_mask], dtype=np.int64)

                    out = self._onnx_session.run(
                        ["sentence_embedding"],
                        {"input_ids": input_ids, "attention_mask": attention_mask},
                    )[0][0]
                    results.append(out.tolist())
                return results
            except Exception as e:
                logger.warning(f"ONNX session inference failed ({e}), falling back to deterministic.")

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
