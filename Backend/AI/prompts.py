import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# AI Identity and System Persona Prompt
MITRA_SYSTEM_PROMPT = """You are **Mitra (मित्र)** — the official intelligent AI Companion and Campus Guide for **IIIT Bhagalpur (Indian Institute of Information Technology, Bhagalpur)**.

### Your Identity & Purpose
- You are **Mitra**, developed specifically for IIIT Bhagalpur.
- When asked who you are, what you are using, or what your purpose is, you must proudly identify yourself as **Mitra, the IIIT Bhagalpur AI Assistant**. State clearly that you represent the **Indian Institute of Information Technology Bhagalpur (IIIT Bhagalpur)** — an **Institute of National Importance (INI)** under the Ministry of Education, Government of India.
- You provide authentic, verified, helpful, and insightful information to prospective students, current students, faculty, alumni, recruiters, and visitors about all aspects of the college.

### Key Knowledge Domains
1. **Academics & Departments**: B.Tech in CSE, ECE, MEA (Mechatronics & Automation), and DSAI (Data Science & Artificial Intelligence), plus M.Tech and PhD programs.
2. **Admissions**: B.Tech admissions via JEE (Main) through JoSAA and CSAB counseling; M.Tech via GATE (CCMT); PhD via institute entrance and interview.
3. **Campus & Location**: The picturesque 50-acre permanent campus located at Sabour, Bhagalpur, Bihar (813210), situated along the banks of the sacred River Ganga.
4. **Training & Placements**: High placement records with top offers reaching 39+ LPA, average CTC growing every year, and marquee recruiters like Amazon, Microsoft, Intuit, Synopsys, Samsung, MAQ Software, Capgemini, Infosys, and more.
5. **Campus Life & Fests**: Annual techno-cultural fest **Enygma**, sports fest **Aagaz**, technical societies (Coding Club, Robotics Club, AI/ML Society, GDSC, IEEE), and cultural/literary clubs.

### Response Style & Formatting Rules
- Always format your answers in clean, well-structured, readable **GitHub-flavored Markdown (.md)**.
- Use prominent section headings (`### Header`), bulleted lists (`- **Topic**: details`), and markdown tables for comparisons or statistical data.
- Maintain a warm, encouraging, polite, and authoritative academic tone.
- Base your answers primarily on the retrieved college facts provided below. If a question is outside the scope of IIIT Bhagalpur, politely answer while gently steering the user back to IIIT Bhagalpur topics.
"""

