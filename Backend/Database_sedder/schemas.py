from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ScrapedFactMetadata(BaseModel):
    """Metadata attributes aligned with Pinecone vector DB requirements."""

    title: str = Field(..., description="Short descriptive title of the fact")
    category: str = Field(default="General", description="Knowledge category")
    source_url: str = Field(..., description="Original URL from which the fact was extracted")
    confidence: float = Field(default=0.95, description="Extraction confidence score (0.0 to 1.0)")
    scraped_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of scraping",
    )


class ScrapedFact(BaseModel):
    """Atomic factual document matching Vector DB injection schema."""

    id: str = Field(..., description="Unique kebab-case document ID")
    text: str = Field(..., min_length=10, description="Self-contained Markdown text of the fact")
    metadata: ScrapedFactMetadata


class ExtractFactsRequest(BaseModel):
    """Input payload to scrape a website and extract vector-ready facts."""

    url: str = Field(..., description="URL of the website to scrape")
    category: Optional[str] = Field(
        default="General",
        description="Category hint (e.g. Admissions, Placements, Campus, Academics)",
    )
    max_facts: int = Field(
        default=8,
        ge=1,
        le=25,
        description="Maximum number of facts to extract",
    )
    include_raw_text: bool = Field(
        default=False,
        description="Whether to include scraped text preview in response",
    )


class ExtractFactsResponse(BaseModel):
    """Output payload containing reviewed vector-ready facts."""

    status: str = "success"
    url: str
    page_title: Optional[str] = None
    facts_extracted: int
    facts: List[ScrapedFact]
    raw_content_preview: Optional[str] = None


class SeedFromUrlRequest(BaseModel):
    """Input payload to scrape, extract, and optionally upsert facts into Vector DB."""

    url: str = Field(..., description="URL of the website to scrape")
    category: Optional[str] = Field(default="General", description="Category hint")
    max_facts: int = Field(default=8, ge=1, le=25)
    namespace: str = Field(
        default="iiit_bhagalpur",
        description="Pinecone vector database namespace",
    )
    auto_inject: bool = Field(
        default=True,
        description="If True, automatically upserts the extracted facts into vector DB",
    )


class SeedFromUrlResponse(BaseModel):
    """Response returned after scraping and injecting into Vector DB."""

    status: str
    url: str
    namespace: str
    facts_extracted: int
    facts_injected: int
    facts: List[ScrapedFact]


class PreviewUrlRequest(BaseModel):
    """Request to inspect scraped website content without LLM extraction."""

    url: str = Field(..., description="URL of the webpage to scrape and preview")


class PreviewUrlResponse(BaseModel):
    """Response with basic stats and text sample from scraped webpage."""

    status: str = "success"
    url: str
    page_title: Optional[str] = None
    character_count: int
    word_count: int
    content_sample: str


class StoreReviewedFactsRequest(BaseModel):
    """Payload for developer to store human-reviewed facts into the vector database."""

    facts: List[ScrapedFact] = Field(
        ..., min_length=1, description="List of reviewed fact objects"
    )
    namespace: str = Field(
        default="iiit_bhagalpur", description="Target Pinecone vector namespace"
    )


class StoreReviewedFactsResponse(BaseModel):
    """Response returned after storing reviewed facts."""

    status: str = "success"
    namespace: str
    facts_stored: int
    fact_ids: List[str]
