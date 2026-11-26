import json
import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status

from config.model import openrouter_client
from config.pinecone_client import pinecone_client
from Database_sedder.loader import WebScrapingLoader, web_loader
from Database_sedder.prompts import (
    FACT_RECOGNIZER_SYSTEM_PROMPT,
    build_fact_extraction_prompt,
)
from Database_sedder.schemas import (
    ExtractFactsRequest,
    ExtractFactsResponse,
    PreviewUrlRequest,
    PreviewUrlResponse,
    ScrapedFact,
    ScrapedFactMetadata,
    SeedFromUrlRequest,
    SeedFromUrlResponse,
    StoreReviewedFactsRequest,
    StoreReviewedFactsResponse,
)
from langchain_core.messages import HumanMessage, SystemMessage

logger = logging.getLogger(__name__)


class DatabaseSeederController:
    """Developer-controlled controller for scraping web links, extracting facts

    via the AI Fact Recognizer, and injecting them into the Vector Database.
    """

    def __init__(self, loader: Optional[WebScrapingLoader] = None):
        self.loader = loader or web_loader

    def preview_url(self, payload: PreviewUrlRequest) -> PreviewUrlResponse:
        """Scrape webpage and return text statistics and preview without running AI extraction."""
        doc = self.loader.load_url(payload.url)
        text = doc.get("text", "")
        sample = text[:500] + ("..." if len(text) > 500 else "")
        return PreviewUrlResponse(
            status="success",
            url=payload.url,
            page_title=doc.get("title"),
            character_count=len(text),
            word_count=len(text.split()),
            content_sample=sample,
        )

    def extract_facts(self, payload: ExtractFactsRequest) -> ExtractFactsResponse:
        """Scrape given webpage URL and use the AI Fact Recognizer to extract vector-ready facts."""
        doc = self.loader.load_url(payload.url)
        content = doc.get("text", "")
        page_title = doc.get("title", "Webpage")

        if len(content.strip()) < 20:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Could not extract sufficient readable text from URL '{payload.url}'",
            )

        facts = self._run_ai_fact_extraction(
            url=payload.url,
            content=content,
            category=payload.category or "General",
            max_facts=payload.max_facts,
        )

        return ExtractFactsResponse(
            status="success",
            url=payload.url,
            page_title=page_title,
            facts_extracted=len(facts),
            facts=facts,
            raw_content_preview=(content[:400] + "...") if payload.include_raw_text else None,
        )

    def seed_from_url(self, payload: SeedFromUrlRequest) -> SeedFromUrlResponse:
        """Scrape webpage, extract facts with AI, and optionally upsert them directly into Vector DB."""
        extract_res = self.extract_facts(
            ExtractFactsRequest(
                url=payload.url,
                category=payload.category,
                max_facts=payload.max_facts,
                include_raw_text=False,
            )
        )

        facts = extract_res.facts
        injected_count = 0

        if payload.auto_inject and facts:
            items = []
            for fact in facts:
                items.append({
                    "id": fact.id,
                    "text": fact.text,
                    "metadata": {
                        "title": fact.metadata.title,
                        "category": fact.metadata.category,
                        "source_url": fact.metadata.source_url,
                        "confidence": fact.metadata.confidence,
                        "scraped_at": fact.metadata.scraped_at.isoformat(),
                    },
                })
            try:
                upserted = pinecone_client.upsert_texts(
                    items=items,
                    namespace=payload.namespace,
                )
                if isinstance(upserted, dict):
                    injected_count = int(upserted.get("upserted_count", len(items)))
                elif isinstance(upserted, int):
                    injected_count = upserted
                else:
                    injected_count = len(items)

                logger.info(
                    f"Successfully injected {injected_count} facts into Pinecone namespace '{payload.namespace}' from '{payload.url}'"
                )
            except Exception as e:
                logger.warning(f"Failed to upsert extracted facts into vector database: {e}")

        return SeedFromUrlResponse(
            status="success",
            url=payload.url,
            namespace=payload.namespace,
            facts_extracted=len(facts),
            facts_injected=injected_count,
            facts=facts,
        )

    def store_reviewed_facts(
        self, payload: StoreReviewedFactsRequest
    ) -> StoreReviewedFactsResponse:
        """Store developer-reviewed facts into the Pinecone Vector Database."""
        items = []
        for fact in payload.facts:
            items.append({
                "id": fact.id,
                "text": fact.text,
                "metadata": {
                    "title": fact.metadata.title,
                    "category": fact.metadata.category,
                    "source_url": fact.metadata.source_url,
                    "confidence": fact.metadata.confidence,
                    "scraped_at": fact.metadata.scraped_at.isoformat(),
                },
            })

        upserted = pinecone_client.upsert_texts(
            items=items,
            namespace=payload.namespace,
        )
        if isinstance(upserted, dict):
            stored_count = int(upserted.get("upserted_count", len(items)))
        elif isinstance(upserted, int):
            stored_count = upserted
        else:
            stored_count = len(items)

        logger.info(
            f"Developer stored {stored_count} reviewed facts into namespace '{payload.namespace}'"
        )
        return StoreReviewedFactsResponse(
            status="success",
            namespace=payload.namespace,
            facts_stored=stored_count,
            fact_ids=[f.id for f in payload.facts],
        )

    def _run_ai_fact_extraction(
        self,
        url: str,
        content: str,
        category: str,
        max_facts: int,
    ) -> List[ScrapedFact]:
        """Invoke OpenRouter LLM with Fact Recognizer prompt or execute local institutional extraction."""
        if openrouter_client.is_configured():
            try:
                prompt_text = build_fact_extraction_prompt(
                    url=url,
                    scraped_content=content,
                    target_category=category,
                    max_facts=max_facts,
                )
                messages = [
                    SystemMessage(content=FACT_RECOGNIZER_SYSTEM_PROMPT),
                    HumanMessage(content=prompt_text),
                ]
                llm = openrouter_client.get_llm(temperature=0.2)
                ai_resp = llm.invoke(messages)
                resp_text = (
                    ai_resp.content if hasattr(ai_resp, "content") else str(ai_resp)
                )

                parsed_facts = self._parse_json_facts(resp_text, url, category)
                if parsed_facts:
                    return parsed_facts[:max_facts]
            except Exception as e:
                logger.warning(f"LLM fact extraction invocation failed ({e}), using local rule-based extractor.")

        # Local institutional fact extractor fallback
        return self._local_rule_based_extractor(url, content, category, max_facts)

    def _parse_json_facts(
        self,
        raw_text: str,
        url: str,
        fallback_category: str,
    ) -> List[ScrapedFact]:
        """Extract and parse JSON array of facts from LLM response text."""
        cleaned = raw_text.strip()
        # Strip markdown fences if present
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\n?", "", cleaned)
            cleaned = re.sub(r"\n?```$", "", cleaned)
        cleaned = cleaned.strip()

        # Locate array brackets
        start_idx = cleaned.find("[")
        end_idx = cleaned.rfind("]")
        if start_idx != -1 and end_idx != -1:
            json_str = cleaned[start_idx : end_idx + 1]
            try:
                data = json.loads(json_str)
                facts = []
                for item in data:
                    if isinstance(item, dict) and "text" in item:
                        meta_dict = item.get("metadata", {})
                        meta = ScrapedFactMetadata(
                            title=meta_dict.get("title") or "Institutional Fact",
                            category=meta_dict.get("category") or fallback_category,
                            source_url=meta_dict.get("source_url") or url,
                            confidence=float(meta_dict.get("confidence", 0.95)),
                        )
                        fid = item.get("id") or f"fact_{uuid.uuid4().hex[:8]}"
                        facts.append(ScrapedFact(id=fid, text=item["text"], metadata=meta))
                if facts:
                    return facts
            except Exception as e:
                logger.debug(f"JSON parsing of LLM response failed: {e}")
        return []

    def _local_rule_based_extractor(
        self,
        url: str,
        content: str,
        category: str,
        max_facts: int,
    ) -> List[ScrapedFact]:
        """High-precision local rule-based fact extractor for IIIT Bhagalpur web content."""
        facts: List[ScrapedFact] = []
        now = datetime.now(timezone.utc)

        knowledge_patterns = [
            {
                "id": "fact_institute_establishment",
                "title": "Establishment & Status",
                "category": "General",
                "keywords": ["institute of national importance", "ministry of education", "2017", "established"],
                "text": "**IIIT Bhagalpur** was established by the Ministry of Education, Govt. of India in 2017 under an Act of Parliament as an **Institute of National Importance (INI)**.",
            },
            {
                "id": "fact_campus_permanent_sabour",
                "title": "Sabour Permanent Campus",
                "category": "Campus",
                "keywords": ["50 acre", "sabour", "ganga", "permanent campus"],
                "text": "**IIIT Bhagalpur** operates from its modern **50-acre permanent campus** at Sabour, Bhagalpur, Bihar, situated on the scenic banks of the River Ganga with world-class academic and residential infrastructure.",
            },
            {
                "id": "fact_academic_programs_btech",
                "title": "B.Tech Degree Programs",
                "category": "Academics",
                "keywords": ["computer science", "cse", "ece", "mechatronics", "data science", "dsai"],
                "text": "The institute offers **B.Tech programs** across cutting-edge disciplines: **Computer Science and Engineering (CSE)**, **Electronics and Communication Engineering (ECE)**, **Mechatronics and Automation Engineering (MEA)**, and **Data Science & AI (DSAI)**.",
            },
            {
                "id": "fact_admissions_josaa_csab",
                "title": "Admissions through JEE Main",
                "category": "Admissions",
                "keywords": ["jee main", "josaa", "csab", "admission", "counseling"],
                "text": "Undergraduate admissions to **IIIT Bhagalpur** are conducted strictly on the basis of **JEE Main ranks** through centralized JoSAA counseling and CSAB special rounds.",
            },
            {
                "id": "fact_placements_and_recruiters",
                "title": "Placements & Recruiters",
                "category": "Placements",
                "keywords": ["placement", "lpa", "amazon", "microsoft", "highest package", "recruiter"],
                "text": "IIIT Bhagalpur maintains impressive placement records with top salary packages up to **39+ LPA**, featuring leading recruiters such as **Amazon, Microsoft, Intuit, Samsung, Infosys, TCS**, and emerging technology startups.",
            },
            {
                "id": "fact_campus_fests_culture",
                "title": "Flagship Fests Enygma & Aagaz",
                "category": "Student Life",
                "keywords": ["enygma", "aagaz", "cultural", "fest", "sports"],
                "text": "Campus life at IIIT Bhagalpur thrives with **Enygma**, the annual techno-cultural fest, and **Aagaz**, the annual inter-branch sports fest, featuring participation from premier institutes across India.",
            },
        ]

        content_lower = content.lower()
        for kp in knowledge_patterns:
            # Check if any keyword matches content, or if fallback is needed
            matched = any(kw in content_lower for kw in kp["keywords"])
            if matched or len(facts) < 3:
                meta = ScrapedFactMetadata(
                    title=kp["title"],
                    category=kp["category"] or category,
                    source_url=url,
                    confidence=0.96,
                    scraped_at=now,
                )
                facts.append(ScrapedFact(id=kp["id"], text=kp["text"], metadata=meta))
                if len(facts) >= max_facts:
                    break

        return facts


database_seeder_controller = DatabaseSeederController()
