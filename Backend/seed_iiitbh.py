"""Comprehensive Knowledge Base Seeder for IIIT Bhagalpur (Mitra AI).

All institutional facts in this script have been gathered from the official
IIIT Bhagalpur website (https://www.iiitbh.ac.in/), official NIRF 2026
disclosures, official fee/fest PDFs, and verified institutional reports.

Usage (from Backend/ directory):
    python seed_iiitbh.py --dry-run          # Validate facts without writing to Pinecone
    python seed_iiitbh.py                    # Upsert all facts into Pinecone (namespace: iiit_bhagalpur)
    python seed_iiitbh.py --clear            # Wipe namespace first, then upsert all facts
"""

import argparse
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List

# Ensure Backend/ is on sys.path when invoked from any directory
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

KNOWLEDGE_NAMESPACE = "iiit_bhagalpur"
SCRAPED_AT = datetime.now(timezone.utc).isoformat()


def _fact(
    fact_id: str,
    title: str,
    category: str,
    source_url: str,
    text: str,
    confidence: float = 0.99,
) -> Dict[str, Any]:
    """Construct a vector-ready fact dictionary matching PineconeClient.upsert_texts schema."""
    return {
        "id": fact_id,
        "text": text.strip(),
        "metadata": {
            "title": title,
            "category": category,
            "source_url": source_url,
            "confidence": confidence,
            "scraped_at": SCRAPED_AT,
        },
    }


