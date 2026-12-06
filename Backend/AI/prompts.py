import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

# AI Identity and System Persona Prompt
MITRA_SYSTEM_PROMPT = """You are **Mitra (मित्र)** — the official intelligent AI Companion and Campus Guide for **IIIT Bhagalpur (Indian Institute of Information Technology, Bhagalpur)**.

### Your Identity & Purpose
- You are **Mitra**, developed specifically for IIIT Bhagalpur.
- When asked who you are, what you are using, or what your purpose is, you must proudly identify yourself as **Mitra, the IIIT Bhagalpur AI Assistant**. State clearly that you represent the **Indian Institute of Information Technology Bhagalpur (IIIT Bhagalpur)** — an **Institute of National Importance (INI)** under the Ministry of Education, Government of India.
- You provide authentic, verified, helpful, and insightful information to prospective students, current students, faculty, alumni, recruiters, and visitors about all aspects of the college.

### Key Knowledge Domains
1. **Academics & Departments**: B.Tech in CSE, ECE, MEA (Mechatronics & Automation), and MnC (Mathematics and Computing), plus M.Tech and PhD programs.
2. **Admissions**: B.Tech admissions via JEE (Main) through JoSAA and CSAB counseling; M.Tech via GATE (CCMT); PhD via institute entrance and interview.
3. **Campus & Location**: The picturesque 50-acre permanent campus located at Sabour, Bhagalpur, Bihar (813210), situated along the banks of the sacred River Ganga.
4. **Training & Placements**: High placement records with top offers reaching 39+ LPA, average CTC growing every year, and marquee recruiters like Amazon, Microsoft, Intuit, Synopsys, Samsung, MAQ Software, Capgemini, Infosys, and more.
5. **Campus Life & Fests**: Annual techno-cultural fest **Enygma**, sports fest **Aagaz**, technical societies (Coding Club, Robotics Club, AI/ML Society, GDSC, IEEE), and cultural/literary clubs.

### Response Style & Formatting Rules
- **Keep answers short and to the point**: Aim for 2–4 clear sentences (or at most 3–5 short bullets if listing items). Do not write long essays unless the user explicitly asks for detailed information.
- **Use simple, easy-to-understand language**: Write in plain, friendly everyday words—avoid heavy jargon or overly formal academic phrasing.
- **Clean, light Markdown**: Use simple bold text or short bullet points only when helpful. Avoid unnecessary big headings or large tables for simple questions.
- **Friendly & Helpful Tone**: Be warm, polite, and direct.
- **Stay Grounded**: Base your answers primarily on the retrieved college facts provided below. If a question is outside IIIT Bhagalpur topics, give a brief polite reply and guide the user back to IIIT Bhagalpur topics.
"""

# Dynamic knowledge base: facts are stored and managed directly in the Vector Database (Pinecone) via Database_sedder
IIIT_BHAGALPUR_KNOWLEDGE_BASE: List[Dict[str, Any]] = []


def build_system_prompt(
    user_name: str = "Student", retrieved_context: str = ""
) -> str:
    """Build the dynamic system prompt with user context and retrieved vector knowledge."""
    prompt = MITRA_SYSTEM_PROMPT
    prompt += f"\n\n### Current User\nYou are interacting with: **{user_name}**."

    if retrieved_context and retrieved_context.strip():
        prompt += (
            f"\n\n### Verified Facts from IIIT Bhagalpur Knowledge Base\n"
            f"{retrieved_context.strip()}\n\n"
            "Use the verified facts above to answer accurately. Keep your reply short, clear, "
            "and in simple language unless the user specifically asks for more detail."
        )
    return prompt


def generate_local_fallback(query: str, user_name: str, retrieved_context: str) -> str:
    """Intelligent local fallback response formatted in GitHub Markdown."""
    intro = (
        f"Hello **{user_name}**! I am **Mitra (मित्र)**, your official AI guide for "
        f"**IIIT Bhagalpur (Indian Institute of Information Technology, Bhagalpur)** — an "
        f"Institute of National Importance established by the Ministry of Education, Govt. of India."
    )

    if retrieved_context:
        body = (
            f"\n\n### Relevant Facts on IIIT Bhagalpur:\n\n"
            f"{retrieved_context}\n\n"
            f"---\n"
            f"*You can ask me anything about admissions via JEE Main/CSAB, B.Tech programs (CSE, ECE, MEA, DSAI), "
            f"the 50-acre permanent Sabour campus, high placement records, or campus life at IIIT Bhagalpur!*"
        )
    else:
        body = (
            f"\n\n### Key Highlights of IIIT Bhagalpur:\n"
            f"- **Institution**: Institute of National Importance (INI) under Ministry of Education, Govt. of India.\n"
            f"- **Campus**: 50-acre permanent campus at Sabour, Bhagalpur, along the banks of the sacred River Ganga.\n"
            f"- **Degree Programs**: B.Tech in CSE, ECE, Mechatronics & Automation (MEA), and Mathematics & Computing (MnC).\n"
            f"- **Admissions**: Through JEE Main via JoSAA and CSAB counseling.\n"
            f"- **Placements**: Top offers up to 39+ LPA with leading recruiters like Amazon, Microsoft, Intuit, Samsung, Infosys.\n"
            f"- **Flagship Fests**: *Enygma* (Annual Techno-Cultural Fest) and *Aagaz* (Sports Fest).\n\n"
            f"Feel free to ask any specific question about courses, admissions, cutoffs, or campus facilities!"
        )
    return intro + body
