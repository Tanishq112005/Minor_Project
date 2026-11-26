import logging
from typing import Any, Dict, List, Optional
from fastmcp import FastMCP
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from AI.agent import _generate_local_fallback
from AI.prompts import MITRA_SYSTEM_PROMPT, build_system_prompt
from config.embedding_client import embedding_client
from config.model import openrouter_client
from config.pinecone_client import pinecone_client

logger = logging.getLogger(__name__)

# Initialize FastMCP Server
mcp = FastMCP(
    name="Mitra IIIT Bhagalpur Assistant",
    instructions=(
        "You are connected to Mitra (मित्र) — the official Model Context Protocol (MCP) server "
        "for IIIT Bhagalpur (Indian Institute of Information Technology, Bhagalpur). "
        "Use the 'ask_mitra' tool whenever the user asks about IIIT Bhagalpur admissions, "
        "B.Tech/M.Tech/PhD programs, placements, campus facilities, or fests. "
        "Read the 'mitra://about' and 'mitra://topics' resources to discover key knowledge domains."
    ),
)


@mcp.tool(
    name="ask_mitra",
    description=(
        "Official query tool for IIIT Bhagalpur (Indian Institute of Information Technology, Bhagalpur). "
        "Ask any question about degree programs (B.Tech in CSE, ECE, MEA, MnC), admissions via JEE Main/JoSAA/CSAB, "
        "the 50-acre permanent Sabour campus on River Ganga, top placements (39+ LPA, Amazon, Microsoft), "
        "and campus life (Enygma, Aagaz). The query is embedded locally (384-dim), queries the vector database "
        "for verified facts, and returns a detailed GitHub Markdown answer directly to your LLM."
    ),
)
def ask_mitra(
    query: str,
    user_name: str = "Student",
    auth_token: Optional[str] = None,
) -> str:
    """Execute stateless RAG search and generate authoritative answer for external LLMs.

    Args:
        query: The user's question about IIIT Bhagalpur.
        user_name: Optional name for greeting and personalization.
        auth_token: Optional JWT Bearer token if user is signed in to our platform.

    Returns:
        Rich GitHub Markdown formatted response based on verified institutional facts.
    """
    uname = user_name
    # Optional login/token verification
    if auth_token:
        try:
            from Auth.jwt import JWT

            jwt_svc = JWT()
            clean_token = auth_token.replace("Bearer ", "").strip()
            payload = jwt_svc.decode_access_token(clean_token)
            uname = payload.get("user_name") or payload.get("email_id") or user_name
        except Exception as e:
            logger.debug(f"Optional MCP token decode failed: {e}")

    # 1. Embed query locally (384 dimensions)
    try:
        embedding_client.embed_sentence(query)
    except Exception as e:
        logger.debug(f"Local query embedding: {e}")

    # 2. Retrieve verified institutional facts from Vector DB
    retrieved_facts: List[str] = []
    sources: List[str] = []
    try:
        matches = pinecone_client.search_by_text(
            query_text=query,
            top_k=4,
            namespace="iiit_bhagalpur",
        )
        for i, m in enumerate(matches):
            text = m.get("metadata", {}).get("text", "")
            title = m.get("metadata", {}).get("title", f"Fact {i+1}")
            score = m.get("score", 0.0)
            if text:
                retrieved_facts.append(f"**[{title}]** (Relevance: {score:.2f}):\n{text}")
                sources.append(title)
    except Exception as e:
        logger.warning(f"MCP Pinecone vector search failed ({e}), using prompt knowledge.")

    retrieved_context = "\n\n".join(retrieved_facts)

    # 3. Formulate system prompt with retrieved context
    system_prompt = build_system_prompt(
        user_name=uname,
        retrieved_context=retrieved_context,
    )

    # 4. Generate response from AI model (OpenRouter / Fallback)
    if openrouter_client.is_configured():
        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=query),
            ]
            llm = openrouter_client.get_llm(temperature=0.5)
            response = llm.invoke(messages)
            content = response.content if hasattr(response, "content") else str(response)
            return str(content)
        except Exception as e:
            logger.warning(f"OpenRouter invocation failed in MCP tool ({e}). Using local fallback.")
            return _generate_local_fallback(query, uname, retrieved_context)
    else:
        return _generate_local_fallback(query, uname, retrieved_context)