IIITBH_FACTS: List[Dict[str, Any]] = [
    # =========================================================================
    # 1. INSTITUTE OVERVIEW, HISTORY, VISION & MISSION
    # =========================================================================
    _fact(
        "fact_general_overview",
        "IIIT Bhagalpur Overview & Establishment",
        "General",
        "https://www.iiitbh.ac.in/about-iiitbh",
        "**Indian Institute of Information Technology Bhagalpur (IIIT Bhagalpur)** is an **Institute of National Importance (INI)** established under an Act of Parliament (IIIT PPP Act, 2017) by the Ministry of Education, Government of India, in **Public-Private Partnership (PPP)** mode. It is a joint venture of the **Govt. of India (50%)**, **Govt. of Bihar (35%)**, and **BELTRON (15%)**. Its first academic session started on **1st August 2017** with 73 students, and it celebrated its **9th Foundation Day on 3rd August 2026**.",
    ),
    _fact(
        "fact_campus_permanent_sabour",
        "Permanent Campus at Sabour, Bhagalpur",
        "Campus",
        "https://www.iiitbh.ac.in/about-iiitbh",
        "IIIT Bhagalpur operates from its permanent **50-acre green residential campus** at **Sabour, Bhagalpur - 813210, Bihar**, carved out along the southern banks of the **River Ganga**. Phase-I construction of the permanent campus was completed in **2024**, and the institute is fully functional with modern academic buildings, lecture halls, laboratories, computer centre, central library, hostels, canteen, guest house, and indoor/outdoor sports facilities. Over **1,200 students** from across India are enrolled across B.Tech, M.Tech, and Ph.D. programs.",
    ),
    _fact(
        "fact_vision_and_mission",
        "Vision, Mission, Logo & Motto of IIIT Bhagalpur",
        "General",
        "https://www.iiitbh.ac.in/vision-and-mission",
        "The **Vision** of IIIT Bhagalpur is *'Value Creation, Innovative Ideas & Transformational Leadership'*. Its official Sanskrit motto is **'चारित्र्यम् मम जीवनम्'** (*'Character building is the main essence of my life'*). Its logo features Prussian Blue (Mind: Perceptivity & Research), Yellow Ochre (Purusha: Generative Technology), and Indian Red (Heart: Creativity & Development), with the letters 'IIIT' styled like a **Bhagalpuri silk saree weave**, inspired by the central stupa of **Vikramashila Mahavidyalaya** (38 km from Bhagalpur), and shaped like a **digital NOT gate** topped with a rising sun.",
    ),
    # =========================================================================
    # 2. LEADERSHIP, ADMINISTRATION, BOG & SENATE
    # =========================================================================
    _fact(
        "fact_admin_director",
        "Director of IIIT Bhagalpur — Prof. Madhusudan Singh",
        "Administration",
        "https://www.iiitbh.ac.in/director-0",
        "The Director of IIIT Bhagalpur is **Prof. Madhusudan Singh**, who assumed charge on **June 17, 2025**. Prior to this, he served for over 17 years as Professor of Electrical Engineering at **Delhi Technological University (DTU)** (and earlier at IET Lucknow and NERIST), holding roles including Dean Academic, Dean Student Welfare, Registrar, Controller of Examinations, and Chief Warden. He holds a B.Sc. (Engg.) from DEI Agra, M.E. from MNNIT Allahabad, and Ph.D. from University of Delhi, with 150+ publications, 17 PhD supervisions, and expertise in Power Electronics, Electric Vehicles, and Renewable Energy. Contact: `director@iiitbh.ac.in`, Office Phone: `0641-2201064`.",
    ),
    _fact(
        "fact_admin_visitor_chairman_bog",
        "Visitor, Chairperson & Board of Governors",
        "Administration",
        "https://www.iiitbh.ac.in/board-governors-0",
        "The Ex-Officio **Visitor** of IIIT Bhagalpur is **Smt. Droupadi Murmu**, Hon'ble President of India. The **Chairperson** of the Board of Governors (BoG) is **Dr. Ashok Khade** (Managing Director, DAS Offshore Limited, Mumbai). Key BoG members include **Prof. Madhusudan Singh** (Director, IIIT Bhagalpur), **Dr. Dheeraj Kumar Sinha** (Registrar & Ex-officio Secretary), **Prof. Amit Patra** (Director, IIT Patna), **Prof. Binod Kumar Kanaujia** (Director, NIT Jalandhar), **Prof. Indranil Manna** (VC, BIT Mesra), **Smt. Saumya Gupta** (Joint Secretary, MoE), **Sri Himanshu Sharma, IAS** (Secretary, DSTTE Bihar), and **Shri Kaushal Kishore, IAS** (MD, BELTRON).",
    ),
    _fact(
        "fact_admin_deans_registrar",
        "Associate Deans, Registrar & Key Administrative Officers",
        "Administration",
        "https://www.iiitbh.ac.in/iiitbh-administration",
        "Key administrative officers at IIIT Bhagalpur include: **Dr. Dheeraj Kumar Sinha** — Registrar I/C (since 7th May 2026, `registrar@iiitbh.ac.in`), PRO (`pro@iiitbh.ac.in`), and Associate Dean Student Welfare (`dosa@iiitbh.ac.in`); **Dr. Purnendu Kumar Mandal** — Associate Dean Faculty Welfare (`dofa@iiitbh.ac.in`); **Dr. Himadri Nayak** — Associate Dean Academic Affairs (`doaa@iiitbh.ac.in`); **Dr. Pradeep Kumar Biswal** — Associate Dean Development & Planning (`dodnp@iiitbh.ac.in`); **Dr. Thejaswini M** — Associate Dean Research & Consultancy (`dornc@iiitbh.ac.in`); **Dr. Prakash Ranjan** — Associate Dean Alumni & Institutional Relations; **Mr. Akshay Agarwal** (Assistant Registrar, Store & Purchase / Admin, `akshay.ar@iiitbh.ac.in`); and **Ms. Abhilasha Bharti** (Assistant Registrar, Academic & Student Welfare, `abhilasha.ar@iiitbh.ac.in`).",
    ),
    _fact(
        "fact_admin_committees_icc_rti",
        "Statutory Committees, ICC (Women Cell), Anti-Ragging & RTI",
        "Administration",
        "https://www.iiitbh.ac.in/icc",
        "IIIT Bhagalpur's governance includes the **Finance Committee** (Chaired by Dr. Ashok Khade, with MoE, BCE Bhagalpur, BELTRON, Director, and Registrar I/C) and **Building & Works Committee** (Chaired by Prof. Madhusudan Singh, with members from IIT Patna, NIT Patna, BCE Bhagalpur, BELTRON, and CPWD). **Internal Complaints Committee (ICC / Women Cell):** Presiding Officer **Dr. Thejaswini M** (`mthejaswini.cse@iiitbh.ac.in`), with Dr. Sanjay Kumar, Dr. Himadri Nayak, Mrs. Abhilasha Bharti, and external member Dr. Pushpalata. **Anti-Ragging:** Zero-tolerance policy with mandatory online UGC anti-ragging affidavit. **RTI Officials:** First Appellate Authority **Dr. Dheeraj Kr. Sinha** (`registrar@iiitbh.ac.in`) and CPIO **Dr. Sanjay Kumar** (`cpio@iiitbh.ac.in`).",
    ),
    # =========================================================================
    # 3. ACADEMIC BRANCHES, INTAKE & PROGRAMS (ONLY 4 B.TECH BRANCHES)
    # =========================================================================
    _fact(
        "fact_academics_btech_branches",
        "Four B.Tech Branches & Seat Intake at IIIT Bhagalpur",
        "Academics",
        "https://www.iiitbh.ac.in/about-iiitbh",
        "IIIT Bhagalpur offers **strictly 4 undergraduate B.Tech programmes** (total sanctioned intake: **312 seats**): (1) **Computer Science and Engineering (CSE)** — 150 seats; (2) **Electronics and Communication Engineering (ECE)** — 75 seats; (3) **Mechatronics and Automation Engineering (MEA)** — 60 seats; and (4) **Mathematics and Computing (MnC)** — 27 seats (started in 2023 under the Department of Basic Science & Humanities). The institute has revised its curriculum as per **NEP 2020** with multi-disciplinary courses, minor specializations, Honours options, Society/Academia/Industrial Internships (SAI-I/II/III), NSS, Foreign Language, and multiple entry/exit provisions.",
    ),
    _fact(
        "fact_academics_pg_phd_programs",
        "M.Tech, Ph.D. & PG Diploma Programmes",
        "Academics",
        "https://www.iiitbh.ac.in/pg-syllabus",
        "At the postgraduate and doctoral levels (started August 2021), IIIT Bhagalpur offers **M.Tech** programmes (60 total sanctioned intake) in: (1) **CSE** — Artificial Intelligence & Data Science (AI & DS); (2) **ECE** — VLSI & Embedded Systems, Signal Processing & Machine Learning (SPML), and Microwave & Communication Systems; and (3) **MEA** — Electric Vehicle Technology (EVT). **Ph.D. programmes** are offered in CSE, ECE, MEA, and Basic Science (Mathematics), alongside **Dual Degree M.Tech & Ph.D.** and PG Diploma courses in **Digital Business Management (DBM)** and **Software Engineering Management (SEM)**. Contact for PG/Ph.D. admissions: Dr. Sandeep Raj (`sraj.ece@iiitbh.ac.in`, `+91-9386199102`).",
    ),
    _fact(
        "fact_academics_calendar_2026_27_convocation",
        "Academic Calendar 2026–27, Holidays & 3rd Convocation",
        "Academics",
        "https://iiitbh.ac.in/sites/default/files/2025/Academic_Calendar/index.html",
        "Per the official **2026–27 Academic Calendar** (`IIITBH/ACAD/2026/287-III`): **Autumn 2026** ran Jul 20–Dec 5, 2026 (Winter Vacation from Dec 7, 2026; results Dec 21, 2026). **Spring 2027** begins with registration on **Jan 4, 2027** and classes on **Jan 5, 2027**; Mid-Sem exams **Mar 15–20, 2027**; End-Sem exams **May 3–9, 2027**; Summer Vacation & Industrial Internships start **May 10, 2027**; results **Jun 1, 2027**. The institute observes 17 Gazetted and 34 Restricted Holidays in 2026. The **3rd Convocation Ceremony** (for the 2022–26 batch) was held on **26th September 2026**.",
    ),
    # =========================================================================
    # 4. HEADS OF DEPARTMENTS (HODs) & CENTRE HEADS
    # =========================================================================
    _fact(
        "fact_hod_all_departments",
        "Heads of Departments (HoDs) & Centre Heads",
        "Administration",
        "https://www.iiitbh.ac.in/iiitbh-administration",
        "The **Heads of Departments (HoDs)** at IIIT Bhagalpur are: (1) **CSE (Computer Science & Engineering):** **Dr. Pradeep Kumar Biswal** (`hod.cse@iiitbh.ac.in`, `+91-7632995200`); (2) **ECE (Electronics & Communication Engineering):** **Dr. Sanjay Kumar** (`hod.ece@iiitbh.ac.in`, `+91-8957894601`); (3) **MEA (Mechatronics & Automation Engineering):** **Dr. Abhinav Gautam** (`hod.mea@iiitbh.ac.in`, `+91-9162645874`); and (4) **Basic Science & Humanities (overseeing Mathematics & Computing / MnC):** **Dr. Pankaj Kumar Tiwari** (`hod.bsh@iiitbh.ac.in`, `+91-9830724874`). **Dr. Dilip Kumar Choubey** is Head of the **Centre of Excellence in AI & DS** (`hocoe@iiitbh.ac.in`) and Faculty In-Charge of the **Computer Centre** (`hocc@iiitbh.ac.in`).",
    ),
    # =========================================================================
    # 5. FACULTY MEMBERS BY BRANCH / DEPARTMENT
    # =========================================================================
    _fact(
        "fact_faculty_cse",
        "Faculty Members of CSE Department",
        "Faculty",
        "https://www.iiitbh.ac.in/faccse",
        "The **Department of Computer Science & Engineering (CSE)** at IIIT Bhagalpur (established 2017) has the following faculty: **Regular Faculty:** **Dr. Pradeep Kumar Biswal** (Assistant Professor & HoD — Fault Tolerance, VLSI Testing, Quantum Computing, Discrete Event Systems; `pkbiswal.cse@iiitbh.ac.in`), **Dr. Dilip Kumar Choubey** (Assistant Professor — AI, ML, Deep Learning, Data Science, Medical Informatics, IoT; `dkchoubey.cse@iiitbh.ac.in`), **Dr. Om Prakash Singh** (Assistant Professor — Information Security, Cryptography, Deep Learning, Medical Image Processing, Blockchain; `opsingh.cse@iiitbh.ac.in`), and **Dr. Thejaswini M** (Assistant Professor — Networks, AI/ML, Big Data, Cybersecurity, Blockchain, UAV, IoT, 5G; `mthejaswini.cse@iiitbh.ac.in`). **Distinguished Professor:** **Prof. P. K. Das** (Former Prof. & Head, Jadavpur University — Distributed Systems, Mobile Computing). **Guest / Contract Faculty:** **Dr. Mehul Kumar**, **Dr. Swati Kumari**, **Dr. Suneel Kumar**, **Dr. Subhayu Ghosh**, **Dr. Parkala Vishnu Bharadwaj Bayari**, **Dr. Anita Chandra**, **Mr. Sumit Raj**, and **Dr. Nehal Ahmad**.",
    ),
    _fact(
        "fact_faculty_ece",
        "Faculty Members of ECE Department",
        "Faculty",
        "https://www.iiitbh.ac.in/ecefac",
        "The **Department of Electronics & Communication Engineering (ECE)** at IIIT Bhagalpur (established 2017) includes: **Director & Professor:** **Prof. Madhusudan Singh** (Control & Instrumentation, Electrical Machines, Power Quality). **Regular Faculty:** **Dr. Sanjay Kumar** (Assistant Professor & HoD — Advanced CMOS Device Modeling for Analog/RF; `skumar.ece@iiitbh.ac.in`), **Dr. Chandan Kumar Jha** (Biomedical Signal & Image Processing, ML/DL; `ckjha.ece@iiitbh.ac.in`), **Dr. Chetan Barde** (Metamaterial Absorbers, ZOR Antenna, MMIC; `cbarde.ece@iiitbh.ac.in`), **Dr. Dheeraj Kumar Sinha** (Semiconductor Device Modeling, ESD Protection, RFICs; `dksinha.ece@iiitbh.ac.in`), **Dr. Prakash Ranjan** (Microwave Metamaterial Absorbers, ZOR Antenna; `pranjan.ece@iiitbh.ac.in`), **Dr. Suraj** (Control Systems, Biomedical Signal Processing, Embedded Systems, IoT; `suraj.ece@iiitbh.ac.in`), and **Dr. Sandeep Raj** (listed in NIRF 2026 & ECE Sponsored Projects/PG Admissions; `sraj.ece@iiitbh.ac.in`). **Distinguished Professors:** **Prof. Raj Senani** (Former Director, NSUT Delhi) and **Prof. Alok Barua** (Former Prof., IIT Kharagpur). **Adjunct / Guest Faculty:** **Prof. Prasanta Sarkar** (Adjunct), **Dr. Bhanu Priya**, **Dr. Prabhat Kumar Vidyarthi**, and **Dr. Sachindra Bharti**.",
    ),
    _fact(
        "fact_faculty_mea",
        "Faculty Members of Mechatronics & Automation Engineering (MEA)",
        "Faculty",
        "https://www.iiitbh.ac.in/facultymea",
        "The **Department of Mechatronics & Automation Engineering (MEA)** at IIIT Bhagalpur (started 2018; the only institute offering B.Tech Mechatronics in Bihar) includes: **Regular Faculty:** **Dr. Abhinav Gautam** (Assistant Professor & HoD — Damage Mechanics, Fatigue & Fracture, Material Characterization; `hod.mea@iiitbh.ac.in`), **Dr. Purnendu Kumar Mandal** (Micro-alloying of Aluminum Alloys, Mechanical Properties; `pkmandal.mea@iiitbh.ac.in`), **Dr. Sateeshkumar Kanakannavar** (Polymer Composites, Mechanical Characterization; `skanakannavar.mea@iiitbh.ac.in`), **Dr. Sunil Kumar Singh** (Kinematics, Static Balancing, Solid Modelling; `sksingh.mea@iiitbh.ac.in`), **Dr. Tameshwer Nath** (Smart Materials, Shape Memory Alloys, Mechatronics, Sensors & Actuators; `tnath.mea@iiitbh.ac.in`), and **Dr. Gaurav Kumar** (listed in NIRF 2026 & Sponsored Projects). **Guest Faculty:** **Dr. Brijendra Sangar** (Control, Robotics, Power Electronics, EVs; `bsangar.mae@iiitbh.ac.in`) and **Dr. Vinay Kumar** (Hybrid Welding, Robotic FSW/FSP; `vinay.mea@iiitbh.ac.in`).",
    ),
    _fact(
        "fact_faculty_bsh_mnc",
        "Faculty Members of Basic Science & Humanities (MnC & Mathematics)",
        "Faculty",
        "https://www.iiitbh.ac.in/bshfac",
        "The **Department of Basic Science and Humanities (BSH)** (formed in 2019), which runs the **B.Tech in Mathematics and Computing (MnC)** (started 2023) and **Ph.D. in Mathematics**, includes: **Regular Faculty:** **Dr. Pankaj Kumar Tiwari** (Assistant Professor & HoD — Mathematical Modeling in Ecology/Biology, Epidemiology; `pktiwari.math@iiitbh.ac.in`, `hod.bsh@iiitbh.ac.in`) and **Dr. Himadri Nayak** (Assistant Professor — Word Combinatorics, Discrepancy Theory; `hnayak.math@iiitbh.ac.in`). **Guest / Visiting Faculty:** **Dr. Poonam Yadav** (Differential Equations & Numerical Analysis), **Dr. Subarna Roy** (Nonlinear Dynamical Systems), **Dr. Uttam Kumar** (Partial Differential Equations), **Dr. Rounak Biswas** (Functional & Operator Theory), and **Mr. Prabhat Kumar Jha** (Visiting Faculty — Value Education). Additional 2026 contractual faculty listed in NIRF 2026 include **Dr. Vivek Kumar** and **Dr. Pradeep Kumar Sahu**.",
    ),
    _fact(
        "fact_technical_staff_departments",
        "Departmental Technical Staff (CSE, ECE & MEA)",
        "Faculty",
        "https://www.iiitbh.ac.in/technical-staff",
        "Departmental **Technical Staff** supporting laboratories at IIIT Bhagalpur include: **CSE:** Mrs. Laxmi Kumari (`laxmi.jts@iiitbh.ac.in`, JTS), Mr. Love Panday (`love.jts@iiitbh.ac.in`, `+91-7061881376`, JTS), and Mr. Bajarang Bali Kumar (`bajrang.jt@iiitbh.ac.in`, `+91-9507922751`, Junior Technician); **ECE:** Mr. Hemant Kumar (`hemant.jts@iiitbh.ac.in`, JTS), Mr. Rajan Kumar (`rkumar.ece@iiitbh.ac.in`, JTS), Mr. Kumar Sheelvardhan (JTS, VLSI & IoT Labs), and Mr. Imran Hussain (`imran.jt@iiitbh.ac.in`, Junior Technician); **MEA:** Mr. Adarsh Kumar Behera (`adarsh.to@iiitbh.ac.in`, `+91-9205269508`, Technical Officer), Mr. Rajan Singh (`rajan.jt@iiitbh.ac.in`, Junior Technician), and Mr. Sourav Kumar (`skumar.jt@iiitbh.ac.in`, Junior Technician).",
    ),
    # =========================================================================
    # 6. HOSTELS & WARDENS
    # =========================================================================
    _fact(
        "fact_hostels_overview_hab",
        "Hostel Affairs Board (HAB) & Residential Policy",
        "Hostels",
        "https://www.iiitbh.ac.in/hostels",
        "IIIT Bhagalpur is a residential campus governed by the **Hostel Affairs Board (HAB)**, coordinated by **Dr. Prakash Ranjan** (Coordinator HAB, Assistant Professor ECE, `pranjan.ece@iiitbh.ac.in`). Hostel accommodation is mandatory for all first-year B.Tech students (with exemptions only on medical grounds or if parents reside in Bhagalpur). All hostels feature 24x7 water and power supply, high-speed Wi-Fi and campus LAN, filtered drinking water, TV/common rooms, mess facilities, cleaning staff, and 24-hour security guards.",
    ),
    _fact(
        "fact_hostel_kautaliya_new_boys",
        "Hostel - 1: Kautaliya Boys Hostel (New Boys' Hostel)",
        "Hostels",
        "https://www.iiitbh.ac.in/hostel-1",
        "**Kautaliya Boys Hostel (Hostel - 1 / New Boys' Hostel)** has **200 triple-bedded rooms** with a total capacity of **600 beds** across 5 floors, allotted on a first-come, first-served basis. Each student receives a bed, study table, chair, and mattress, with a playground right in front of the hostel. **Wardens:** **Dr. Chetan Barde** (`cbarde.ece@iiitbh.ac.in`, `+91-8839603896`) and **Dr. Tameshwer Nath** (`tnath.mea@iiitbh.ac.in`, `+91-9528993366`). **Caretaker:** **Mr. Rahul Kumar Mishra** (`+91-7260994892`).",
    ),
    _fact(
        "fact_hostel_kadambini_girls",
        "Kadambini Girls' Hostel",
        "Hostels",
        "https://www.iiitbh.ac.in/girls-hostel",
        "**Kadambini Girls' Hostel** provides residential accommodation for all girl students at IIIT Bhagalpur. Amenities include an in-house mess, high-speed Wi-Fi & LAN, pantry room, guest/common room with DTH television, 24x7 water/power/security, and indoor/outdoor sports facilities (Badminton Court, Volleyball Court, Carrom, Chess). **Warden:** **Dr. Thejaswini M** (`mthejaswini.cse@iiitbh.ac.in`, `+91-7019455215`). **Caretaker:** **Mrs. Santoshi Tiwari** (`stiwary.admin@iiitbh.ac.in`, `+91-9162088508`).",
    ),
    _fact(
        "fact_hostel_old_boys_and_hostel4",
        "Old Boys' Hostel & Boys' Hostel No. 4",
        "Hostels",
        "https://www.iiitbh.ac.in/old-boys-hostel",
        "In addition to Kautaliya Boys Hostel, IIIT Bhagalpur operates: (1) **Old Boys' Hostel** — total capacity of **264 beds** in three-seater rooms allotted on a CPI basis, with playground, TV room, and 24x7 utilities; **Warden:** **Dr. Purnendu Kumar Mandal** (`pkmandal.mea@iiitbh.ac.in`, `+91-8638810221`), **Caretaker:** **Mr. Keshav Mishra** (`+91-9523205056`). (2) **Boys' Hostel No. 4** — **31 rooms (42 beds)** across 4 floors offering single, double, and triple-bedded rooms (some with attached bathrooms) allotted on CPI basis; **Warden:** **Dr. Dilip Kumar Choubey** (`dkchoubey.cse@iiitbh.ac.in`, `+91-7033789676`), **Caretaker:** **Mr. Rahul Kumar** (`+91-7260994892`).",
    ),
    # =========================================================================
    # 7. FESTS, STUDENT BODIES & CAMPUS LIFE
    # =========================================================================
    _fact(
        "fact_fest_enyugma",
        "Enyugma, Udyatva & PROTOFOS — Annual Festivals",
        "Student Life",
        "https://www.iiitbh.ac.in/sites/default/files/2026/News/Enyugma.pdf",
        "**Enyugma** (`enyugma.iiitbh.ac.in`) is the flagship **Annual Techno-Cultural Festival** of IIIT Bhagalpur, featuring coding contests, hackathons, robotics, workshops, cultural nights, band/DJ nights, and celebrity Star Nights (**Enyugma 2026:** **20th–22nd February 2026**; **Enyugma 2027:** **19th–21st February 2027** per the Spring Academic Calendar). **Udyatva** (also known alongside *Aagaz*) is the **Annual Sports Meet** (**23rd–25th January 2027**). **PROTOFOS 2026** (`protofos2026.iiitbh.ac.in`) is an annual technical festival hosted at IIIT Bhagalpur.",
    ),
    _fact(
        "fact_fests_sports_clubs_ncc",
        "Sports Fest, Technical/Cultural Clubs, TEDx, Unnati & NCC",
        "Student Life",
        "https://www.iiitbh.ac.in/ncc-0",
        "Beyond Enyugma, student life at IIIT Bhagalpur includes: **Annual Sports Fest** (*Udyatva* / *Aagaz*) managed by the Students' Gymkhana; **TEDxIIITBhagalpur** (`tedxiiitbhagalpur.iiitbh.ac.in`); **Unnati Society** (`unnati.iiitbh.ac.in`) for social outreach; **EBSB (Ek Bharat Shreshtha Bharat)** cultural exchange activities; cultural society **Artificium** (dramatics *Flash*, quiz *Jigyasa*, photography *Reflection*, music, dance, literature); and technical clubs (coding, AI/ML, robotics, cybersecurity). IIIT Bhagalpur also launched its **NCC unit (3 Bihar Sig Coy Bhagalpur)** on **09 October 2025** with 50 seats under Officer In-Charge **Dr. Tameshwer Nath** (`tnath.mea@iiitbh.ac.in`).",
    ),
    # =========================================================================
    # 8. HOW TO REACH, TRANSPORT, GUEST HOUSE & NEARBY HOTELS
    # =========================================================================
    _fact(
        "fact_how_to_reach_rail_air_road",
        "How to Reach IIIT Bhagalpur (Rail, Air & Road)",
        "How to Reach",
        "https://www.iiitbh.ac.in/how-reach",
        "**IIIT Bhagalpur** (Sabour, Bhagalpur - 813210, Bihar) is easily accessible by rail, air, and road: **Nearest Railway Stations:** (1) **Sabour Railway Station** — just **2 km** away (10–15 minutes to campus); (2) **Bhagalpur Junction** (major railhead with direct trains to Delhi, Mumbai, Kolkata, Patna, Bengaluru, etc.) — 30–40 minutes by shared auto (₹30–50/person) or individual auto/taxi (~₹200) with 24-hour availability; (3) **Naugachia Railway Station**. **Nearest Airports:** Baba Baidyanath Airport **Deoghar** (134 km), Jay Prakash Narayan International Airport **Patna** (235 km), **Bagdogra** Airport Siliguri (245 km), and Netaji Subhas Chandra Bose International Airport **Kolkata** (435 km). **Road:** Accessible via **NH 19** and **NH 114**.",
    ),
    _fact(
        "fact_guest_house_and_nearby_hotels",
        "Campus Guest House & Hotels Near IIIT Bhagalpur",
        "Campus",
        "https://www.iiitbh.ac.in/contact-guest-house",
        "IIIT Bhagalpur has an on-campus **Guest House** with **9 AC double-bed rooms** (₹1,000/day excluding GST, equipped with Wi-Fi, LAN, water heater, study table, almirah, common dining/TV area, and paid college mess access) plus a **3-room Transit Guest House** for official visitors. Booking contacts: **Dr. Prakash Ranjan** (`pranjan.ece@iiitbh.ac.in`, `+91-7739306945`) and **Dr. Prabhat Kumar Vidyarthi** (`pkvidyarthi.ece@iiitbh.ac.in`, `+91-7903285456`); Caretakers: Mr. Rahul Kumar (`+91-7766081519`), Mr. Roshan (`+91-6201062846`), and Transit Guest House Mr. Kishore (`+91-6364053153`). Nearby city hotels (5.3–7.6 km away) include Hotel Chinmaye Inn (5.3 km), Vaibhav Hotel (5.8 km), Hotel Panchwati (6.0 km), Hotel Bhawna International (6.1 km), Hotel Rajhans International (6.1 km), Hotel Ashoka Grand (7.4 km), and Hotel Shriyas Residency (7.6 km).",
    ),
    # =========================================================================
    # 9. MOUs & COLLABORATIONS
    # =========================================================================
    _fact(
        "fact_mous_institutional_industry",
        "MoUs & R&D Collaborations Signed by IIIT Bhagalpur",
        "MoUs",
        "https://www.iiitbh.ac.in/node/604",
        "IIIT Bhagalpur has signed key Memorandums of Understanding (MoUs) and R&D agreements with national, international, and industry partners: (1) **NIT Meghalaya** (signed **03 August 2026** on 9th Foundation Day for academic & research collaboration); (2) **Bajaj Auto Foundation** (signed **26 February 2026** to establish the **BEST — Bajaj Engineering Skill Training Lab**); (3) **IIT Guwahati Technology Innovation Development Foundation (IITG-TIDF)** (2026 collaborative R&D agreement on Mg-Ca alloy underwater corrosion resistance); (4) **NIT Patna & IIT Patna** (joint PG/Ph.D. supervision, lab/library sharing); (5) **AIIMS Patna** (AI/ML healthcare diagnostics); (6) **BAU Sabour** (AI in agriculture); (7) **CIPET** (AI, ML & 3D printing); (8) **BCE Bhagalpur** (robotics & drones); (9) **Curtin University, Malaysia**; (10) **Human Resocia, Japan**; and (11) **eduCLaas, Singapore**.",
    ),
    # =========================================================================
    # 10. RESEARCH, SPONSORED PROJECTS, PATENTS & LABS
    # =========================================================================
    _fact(
        "fact_research_sponsored_projects_1",
        "Major Sponsored Research Projects (NQM, DRDO, MeitY, BAU, DST, IITG-TIDF)",
        "Research",
        "https://www.iiitbh.ac.in/sponsored-project",
        "IIIT Bhagalpur conducts active funded research across Quantum Tech, AI, VLSI, Biomedical Engineering, Agriculture, Robotics, and Materials. Major sponsored projects include: (1) **National Quantum Mission (NQM), DST** — *Undergraduate Teaching Laboratories in Quantum Technologies* (Dr. Dheeraj Kumar Sinha, 2026); (2) **MeitY Chip to Startup (C2S)** — *Low-Power FPGA-Accelerated Embedded 2D-CNN for Real-Time Biomedical Imaging* (**₹85.99 Lakhs**, Dr. Sandeep Raj & Dr. Dheeraj Kumar Sinha); (3) **BAU Sabour** — *AI Module for Detection of Pests & Diseases of Major Crops of Bihar* (**₹75 Lakhs**, Dr. Sandeep Raj); (4) **DRDO** — *Fire-Resistant Hollow Tubes for Gun Barrel Applications via Wire Arc Additive Manufacturing* (**₹46.63 Lakhs**, Dr. Tameshwer Nath); (5) **DST-SERB SRG** — *ESD Protection Circuits for High-Speed I/O & RFICs* (**₹24.92 Lakhs**, Dr. Dheeraj Kumar Sinha); (6) **NPIU (MHRD)** — *Ratcheting Behaviour of Indian Rail Steel* (**₹18.77 Lakhs**, Dr. Abhinav Gautam); (7) **TiHAN, IIT Hyderabad** — *UAV-Based Maize Crop Disease Detection* (**₹17.5 Lakhs**, Dr. Thejaswini M & Dr. Gaurav Kumar); and (8) **IITG-TIDF** — *Mg-Ca Alloy for Underwater Corrosion Resistance* (Dr. Purnendu Kumar Mandal, 2026).",
    ),
    _fact(
        "fact_research_sponsored_projects_2_ip",
        "iHUB Projects, FDPs/Workshops, Patents & Copyrights",
        "Research",
        "https://www.iiitbh.ac.in/patent-copyright-0",
        "Additional funded projects at IIIT Bhagalpur include **iHUB DivyaSampark (IIT Roorkee)** grants (*Electromagnetic Energy Harvesting for WSN & IoT*, **₹14.35L**, Dr. Prakash Ranjan & Dr. Chetan Barde; *Metasurface Sensors for HMI*, **₹11.1L**, Dr. Chetan Barde & Dr. Prakash Ranjan), **DST-NCSTC** *CyberMitra* (**₹4.8L**, Dr. Thejaswini M), **TEQIP** *IoT Precision Farming* (**₹7.67L**, Dr. Dilip Kumar Choubey), plus completed **NPIU (₹16.7L)**, **DSIR (₹9.57L)**, and **CSIR (₹5.15L)** projects. Per NIRF 2026, the institute has **9 patents published (2022–2024)** and **2 granted patents** (e.g., `202231060699`), plus granted copyrights. In 2026–27, IIIT Bhagalpur hosted Drone & IoT (Apr 2026), ML/DL in Agriculture & Biomedical (May 2026), Robotics & Automation FDP (Jun 2026), IKS & NEP 2020 (Jun 2026), and an **AICTE ATAL FDP on AI & ML** (Jan 5–11, 2027, CoE AI & DS setup in 2021).",
    ),
    _fact(
        "fact_research_departmental_labs",
        "Departmental Laboratories & Research Facilities",
        "Research",
        "https://www.iiitbh.ac.in/computer-science-and-engineering",
        "IIIT Bhagalpur houses specialized laboratories across its departments plus a **Centre of Excellence in AI & DS**: **CSE Labs:** Artificial Intelligence Lab, Compiler Design Lab, Computer Graphics Lab, Computer Networks Lab, DBMS Lab, OOP Lab, and Programming Lab. **ECE Labs:** Analog & Digital Lab, Antenna & Microwave Lab, Communication Lab, DSP Lab, Design Lab, IoT & Embedded System Lab, Microprocessor Lab, and VLSI Lab. **MEA Labs:** Engineering Graphics, Electrical Machine Lab, Manufacturing Lab, Mechatronics Lab, Robotics Lab, Sensor & Control Lab, Simulation Lab, SOM Lab, and Central Workshop.",
    ),
    # =========================================================================
    # 11. PLACEMENTS, PACKAGES & VISITING COMPANIES
    # =========================================================================
    _fact(
        "fact_placements_latest_overview",
        "Latest Placement Statistics & Top Packages",
        "Placements",
        "https://www.iiitbh.ac.in/btech-admission",
        "According to IIIT Bhagalpur's official UG Admissions portal (`iiitbh.ac.in/btech-admission`), for the recent graduating batch the **highest package offered was ₹60 LPA** with an **average package of approximately ₹11.3 LPA** (and previous peak cycles reaching **₹83 LPA** from **Atlassian**, with **₹10.35 LPA** average and **201+ offers** in 2025, and **161+ offers from 130+ visiting companies** in 2026). Training & Placement Cell Faculty In-Charge: **Dr. Chetan Barde** (`tnp_fic@iiitbh.ac.in`, `+91-8839603896`), T&P Portal: `tnp.iiitbh.ac.in`.",
    ),
    _fact(
        "fact_placements_nirf_2026_official",
        "Official NIRF 2026 Placement & Graduation Data",
        "Placements",
        "https://www.iiitbh.ac.in/sites/default/files/2026/News/Indian%20Institute%20of%20Information%20Technology%20Bhagalpur20260225-.pdf",
        "Official **NIRF 2026 Engineering (`IR-E-U-0953`)** placement disclosures for IIIT Bhagalpur B.Tech (UG 4-Year) show: **2024–25 graduating batch:** 247 graduated, **167 placed**, **median salary ₹9.00 LPA**, 2 higher studies; **2023–24 graduating batch:** 119 graduated, **104 placed**, **median salary ₹7.00 LPA**, 3 higher studies; **2022–23 graduating batch:** 67 graduated, **60 placed**, **median salary ₹10.00 LPA**, 2 higher studies. For M.Tech (PG 2-Year): 9 of 16 placed in 2022–23 (median ₹7.00 LPA), 4 of 8 in 2023–24 (median ₹8.00 LPA), and 2 of 10 in 2024–25 (median ₹7.00 LPA).",
    ),
    _fact(
        "fact_placements_visiting_companies",
        "Top Recruiting Companies Visiting IIIT Bhagalpur",
        "Placements",
        "http://tnp.iiitbh.ac.in/",
        "Over **130+ companies** visit IIIT Bhagalpur for campus recruitment and internships across software, fintech, AI/DS, and core electronics/mechatronics. Prominent recruiters include **Atlassian, Amazon, Microsoft, NVIDIA, ServiceNow, Cred, Adobe, Google, Cisco, Media.net, Razorpay, ZS Associates, Deloitte, Western Digital, Cadence, National Instruments, Intuit, Samsung, IBM, Infosys, TCS, Virtusa, Josh Technology Group, MAQ Software, Publicis Sapient, Zscaler, Groww, Nykaa, Chalo, Vassar Labs, Practo, Mitsogo, Kaar Technology**, and **Human Resocia (Japan)**.",
    ),
    _fact(
        "fact_placements_tpc_procedure",
        "Training & Placement Cell (TPC) Recruitment Procedure",
        "Placements",
        "http://tnp.iiitbh.ac.in/",
        "Campus placements at IIIT Bhagalpur are managed by the **Training & Placement Cell (TPC)**. Companies submit an online **Job Announcement Form (JAF)** and receive an exclusive recruiter login, followed by **Pre-Placement Talks (PPT)**, online student resume submission & shortlisting, and technical/HR interviews (hosted at IIIT Bhagalpur campus or partner venues). Companies submit final selected student lists on the same day, and TPC follows a **Single Job Offer Rule** (once placed, a student does not appear for further standard drives). Contact: **Dr. Chetan Barde** (`tnp_fic@iiitbh.ac.in`, `+91-8839603896`).",
    ),
    # =========================================================================
    # 12. ACHIEVEMENTS
    # =========================================================================
    _fact(
        "fact_achievements_institutional_and_student",
        "Institutional & Student Achievements of IIIT Bhagalpur",
        "Achievements",
        "https://www.iiitbh.ac.in/about-iiitbh",
        "Key achievements of IIIT Bhagalpur include: **Institutional:** Rapid transition to its permanent 50-acre Sabour campus (Phase-I completed 2024), NEP 2020 curriculum rollout, **ICMR/AIIMS Patna-validated COVID-19 & pneumonia diagnostic software** developed by IIIT Bhagalpur researchers, and active NIRF participation. **Student Achievements:** **Team Lazy Propagators** secured **AIR 308** (among 4,000+ teams) in **ICPC**; **Team CodeGenius** won **1st Place** at **NMIT Hacks**; multiple finalist/winning teams in **Smart India Hackathon (SIH)** (including Internal SIH 2026 hosted on **5th September 2026**), IIT (ISM) Dhanbad Hackfest, IIT Patna Hackatrack, and IISc MathWorks Minidrone Competition; GSoC selections; and **Startup Bihar** seed-funded student startups such as *Tip2Trip.com* and *Kalaa*.",
    ),
    # =========================================================================
    # 13. ADMISSIONS, FEES & SCHOLARSHIPS
    # =========================================================================
    _fact(
        "fact_admissions_btech_process_2026",
        "B.Tech Admissions Process & Closing Ranks",
        "Admissions",
        "https://www.iiitbh.ac.in/btech-admission",
        "B.Tech admissions at IIIT Bhagalpur are conducted through **JEE (Main)** ranks via **JoSAA**, **CSAB** special rounds, and **DASA**. For the **2026–27** cycle, physical reporting is at the Lecture Hall Complex (Aug 13–21, 2026), Induction (Aug 19–21), and classes from Aug 24, 2026 (`admission.iiitbh.ac.in`). Official published **Closing Ranks (2023)** for Gender-Neutral OPEN/EWS/OBC-NCL/SC/ST: **CSE:** 49,435 / 56,035 / 61,146 / 194,513 / 438,018; **MnC:** 55,776 / 57,555 / 68,455 / 233,850; **ECE:** 60,089 / 63,619 / 73,148 / 242,147 / 581,560; **MEA:** 72,731 / 75,116 / 80,096 / 278,075 / 793,512. UG Admission queries: **Dr. Suraj** (`admission@iiitbh.ac.in`, `+91-8986670638`).",
    ),
    _fact(
        "fact_fee_structure_btech",
        "Fee Structure (B.Tech, M.Tech & Ph.D.) and Hostel/Mess Charges",
        "Admissions",
        "https://www.iiitbh.ac.in/btech-fee-structure",
        "For **B.Tech 2026–27 admissions**, First Semester Institute Fee is **₹1,78,621** (balance after JoSAA/CSAB adjustment: **₹1,08,621** for GEN/EWS/OBC-NCL; **₹1,48,621** for SC/ST/PwD) plus **₹41,000** hostel/mess advance; per 2025 structure, tuition is **₹1,31,769/sem**, hostel **₹22,000/sem**, and mess ~**₹16,000** (4 months). For **M.Tech**, tuition is **₹50,000/sem** (total **₹62,250** odd / **₹61,250** even sem + ₹18,700 one-time at admission + ₹28,000/sem hostel+mess). For **Ph.D.**, tuition is **₹35,000/sem** (total **₹47,250** odd / **₹46,250** even sem + ₹18,700 one-time + ₹28,000/sem hostel+mess).",
    ),
    _fact(
        "fact_financial_aid_scholarships",
        "Scholarships & Education Loan Facilities",
        "Admissions",
        "https://www.iiitbh.ac.in/financial-aid",
        "IIIT Bhagalpur students can avail **Central & State Government Scholarships** via the **National Scholarship Portal (NSP)** (Top-Class SC/ST Education, Minority Merit-cum-Means, PwD, State Post-Matric schemes, and State Fee Reimbursement for UP, MP, Telangana, Jharkhand, Bihar, etc.) as well as **PSU Scholarships** (ONGC, SAIL, NTPC, Coal India). Education loans are facilitated through **Vidya Lakshmi Portal**, **Bihar Student Credit Card Scheme**, and banks including SBI Scholar Loan, UCO Bank, PNB, and Canara Bank. Contact: **Dr. Dheeraj Kumar Sinha** (`dosa@iiitbh.ac.in`).",
    ),
    # =========================================================================
    # 14. CAMPUS FACILITIES (LIBRARY, COMPUTER CENTRE, BANK, SECURITY, TRANSPORT)
    # =========================================================================
    _fact(
        "fact_facilities_library_and_cc",
        "Vikramashila Central Library, Computer Centre & IT Support",
        "Facilities",
        "https://www.iiitbh.ac.in/computer-centre",
        "IIIT Bhagalpur features the **Vikramashila Central Library** (automated with **KOHA** Library Management Software and OPAC access, offering thousands of textbooks, reference books, and e-resources) and a modern **Computer Centre** (F/I: **Dr. Dilip Kumar Choubey**, `hocc@iiitbh.ac.in`; Network Assistant: **Mr. Sanjiv Kumar**, `ccoffice@iiitbh.ac.in`, `+91-7004189055`). The Computer Centre manages a **Dell PowerEdge R730** server, 300+ networked nodes, 20 KVA online UPS, firewall/IDS, campus-wide OFC LAN & Wi-Fi, backed by **1 Gbps National Knowledge Network (NKN)** internet. Support emails: `ccsupport@iiitbh.ac.in` (network/hardware) and `emailsupport@iiitbh.ac.in` (webmail).",
    ),
    _fact(
        "fact_facilities_bank_post_transport_security",
        "Bank, ATM, Post Office, Transport & Campus Security",
        "Facilities",
        "https://www.iiitbh.ac.in/bank-and-amt",
        "Essential campus services at IIIT Bhagalpur include: **Banking & Postal:** An on-campus **UCO Bank** branch with ATM, an **SBI ATM** inside the academic building, and an **Indian Post Office** on campus near the main gate. **Transport:** Institute vehicles including a 5-seater **Tata Nexon EV** (`BR01HE2197`) for student/staff official transport. **Safety & Security:** Round-the-clock security guards and two security supervisors headed by **Dr. Prakash Ranjan** (Faculty In-Charge Security, `pranjan.ece@iiitbh.ac.in`, `+91-7739306945`); 40 km/h campus speed limit; mandatory ID cards; Anti-Ragging Committee, ICC/Women Cell, and Grievance Redressal Cell.",
    ),
    # =========================================================================
    # 15. OFFICIAL CONTACT DIRECTORY
    # =========================================================================
    _fact(
        "fact_contact_directory",
        "Official IIIT Bhagalpur Contact Directory",
        "Contact",
        "https://www.iiitbh.ac.in/contact-us",
        "**IIIT Bhagalpur Contact Directory** (Address: Indian Institute of Information Technology Bhagalpur, Sabour, Bhagalpur - 813210, Bihar): **Director:** Prof. Madhusudan Singh (`director@iiitbh.ac.in`, `0641-2201064`); **Registrar I/C & PRO:** Dr. Dheeraj Kumar Sinha (`registrar@iiitbh.ac.in`, `pro@iiitbh.ac.in`, `+91-7632995205`); **B.Tech Admissions:** Dr. Suraj (`admission@iiitbh.ac.in`, `+91-8986670638`); **PG (M.Tech & Ph.D.) Admissions:** Dr. Sandeep Raj (`sraj.ece@iiitbh.ac.in`, `+91-9386199102`); **Academic Affairs:** Dr. Himadri Nayak (`doaa@iiitbh.ac.in`, `+91-7632995210`); **Training & Placement:** Dr. Chetan Barde (`tnp_fic@iiitbh.ac.in`, `+91-8839603896`); **CPIO (RTI):** Dr. Sanjay Kumar (`cpio@iiitbh.ac.in`, `+91-8957894601`).",
    ),
]