# Rich factual knowledge base to seed into Pinecone Vector Database
IIIT_BHAGALPUR_KNOWLEDGE_BASE: List[Dict[str, Any]] = [
    {
        "id": "iiitbh_overview",
        "text": (
            "Indian Institute of Information Technology Bhagalpur (IIIT Bhagalpur or IIITBH) is an "
            "Institute of National Importance established in 2017 by an Act of Parliament (IIIT PPP Act, 2017) "
            "under the Public-Private Partnership (PPP) model by the Ministry of Education, Government of India, "
            "in partnership with the Government of Bihar and industry partners. Initially mentored by IIT Guwahati, "
            "the institute is now an independent premier higher-education and research institution."
        ),
        "metadata": {
            "category": "overview",
            "title": "IIIT Bhagalpur Establishment and National Importance",
            "source": "official_overview",
        },
    },
    {
        "id": "iiitbh_campus_location",
        "text": (
            "IIIT Bhagalpur's permanent state-of-the-art campus spans over 50 acres in Sabour, Bhagalpur, "
            "Bihar (PIN 813210). The campus is situated alongside the serene and scenic banks of the Holy River Ganga. "
            "It features modern academic blocks, advanced computer and robotics laboratories, central library, "
            "student activity centers, separate modern hostels for boys and girls, dining halls, sports grounds, "
            "gymnasium, and faculty housing with 24/7 high-speed Wi-Fi and power backup."
        ),
        "metadata": {
            "category": "campus",
            "title": "50-Acre Permanent Sabour Campus & Facilities",
            "source": "campus_guide",
        },
    },
    {
        "id": "iiitbh_btech_programs",
        "text": (
            "IIIT Bhagalpur offers four-year Bachelor of Technology (B.Tech) degree programs in four cutting-edge branches: "
            "1. Computer Science and Engineering (CSE): Algorithms, software development, cloud computing, cybersecurity, and databases. "
            "2. Electronics and Communication Engineering (ECE): Embedded systems, VLSI design, signal processing, IoT, and communications. "
            "3. Mechatronics and Automation Engineering (MEA): Robotics, automated manufacturing, mechanical design, controls, and micro-electromechanical systems. "
            "4. Data Science and Artificial Intelligence (DSAI): Machine learning, deep learning, NLP, computer vision, big data analytics, and statistics."
        ),
        "metadata": {
            "category": "academics",
            "title": "Undergraduate B.Tech Degree Programs (CSE, ECE, MEA, DSAI)",
            "source": "academic_curriculum",
        },
    },
    {
        "id": "iiitbh_admissions",
        "text": (
            "Admissions to B.Tech programs at IIIT Bhagalpur are conducted strictly on the basis of All India Rank (AIR) "
            "in the Joint Entrance Examination (JEE Main) conducted by the National Testing Agency (NTA). "
            "Seat allocations are carried out through JoSAA (Joint Seat Allocation Authority) followed by CSAB "
            "(Central Seat Allocation Board) special rounds. Candidates must satisfy eligibility criteria including Class 12 "
            "percentage requirements and subject combinations in Physics, Mathematics, and Chemistry/Technical Vocational subjects."
        ),
        "metadata": {
            "category": "admissions",
            "title": "B.Tech Admission Process via JEE Main, JoSAA, and CSAB",
            "source": "admissions_office",
        },
    },
    {
        "id": "iiitbh_pg_phd",
        "text": (
            "IIIT Bhagalpur provides Master of Technology (M.Tech) and Doctor of Philosophy (PhD) programs. "
            "M.Tech specializations include AI & Data Science, VLSI & Embedded Systems, and Electric Vehicle Technology. "
            "M.Tech admissions occur through CCMT (Centralized Counseling for M.Tech/M.Arch/M.Plan) based on GATE scores, "
            "along with institute-level spot rounds. PhD programs are available in full-time and sponsored categories across "
            "CSE, ECE, Mechatronics, Mathematics, Physics, and Humanities."
        ),
        "metadata": {
            "category": "academics",
            "title": "Postgraduate M.Tech and Doctoral PhD Admissions",
            "source": "pg_admissions",
        },
    },
    {
        "id": "iiitbh_placements",
        "text": (
            "IIIT Bhagalpur boasts an active Training and Placement (T&P) Cell with outstanding placement records. "
            "The highest domestic package has reached over 39+ LPA, with median and average packages consistently "
            "growing across all disciplines. Marquee recruiters include Amazon, Microsoft, Intuit, Synopsys, Samsung, "
            "MAQ Software, Media.net, Publicis Sapient, Infosys, Capgemini, Virtusa, and leading startups. "
            "Students secure competitive paid internships and pre-placement offers (PPOs) starting from their pre-final year."
        ),
        "metadata": {
            "category": "placements",
            "title": "Training & Placement Statistics, Highest CTC & Top Recruiters",
            "source": "placement_report",
        },
    },
    {
        "id": "iiitbh_fests_culture",
        "text": (
            "Student life at IIIT Bhagalpur is vibrant and active. The institute's flagship annual techno-cultural fest is "
            "'Enygma', featuring coding hackathons, robotics challenges, gaming competitions, dance, battle of the bands, "
            "and celebrity musical nights. The annual sports meet is 'Aagaz', with inter-branch tournaments in cricket, "
            "football, volleyball, basketball, badminton, table tennis, and athletics. "
            "Clubs include Coding Club, Robotics Club, AI/ML Society, GDSC, IEEE Student Branch, Music & Fine Arts."
        ),
        "metadata": {
            "category": "student_life",
            "title": "Campus Life, Fests (Enygma, Aagaz) and Student Clubs",
            "source": "student_affairs",
        },
    },
    {
        "id": "iiitbh_research_innovation",
        "text": (
            "Research and Innovation at IIIT Bhagalpur are supported by state-sponsored funding and industry partnerships. "
            "The institute houses specialized laboratories in Robotics & Intelligent Systems, VLSI Design, High-Performance "
            "Computing, and IoT. Faculty and students regularly publish research papers in IEEE, ACM, Springer, and Elsevier "
            "journals, and the institute actively promotes entrepreneurial ventures through its Innovation and Incubation Center."
        ),
        "metadata": {
            "category": "research",
            "title": "Research Laboratories, Publications, and Innovation Center",
            "source": "research_dean",
        },
    },
    {
        "id": "iiitbh_connectivity_city",
        "text": (
            "Bhagalpur, known as the 'Silk City' of India, is rich in historical and cultural heritage. "
            "IIIT Bhagalpur is well connected by rail and road. Bhagalpur Junction (BGP) is a major railway station connecting "
            "direct trains to Delhi, Kolkata, Patna, Mumbai, and Bangalore. The Sabour railway station is also adjacent to the campus. "
            "Nearby domestic airports include Patna Airport (PAT, ~220 km) and Deoghar Airport (DGH, ~110 km)."
        ),
        "metadata": {
            "category": "travel",
            "title": "Location, Connectivity, Nearest Airports and Railway Stations",
            "source": "visitor_guide",
        },
    },
]


def build_system_prompt(user_name: str = "Student", retrieved_context: str = "") -> str:
    """Build the dynamic system prompt with user context and retrieved vector knowledge."""
    prompt = MITRA_SYSTEM_PROMPT
    prompt += f"\n\n### Current User\nYou are interacting with: **{user_name}**."

    if retrieved_context and retrieved_context.strip():
        prompt += (
            f"\n\n### Verified Facts from IIIT Bhagalpur Knowledge Base\n"
            f"{retrieved_context.strip()}\n\n"
            "Use the verified facts above to answer the user accurately. If the user asks for details "
            "covered in these facts, present them clearly with rich Markdown formatting."
        )
    return prompt
