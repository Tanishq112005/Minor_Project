import logging
from typing import List, Optional
from config.embedding_client import EmbeddingClient, embedding_client

logger = logging.getLogger(__name__)


class TextEmbeddingService:
    """Class dedicated to converting text into vector embeddings.

    Wraps the underlying 384-dimensional Hugging Face ONNX embedding client,
    providing single and batch text-to-embedding conversion functions with
    L2 normalization and cosine similarity calculations.
    """

    def __init__(self, client: Optional[EmbeddingClient] = None):
        self.client = client or embedding_client
        self.dimension: int = self.client.dimension
        self.model_name: str = self.client.model_name

    def convert_text_to_embedding(self, text: str) -> List[float]:
        """Convert a single input text string into a 384-dimensional float vector."""
        if not isinstance(text, str):
            text = str(text or "")
        return self.client.embed_sentence(text)

    def convert_texts_to_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Convert a batch of text strings into a list of 384-dimensional float vectors."""
        if not texts:
            return []
        cleaned_texts = [str(t) if not isinstance(t, str) else t for t in texts]
        return self.client.embed_sentences(cleaned_texts)

    def embed_text(self, text: str) -> List[float]:
        """Alias for convert_text_to_embedding."""
        return self.convert_text_to_embedding(text)

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Alias for convert_texts_to_embeddings."""
        return self.convert_texts_to_embeddings(texts)

    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate cosine similarity score between two text strings."""
        vec1 = self.convert_text_to_embedding(text1)
        vec2 = self.convert_text_to_embedding(text2)
        return self.client.cosine_similarity(vec1, vec2)

    def get_dimension(self) -> int:
        """Return embedding vector dimension (384)."""
        return self.dimension

    def get_model_name(self) -> str:
        """Return the Hugging Face model identifier."""
        return self.model_name


# Singleton instance for application-wide use
text_embedding_service = TextEmbeddingService()
