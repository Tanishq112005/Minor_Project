from typing import Any, Dict
from fastapi import APIRouter, Depends, status
from Database_sedder.controller import (
    DatabaseSeederController,
    database_seeder_controller,
)
from Database_sedder.schemas import (
    ExtractFactsRequest,
    ExtractFactsResponse,
    PreviewUrlRequest,
    PreviewUrlResponse,
    SeedFromUrlRequest,
    SeedFromUrlResponse,
    StoreReviewedFactsRequest,
    StoreReviewedFactsResponse,
)
from middleware.developer_middleware import require_developer
from middleware.rate_limiter import rate_limiter

database_seeder_router = APIRouter(
    prefix="/database-seeder",
    tags=["database-seeder"],
    dependencies=[Depends(require_developer)],
)


@database_seeder_router.post(
    "/preview",
    response_model=PreviewUrlResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=20, window_seconds=60, key_prefix="seeder_preview"))
    ],
)
def preview_webpage(
    payload: PreviewUrlRequest,
    developer: Dict[str, Any] = Depends(require_developer),
    controller: DatabaseSeederController = Depends(lambda: database_seeder_controller),
):
    """Scrape and inspect readable content and character statistics from a webpage URL."""
    return controller.preview_url(payload=payload)


@database_seeder_router.post(
    "/extract",
    response_model=ExtractFactsResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=15, window_seconds=60, key_prefix="seeder_extract"))
    ],
)
def extract_facts_from_url(
    payload: ExtractFactsRequest,
    developer: Dict[str, Any] = Depends(require_developer),
    controller: DatabaseSeederController = Depends(lambda: database_seeder_controller),
):
    """Scrape a webpage and run the AI Fact Recognizer to generate vector-ready facts for review."""
    return controller.extract_facts(payload=payload)


@database_seeder_router.post(
    "/seed",
    response_model=SeedFromUrlResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(rate_limiter(max_requests=10, window_seconds=60, key_prefix="seeder_seed"))
    ],
)
def seed_from_url(
    payload: SeedFromUrlRequest,
    developer: Dict[str, Any] = Depends(require_developer),
    controller: DatabaseSeederController = Depends(lambda: database_seeder_controller),
):
    """Scrape webpage, extract facts via AI Fact Recognizer, and upsert directly into Pinecone vector DB."""
    return controller.seed_from_url(payload=payload)


@database_seeder_router.post(
    "/store",
    response_model=StoreReviewedFactsResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(rate_limiter(max_requests=15, window_seconds=60, key_prefix="seeder_store"))
    ],
)
def store_reviewed_facts(
    payload: StoreReviewedFactsRequest,
    developer: Dict[str, Any] = Depends(require_developer),
    controller: DatabaseSeederController = Depends(lambda: database_seeder_controller),
):
    """Store human-reviewed facts into the Vector Database on developer's own action."""
    return controller.store_reviewed_facts(payload=payload)


@database_seeder_router.get(
    "/status",
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=20, window_seconds=60, key_prefix="seeder_status"))
    ],
)
def seeder_status(
    developer: Dict[str, Any] = Depends(require_developer),
):
    """Return status of Database Seeder service and AI Fact Recognizer."""
    from config.model import openrouter_client
    from config.pinecone_client import pinecone_client

    return {
        "status": "ready",
        "service": "Database_sedder",
        "access": "developer_only",
        "ai_fact_recognizer": "active",
        "model": openrouter_client.model_name,
        "pinecone_configured": bool(
            pinecone_client.api_key
            and pinecone_client.api_key != "your_pinecone_api_key_here"
        ),
        "developer_email": developer.get("email_id") or developer.get("email"),
    }