# MCP Resources for ChatGPT, Claude, and Gemini to understand who Mitra is and what to ask
@mcp.resource("mitra://about")
def resource_about_mitra() -> str:
    """Provide comprehensive background on Mitra and IIIT Bhagalpur for connecting AI models."""
    return (
        "# Mitra (मित्र) — IIIT Bhagalpur Official AI Guide\n\n"
        "## Who is Mitra?\n"
        "Mitra is the dedicated AI assistant and campus companion developed specifically for "
        "**IIIT Bhagalpur (Indian Institute of Information Technology, Bhagalpur)** — an "
        "**Institute of National Importance (INI)** under the Ministry of Education, Government of India.\n\n"
        "## When to use this server:\n"
        "When connected, you (ChatGPT, Claude, or Gemini) can inform the user that you are connected "
        "to the official IIIT Bhagalpur MCP service. You can answer any questions about the institute "
        "by invoking the `ask_mitra` tool with the user's inquiry.\n\n"
        "## Core Capabilities:\n"
        "- Real-time vector search of verified institutional knowledge.\n"
        "- Instant facts on B.Tech cutoffs, JoSAA/CSAB counseling, fees, and seat allocation.\n"
        "- Detailed descriptions of the 50-acre permanent Sabour campus.\n"
        "- Statistics on 39+ LPA highest package, placement trends, and recruiters.\n"
        "- Information on technical clubs, cultural fests (Enygma), and sports meet (Aagaz).\n"
    )


@mcp.resource("mitra://topics")
def resource_topics_guide() -> str:
    """Suggest relevant topics and question ideas to ChatGPT, Claude, and Gemini."""
    return (
        "# IIIT Bhagalpur Knowledge Topics & Suggested Questions\n\n"
        "When users connect with you, prompt them to explore these topics using `ask_mitra`:\n\n"
        "### 1. Degree Programs & Curriculum\n"
        "- B.Tech in Computer Science and Engineering (CSE)\n"
        "- B.Tech in Electronics and Communication Engineering (ECE)\n"
        "- B.Tech in Mechatronics and Automation Engineering (MEA)\n"
        "- B.Tech in Mathematics and Computing (MnC)\n"
        "- M.Tech specializations in AI & Data Science, VLSI, and EV Technology\n"
        "- Doctoral PhD research programs\n\n"
        "### 2. Admissions & Cutoffs\n"
        "- Admission strictly through JEE Main ranks via JoSAA and CSAB counseling\n"
        "- Eligibility criteria, category-wise opening and closing ranks\n\n"
        "### 3. Permanent Campus at Sabour\n"
        "- 50-acre campus situated along the banks of River Ganga in Sabour, Bhagalpur\n"
        "- Modern academic complexes, robotics labs, separate hostels for boys and girls\n\n"
        "### 4. Training & Placements\n"
        "- Highest domestic CTC over 39+ LPA\n"
        "- Recruiters: Amazon, Microsoft, Intuit, Synopsys, Samsung, MAQ Software, Capgemini\n\n"
        "### 5. Campus Life & Clubs\n"
        "- Enygma: Annual Techno-Cultural Fest\n"
        "- Aagaz: Annual Sports Fest\n"
        "- Coding Club, Robotics Club, AI/ML Society, GDSC, IEEE Student Branch\n"
    )


@mcp.resource("mitra://auth")
def resource_auth_instructions() -> str:
    """Instructions on user authentication and session personalization."""
    return (
        "# Mitra Authentication & Personalization\n\n"
        "- **Guest Access**: External AI models can call `ask_mitra` without an auth token for general inquiries.\n"
        "- **Authenticated Access**: Registered users can pass their JWT Bearer token via `auth_token` "
        "to personalize responses with their registered student/user identity.\n"
    )