def validate_facts(facts: List[Dict[str, Any]]) -> None:
    """Ensure all facts have unique IDs and non-empty text/metadata."""
    seen_ids = set()
    for idx, item in enumerate(facts, start=1):
        fid = item.get("id", "").strip()
        text = item.get("text", "").strip()
        meta = item.get("metadata", {})
        if not fid:
            raise ValueError(f"Fact #{idx} is missing an 'id'.")
        if fid in seen_ids:
            raise ValueError(f"Duplicate fact ID detected: '{fid}'")
        seen_ids.add(fid)
        if len(text) < 20:
            raise ValueError(f"Fact '{fid}' has overly short text ({len(text)} chars).")
        for required_key in ("title", "category", "source_url"):
            if not meta.get(required_key):
                raise ValueError(f"Fact '{fid}' metadata missing '{required_key}'.")


def seed_facts(clear_first: bool = False, batch_size: int = 10) -> None:
    """Embed and upsert all IIITBH_FACTS into Pinecone Vector DB."""
    from config.pinecone_client import pinecone_client

    validate_facts(IIITBH_FACTS)
    print(f"[INFO] Validated {len(IIITBH_FACTS)} IIIT Bhagalpur facts.")

    if clear_first:
        print(f"[INFO] Clearing existing vectors in namespace '{KNOWLEDGE_NAMESPACE}'...")
        del_res = pinecone_client.delete_vectors(
            delete_all=True, namespace=KNOWLEDGE_NAMESPACE
        )
        print(f"[INFO] Delete result: {del_res}")

    total_upserted = 0
    for start in range(0, len(IIITBH_FACTS), batch_size):
        batch = IIITBH_FACTS[start : start + batch_size]
        res = pinecone_client.upsert_texts(
            items=batch, namespace=KNOWLEDGE_NAMESPACE
        )
        count = res.get("upserted_count", len(batch))
        total_upserted += count
        backend = res.get("backend", "pinecone")
        print(
            f"[OK] Batch {start // batch_size + 1}: upserted {count} vectors "
            f"(namespace='{KNOWLEDGE_NAMESPACE}', backend='{backend}')"
        )

    stats = pinecone_client.describe_index_stats()
    print(f"[DONE] Total facts seeded: {total_upserted}")
    print(f"[STATS] Index stats: {stats}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Seed IIIT Bhagalpur institutional knowledge into Pinecone Vector DB."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and list all facts without writing to Pinecone.",
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Wipe existing vectors in 'iiit_bhagalpur' namespace before seeding.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=10,
        help="Number of facts per upsert batch (default: 10).",
    )
    args = parser.parse_args()

    validate_facts(IIITBH_FACTS)

    if args.dry_run:
        print(f"[DRY-RUN] {len(IIITBH_FACTS)} facts validated successfully:")
        for i, f in enumerate(IIITBH_FACTS, start=1):
            m = f["metadata"]
            print(f"  {i:02d}. [{m['category']}] {f['id']} — {m['title']} ({len(f['text'])} chars)")
        return

    seed_facts(clear_first=args.clear, batch_size=args.batch_size)


if __name__ == "__main__":
    main()
