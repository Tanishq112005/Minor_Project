from typing import List, Optional
from pydantic import BaseModel, Field


class ConvertTextRequest(BaseModel):
    text: str = Field(..., min_length=1, description="The input text to convert into an embedding")


class ConvertBatchRequest(BaseModel):
    texts: List[str] = Field(..., min_items=1, description="List of text strings to convert into embeddings")


class EmbeddingResponse(BaseModel):
    embedding: List[float] = Field(..., description="The 384-dimensional embedding vector")
    dimension: int = Field(384, description="Vector dimension")
    model: str = Field("sentence-transformers/all-MiniLM-L6-v2", description="Embedding model name")


class BatchEmbeddingResponse(BaseModel):
    embeddings: List[List[float]] = Field(..., description="List of 384-dimensional embedding vectors")
    count: int = Field(..., description="Number of embeddings generated")
    dimension: int = Field(384, description="Vector dimension")
    model: str = Field("sentence-transformers/all-MiniLM-L6-v2", description="Embedding model name")


class TextSimilarityRequest(BaseModel):
    text1: str = Field(..., min_length=1, description="First text string")
    text2: str = Field(..., min_length=1, description="Second text string")


class TextSimilarityResponse(BaseModel):
    similarity: float = Field(..., description="Cosine similarity score between -1.0 and 1.0")
    text1: str
    text2: str
