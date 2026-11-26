from fastapi import APIRouter, Depends, status
from Embedding.controller import EmbeddingController, embedding_controller
from Embedding.schemas import (
    BatchEmbeddingResponse,
    ConvertBatchRequest,
    ConvertTextRequest,
    EmbeddingResponse,
    TextSimilarityRequest,
    TextSimilarityResponse,
)
from middleware.rate_limiter import rate_limiter

embedding_router = APIRouter(prefix="/embedding", tags=["embedding"])


@embedding_router.post(
    "/convert",
    response_model=EmbeddingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(rate_limiter(max_requests=60, window_seconds=60, key_prefix="embed_convert"))],
)
def convert_text(
    payload: ConvertTextRequest,
    controller: EmbeddingController = Depends(lambda: embedding_controller),
):
    return controller.convert_text(payload)


@embedding_router.post(
    "/batch",
    response_model=BatchEmbeddingResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(rate_limiter(max_requests=30, window_seconds=60, key_prefix="embed_batch"))],
)
def convert_batch(
    payload: ConvertBatchRequest,
    controller: EmbeddingController = Depends(lambda: embedding_controller),
):
    return controller.convert_batch(payload)


@embedding_router.post(
    "/similarity",
    response_model=TextSimilarityResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(rate_limiter(max_requests=60, window_seconds=60, key_prefix="embed_sim"))],
)
def compute_similarity(
    payload: TextSimilarityRequest,
    controller: EmbeddingController = Depends(lambda: embedding_controller),
):
    return controller.calculate_similarity(payload)
