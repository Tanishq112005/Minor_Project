import hashlib
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DocumentItem(BaseModel):
    """Document entity for vector DB injection."""

    text: str = Field(..., min_length=1, description="Content text to embed and index")
    id: Optional[str] = Field(None, description="Optional custom unique vector ID")
    metadata: Optional[Dict[str, Any]] = Field(
        default_factory=dict, description="Custom metadata attributes (title, category, source, etc.)"
    )


class InjectSingleRequest(BaseModel):
    """Payload to inject a single document into the vector database."""

    text: str = Field(..., min_length=1, description="Content text to embed and store")
    id: Optional[str] = Field(None, description="Optional custom vector ID")
    namespace: Optional[str] = Field("default", description="Vector database namespace")
    metadata: Optional[Dict[str, Any]] = Field(
        default_factory=dict, description="Metadata dictionary to attach with vector"
    )


class InjectBatchRequest(BaseModel):
    """Payload to batch-inject multiple documents into the vector database."""

    documents: List[DocumentItem] = Field(
        ..., min_items=1, description="List of documents to embed and index"
    )
    namespace: Optional[str] = Field("default", description="Vector database namespace")


class InjectKnowledgeRequest(BaseModel):
    """Payload to inject or refresh pre-curated IIIT Bhagalpur knowledge."""

    namespace: Optional[str] = Field("iiit_bhagalpur", description="Target namespace")
    force: bool = Field(False, description="Whether to force re-indexing")


class VectorSearchRequest(BaseModel):
    """Payload for developer similarity search across vector database."""

    query: str = Field(..., min_length=1, description="Natural language search query")
    top_k: int = Field(5, ge=1, le=50, description="Maximum number of results to return")
    namespace: Optional[str] = Field("default", description="Vector database namespace")
    filter: Optional[Dict[str, Any]] = Field(None, description="Optional metadata filter")


class DeleteVectorRequest(BaseModel):
    """Payload for deleting vectors from the database."""

    ids: Optional[List[str]] = Field(None, description="List of vector IDs to remove")
    delete_all: bool = Field(False, description="Wipe all vectors in specified namespace")
    namespace: Optional[str] = Field("default", description="Target namespace")


class InjectResponse(BaseModel):
    """Response returned after vector injection."""

    status: str
    count: int
    namespace: str
    ids: List[str]
    message: str


class VectorSearchMatch(BaseModel):
    """Individual match returned from vector search."""

    id: str
    score: float
    text: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class VectorSearchResponse(BaseModel):
    """Response returned from vector search."""

    query: str
    count: int
    namespace: str
    matches: List[VectorSearchMatch]


class DeleteResponse(BaseModel):
    """Response returned after deleting vectors."""

    status: str
    namespace: str
    message: str


class VectorStatsResponse(BaseModel):
    """Statistics about current vector index."""

    dimension: int
    total_vector_count: int
    namespaces: Dict[str, Any]
    backend: str
