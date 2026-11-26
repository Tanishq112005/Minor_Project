from fastapi import APIRouter, Depends, status
from Vector_DB.controller import VectorDBController, vector_db_controller
from Vector_DB.schemas import (
    DeleteResponse,
    DeleteVectorRequest,
    InjectBatchRequest,
    InjectKnowledgeRequest,
    InjectResponse,
    InjectSingleRequest,
    VectorSearchResponse,
    VectorSearchRequest,
    VectorStatsResponse,
)
from middleware.developer_middleware import require_developer
from middleware.rate_limiter import rate_limiter

# Strict security: all vector DB routes strictly require developer credentials
vector_db_router = APIRouter(
    prefix="/vector-db",
    tags=["vector-db"],
    dependencies=[Depends(require_developer)],
)


@vector_db_router.post(
    "/inject",
    response_model=InjectResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(rate_limiter(max_requests=60, window_seconds=60, key_prefix="vdb_inject"))
    ],
)
def inject_single_document(
    payload: InjectSingleRequest,
    controller: VectorDBController = Depends(lambda: vector_db_controller),
):
    """Developer endpoint to embed and inject a single document into the vector database."""
    return controller.inject_single(payload)


@vector_db_router.post(
    "/inject/batch",
    response_model=InjectResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(rate_limiter(max_requests=30, window_seconds=60, key_prefix="vdb_batch"))
    ],
)
def inject_batch_documents(
    payload: InjectBatchRequest,
    controller: VectorDBController = Depends(lambda: vector_db_controller),
):
    """Developer endpoint to batch embed and inject multiple documents into the vector database."""
    return controller.inject_batch(payload)


@vector_db_router.post(
    "/inject/knowledge",
    response_model=InjectResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(rate_limiter(max_requests=10, window_seconds=60, key_prefix="vdb_knowledge"))
    ],
)
def inject_institutional_knowledge(
    payload: InjectKnowledgeRequest,
    controller: VectorDBController = Depends(lambda: vector_db_controller),
):
    """Developer endpoint to inject curated IIIT Bhagalpur institutional knowledge."""
    return controller.inject_knowledge(payload)


@vector_db_router.post(
    "/search",
    response_model=VectorSearchResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=60, window_seconds=60, key_prefix="vdb_search"))
    ],
)
def search_vector_db(
    payload: VectorSearchRequest,
    controller: VectorDBController = Depends(lambda: vector_db_controller),
):
    """Developer endpoint to query the vector database and retrieve ranked matches with scores."""
    return controller.search_vectors(payload)


@vector_db_router.delete(
    "/delete",
    response_model=DeleteResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=20, window_seconds=60, key_prefix="vdb_delete"))
    ],
)
def delete_vector_documents(
    payload: DeleteVectorRequest,
    controller: VectorDBController = Depends(lambda: vector_db_controller),
):
    """Developer endpoint to delete vectors by IDs or wipe an entire namespace."""
    return controller.delete_vectors(payload)


@vector_db_router.get(
    "/stats",
    response_model=VectorStatsResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=60, window_seconds=60, key_prefix="vdb_stats"))
    ],
)
def get_vector_db_stats(
    controller: VectorDBController = Depends(lambda: vector_db_controller),
):
    """Developer endpoint to view vector index statistics across all namespaces."""
    return controller.get_stats()
