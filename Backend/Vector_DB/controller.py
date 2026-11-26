import logging
from typing import Optional
from Vector_DB.repositories import VectorDBRepository, vector_db_repository
from Vector_DB.schemas import (
    DeleteResponse,
    DeleteVectorRequest,
    InjectBatchRequest,
    InjectKnowledgeRequest,
    InjectResponse,
    InjectSingleRequest,
    VectorSearchMatch,
    VectorSearchRequest,
    VectorSearchResponse,
    VectorStatsResponse,
)

logger = logging.getLogger(__name__)


class VectorDBController:
    """Class-based controller for vector database management and injection."""

    def __init__(self, repository: Optional[VectorDBRepository] = None):
        self.repo = repository or vector_db_repository

    def inject_single(self, payload: InjectSingleRequest) -> InjectResponse:
        """Inject a single text into the vector database."""
        res = self.repo.inject_single(
            text=payload.text,
            vector_id=payload.id,
            metadata=payload.metadata,
            namespace=payload.namespace or "default",
        )
        return InjectResponse(
            status=res["status"],
            count=res["count"],
            namespace=res["namespace"],
            ids=res["ids"],
            message=res["message"],
        )

    def inject_batch(self, payload: InjectBatchRequest) -> InjectResponse:
        """Batch-inject multiple documents into the vector database."""
        docs_data = [doc.model_dump() for doc in payload.documents]
        res = self.repo.inject_batch(
            documents=docs_data,
            namespace=payload.namespace or "default",
        )
        return InjectResponse(
            status=res["status"],
            count=res["count"],
            namespace=res["namespace"],
            ids=res["ids"],
            message=res["message"],
        )

    def inject_knowledge(self, payload: InjectKnowledgeRequest) -> InjectResponse:
        """Inject curated institutional knowledge into the specified namespace."""
        res = self.repo.inject_knowledge(
            namespace=payload.namespace or "iiit_bhagalpur",
            force=payload.force,
        )
        return InjectResponse(
            status=res["status"],
            count=res["count"],
            namespace=res["namespace"],
            ids=res["ids"],
            message=res["message"],
        )

    def search_vectors(self, payload: VectorSearchRequest) -> VectorSearchResponse:
        """Execute similarity search against the vector database."""
        ns = payload.namespace or "default"
        matches_raw = self.repo.search(
            query=payload.query,
            top_k=payload.top_k,
            namespace=ns,
            filter=payload.filter,
        )
        matches = [
            VectorSearchMatch(
                id=m["id"],
                score=m["score"],
                text=m.get("text"),
                metadata=m.get("metadata", {}),
            )
            for m in matches_raw
        ]
        return VectorSearchResponse(
            query=payload.query,
            count=len(matches),
            namespace=ns,
            matches=matches,
        )

    def delete_vectors(self, payload: DeleteVectorRequest) -> DeleteResponse:
        """Delete vectors by IDs or wipe an entire namespace."""
        res = self.repo.delete(
            ids=payload.ids,
            delete_all=payload.delete_all,
            namespace=payload.namespace or "default",
        )
        return DeleteResponse(
            status=res["status"],
            namespace=res["namespace"],
            message=res["message"],
        )

    def get_stats(self) -> VectorStatsResponse:
        """Retrieve overall vector index statistics."""
        raw_stats = self.repo.get_stats()
        return VectorStatsResponse(
            dimension=raw_stats.get("dimension", 384),
            total_vector_count=raw_stats.get("total_vector_count", 0),
            namespaces=raw_stats.get("namespaces", {}),
            backend=raw_stats.get("backend", "pinecone"),
        )


vector_db_controller = VectorDBController()
