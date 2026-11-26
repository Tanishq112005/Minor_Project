from typing import List, Optional
from Embedding.schemas import (
    BatchEmbeddingResponse,
    ConvertBatchRequest,
    ConvertTextRequest,
    EmbeddingResponse,
    TextSimilarityRequest,
    TextSimilarityResponse,
)
from Embedding.service import TextEmbeddingService, text_embedding_service


class EmbeddingController:
    """Class-based controller handling text-to-embedding conversions."""

    def __init__(self, service: Optional[TextEmbeddingService] = None):
        self.service = service or text_embedding_service

    def convert_text(self, payload: ConvertTextRequest) -> EmbeddingResponse:
        """Convert a single text into a 384-dimensional embedding vector."""
        vec = self.service.convert_text_to_embedding(payload.text)
        return EmbeddingResponse(
            embedding=vec,
            dimension=self.service.get_dimension(),
            model=self.service.get_model_name(),
        )

    def convert_batch(self, payload: ConvertBatchRequest) -> BatchEmbeddingResponse:
        """Convert a batch of text strings into 384-dimensional embedding vectors."""
        vecs = self.service.convert_texts_to_embeddings(payload.texts)
        return BatchEmbeddingResponse(
            embeddings=vecs,
            count=len(vecs),
            dimension=self.service.get_dimension(),
            model=self.service.get_model_name(),
        )

    def calculate_similarity(self, payload: TextSimilarityRequest) -> TextSimilarityResponse:
        """Compute the cosine similarity score between two input texts."""
        score = self.service.calculate_similarity(payload.text1, payload.text2)
        return TextSimilarityResponse(
            similarity=score,
            text1=payload.text1,
            text2=payload.text2,
        )


embedding_controller = EmbeddingController()
