# IIIT Bhagalpur — Mitra AI Campus Guide & Backend Platform

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Framework-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![Vector DB](https://img.shields.io/badge/Vector%20DB-Pinecone-green.svg)](https://www.pinecone.io/)
[![Queue](https://img.shields.io/badge/Message%20Broker-RabbitMQ-orange.svg)](https://www.rabbitmq.com/)
[![Checkpointer](https://img.shields.io/badge/Cache%20%26%20Checkpointer-Redis-red.svg)](https://redis.io/)
[![Database](https://img.shields.io/badge/NoSQL-MongoDB-47A248.svg)](https://www.mongodb.com/)
[![Protocol](https://img.shields.io/badge/Protocol-FastMCP%20v4.2-purple.svg)](https://modelcontextprotocol.io/)

---

## 🏛️ Project Overview

**Mitra (मित्र)** is the official intelligent AI Campus Guide and interactive companion for **IIIT Bhagalpur (Indian Institute of Information Technology, Bhagalpur)** — an **Institute of National Importance (INI)** under the Ministry of Education, Government of India.

This repository powers the backend ecosystem for Mitra, featuring:
1. **Institutional RAG AI**: Grounded answers using local 384-dimensional sentence embeddings (`all-MiniLM-L6-v2`) and Pinecone vector database.
2. **Real-time SSE Streaming**: Server-Sent Events (`text/event-stream`) delivering token-by-token GitHub-flavored Markdown.
3. **Dual-Store Simultaneous Reload & Synchronization**: Synchronizes transient Redis checkpoints with permanent MongoDB chat records so users never miss chat history across reloads.
4. **Asynchronous RabbitMQ Chat Pipeline**: Decoupled persistence where `ChatProducer` dispatches messages to `chat_queue`, and `ChatConsumer` worker persists them to MongoDB and clears Redis checkpoints.
5. **Automated Institutional Fact Seeder**: Developer-guarded web scraper using LangChain `WebBaseLoader` and an AI Fact Recognizer extracting structured facts ready for human review and vector database injection.
6. **FastMCP Server**: Stateless Model Context Protocol (MCP) server exposing strictly **one tool** (`ask_mitra`) and institutional resources (`mitra://about`, `mitra://topics`) to external LLM clients (Claude Desktop, ChatGPT, Gemini, Cursor).

---

## 📐 High-Level Architecture & Data Flow

```mermaid
flowchart TD
    User([User / Web / Mobile App]) -->|HTTP / SSE| FastAPIGateway[FastAPI Gateway :8000]
    Dev([Developer / Admin]) -->|Dev Key / Token| FastAPIGateway
    ExtLLM([Claude Desktop / ChatGPT / Gemini]) -->|MCP / Stdio| FastMCP[FastMCP Server :8000/mcp]

    subgraph Middleware & Security
        AuthMiddleware[JWT Bearer Middleware]
        DevMiddleware[Developer Guard X-Developer-Key]
        RateLimiter[Redis Sliding-Window Rate Limiter]
    end

    FastAPIGateway --> AuthMiddleware
    FastAPIGateway --> DevMiddleware
    FastAPIGateway --> RateLimiter

    subgraph Core AI & RAG Subsystem
        MiniLM[Local MiniLM-L6-v2 Embeddings 384-dim]
        PineconeDB[(Pinecone Vector DB iiit_bhagalpur)]
        LangGraphAgent[Mitra LangGraph AI Agent]
        OpenRouterLLM[OpenRouter meta-llama/llama-3.3-70b]
        
        MiniLM --> PineconeDB
        PineconeDB -->|Top-K Institutional Facts| LangGraphAgent
        LangGraphAgent --> OpenRouterLLM
    end

    subgraph Asynchronous Email Notification Subsystem
        EmailProducer[Auth Email Producer]
        EmailQueue[RabbitMQ email_queue]
        EmailWorker[Email Consumer Worker]
        BrevoSMTP[Brevo SMTP / Delivery Service]
        
        AuthMiddleware -.-> EmailProducer
        EmailProducer -->|Publish OTP & Welcome Emails| EmailQueue
        EmailQueue --> EmailWorker
        EmailWorker --> BrevoSMTP
    end

    subgraph Dual-Store & Asynchronous Queue
        RedisStore[(Redis Checkpointer)]
        RabbitMQ[RabbitMQ Message Broker chat_queue]
        ChatWorker[Chat Consumer Worker]
        MongoDB[(MongoDB Chat Collection)]
        
        LangGraphAgent -.->|Ephemeral Checkpoints| RedisStore
        LangGraphAgent -->|Publish Message Turn| RabbitMQ
        RabbitMQ --> ChatWorker
        ChatWorker -->|Permanent Persistence| MongoDB
        ChatWorker -.->|Prune Completed Checkpoints| RedisStore
    end

    subgraph Knowledge Acquisition
        WebLoader[LangChain WebBaseLoader]
        FactRecognizer[AI Fact Recognizer Persona]
        ReviewedFacts[Developer Review & Verification]
        
        WebLoader --> FactRecognizer
        FactRecognizer --> ReviewedFacts
        ReviewedFacts -->|Batch Vector Upsert| PineconeDB
    end

    FastAPIGateway --> Core AI & RAG Subsystem
    FastAPIGateway --> Knowledge Acquisition
    FastMCP --> MiniLM
```

---

## 🔐 Authentication, JWT & Security Architecture

### 1. Token Lifecycle & Structure
The platform employs standard JSON Web Tokens (JWT) using `HS256` symmetric signing:
- **Access Token**: Short-lived (typically 60 minutes) used to authenticate API requests.
- **Refresh Token**: Long-lived (typically 7–30 days) used to issue fresh access tokens without re-prompting credentials.

#### Token Payload Claims:
```json
{
  "user_id": "673f4b1234567890abcdef12",
  "email_id": "aryan.cse24@iiitbh.ac.in",
  "role": "developer",
  "user_name": "Aryan Sharma",
  "exp": 1732684800,
  "iat": 1732681200
}
```

### 2. Authorization Headers
All protected user endpoints require the standard `Authorization` header:
```http
Authorization: Bearer <your_jwt_access_token>
```

### 3. Role-Based Access Control (RBAC) & Developer Gateway
Certain mission-critical operational endpoints (Vector DB injection, Database Seeding, Developer Status) are guarded by `require_developer`. To access developer endpoints, a request must fulfill **at least one** of:
1. Provide the developer master API key in header:
   ```http
   X-Developer-Key: dev_secret_key_2026_xyz
   ```
2. Provide a valid Bearer JWT where `role` claim is `"developer"` or `"admin"`.

### 4. Sliding-Window Log Rate Limiting
To prevent abuse, protect downstream LLM API quotas, and guard against denial of service, sensitive endpoints are gated by a Redis-backed Sliding-Window Log Rate Limiter:
- **Registration / Signup**: 5 requests per 60 seconds.
- **Login**: 5 requests per 60 seconds.
- **OTP Verification**: 5 requests per 60 seconds.
- **AI Chat Queries**: 15 requests per 60 seconds.
- **Developer Ingestion**: 10 requests per 60 seconds.

When a client breaches these limits, the gateway returns `429 Too Many Requests` with a descriptive retry cooldown.

---

## 📚 Complete API Endpoint Catalog

### Overview of Endpoint Groups

| Group | Base Path | Primary Purpose | Auth Required |
| :--- | :--- | :--- | :--- |
| **01. Health & Status** | `/health`, `/developer` | Liveness probes and developer gate checks | Public / Developer |
| **02. Auth & User** | `/auth` | Registration, login, OTP, tokens, password recovery | Public / Bearer JWT |
| **03. Mitra AI Assistant** | `/ai` | Synchronous RAG, SSE streaming, reload sync | Bearer JWT |
| **04. Chat Sessions** | `/chat` | Chat persistence, session management, dual sync | Bearer JWT |
| **05. Database Seeder** | `/database-seeder` | Web scraper and AI fact extraction pipeline | Developer Key / Token |
| **06. Vector Database** | `/vector-db` | Pinecone index statistics, manual injection, deletion | Developer Key / Token |
| **07. Embedding Service**| `/embedding` | Local 384-dim MiniLM-L6-v2 vector generation | Public / Internal |
| **08. FastMCP Server** | `/mcp` | Stateless MCP tool bridge for external LLM clients | Public (No Auth Required) |

---

### Group 01: Health & System Status

#### 1. System Health Check
- **Method**: `GET`
- **Path**: `/health`
- **When to use**: Monitoring uptime, Kubernetes/Docker liveness and readiness probes.
- **Headers**: None.
- **Response**:
```json
{
  "status": "healthy"
}
```

#### 2. Developer Gateway Status
- **Method**: `GET`
- **Path**: `/developer/status`
- **When to use**: Verifying developer authorization credentials before initiating administrative batch operations.
- **Headers**: `X-Developer-Key: <dev_key>` or `Authorization: Bearer <dev_jwt>`
- **Response**:
```json
{
  "status": "active",
  "access": "developer_granted",
  "rate_limiting": "sliding_window_log_active"
}
```

---

### Group 02: Authentication & Authorization (JWT)

#### 1. User Signup
- **Method**: `POST`
- **Path**: `/auth/signup` (or `/auth/register`)
- **When to use**: Registering new students, faculty, or developers.
- **Headers**: `Content-Type: application/json`
- **Request Body**:
```json
{
  "name": "Aryan Sharma",
  "email": "aryan.cse24@iiitbh.ac.in",
  "password": "SecurePassword@123",
  "role": "developer"
}
```
- **Response** (`201 Created`):
```json
{
  "message": "User registered successfully. Please verify your email with the OTP sent.",
  "user_id": "673f4b1234567890abcdef12"
}
```

#### 2. Verify OTP
- **Method**: `POST`
- **Path**: `/auth/verify-otp`
- **When to use**: Completing email verification post-registration or password reset.
- **Request Body**:
```json
{
  "email": "aryan.cse24@iiitbh.ac.in",
  "otp": "123456"
}
```
- **Response** (`200 OK`):
```json
{
  "message": "OTP verified successfully.",
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

#### 3. User Login
- **Method**: `POST`
- **Path**: `/auth/login`
- **When to use**: Authenticating users and obtaining JWT access/refresh tokens.
- **Request Body**:
```json
{
  "email": "aryan.cse24@iiitbh.ac.in",
  "password": "SecurePassword@123"
}
```
- **Response** (`200 OK`):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "user_id": "673f4b1234567890abcdef12",
    "name": "Aryan Sharma",
    "email": "aryan.cse24@iiitbh.ac.in",
    "role": "developer"
  }
}
```

#### 4. Refresh Access Token
- **Method**: `POST`
- **Path**: `/auth/refresh-token`
- **When to use**: Acquiring a new access token when the existing access token expires without logging the user out.
- **Request Body**:
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```
- **Response** (`200 OK`):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

#### 5. Forgot Password
- **Method**: `POST`
- **Path**: `/auth/forgot-password`
- **When to use**: Requesting a recovery OTP when a user forgets their password.
- **Request Body**:
```json
{
  "email": "aryan.cse24@iiitbh.ac.in"
}
```

#### 6. Reset Password
- **Method**: `POST`
- **Path**: `/auth/reset-password`
- **When to use**: Setting a new password with the received OTP.
- **Request Body**:
```json
{
  "email": "aryan.cse24@iiitbh.ac.in",
  "otp": "123456",
  "new_password": "NewSecurePassword@456"
}
```

#### 7. Change Password
- **Method**: `POST`
- **Path**: `/auth/change-password`
- **When to use**: Changing password from authenticated user settings.
- **Headers**: `Authorization: Bearer <access_token>`
- **Request Body**:
```json
{
  "old_password": "SecurePassword@123",
  "new_password": "BrandNewPassword@789"
}
```

#### 8. Get Current User Profile
- **Method**: `GET`
- **Path**: `/auth/me`
- **When to use**: Fetching logged-in user profile, permissions, and roles.
- **Headers**: `Authorization: Bearer <access_token>`

#### 9. Logout
- **Method**: `POST`
- **Path**: `/auth/logout`
- **When to use**: Terminating session and invalidating refresh token.
- **Headers**: `Authorization: Bearer <access_token>`

---

### Group 03: Mitra AI Assistant (RAG & SSE Streaming)

#### 1. Mitra AI Health Check
- **Method**: `GET`
- **Path**: `/ai/health`
- **When to use**: Verifying LLM provider connectivity (OpenRouter), Pinecone index availability, and Redis checkpointer readiness.
- **Response**:
```json
{
  "status": "healthy",
  "service": "Mitra AI Assistant",
  "vector_search": "active",
  "checkpointer": "redis"
}
```

#### 2. Ask Mitra (Synchronous RAG)
- **Method**: `POST`
- **Path**: `/ai/chat`
- **When to use**: Standard REST clients or automated services querying Mitra for verified institutional details.
- **Headers**: `Authorization: Bearer <access_token>`, `Content-Type: application/json`
- **Request Body**:
```json
{
  "message": "What branches of B.Tech are offered at IIIT Bhagalpur, and how are admissions conducted?",
  "session_id": "session_user_001",
  "user_name": "Aryan Sharma"
}
```
- **Response** (`200 OK`):
```json
{
  "session_id": "session_user_001",
  "user_name": "Aryan Sharma",
  "response": "### B.Tech Academic Programs at IIIT Bhagalpur\n\nIIIT Bhagalpur offers four-year Bachelor of Technology (B.Tech) degrees in four branches:\n- **Computer Science and Engineering (CSE)**\n- **Electronics and Communication Engineering (ECE)**\n- **Mechatronics and Automation Engineering (MEA)**\n- **Mathematics and Computing (MnC)**\n\n### Admission Procedure\nAdmissions are strictly merit-based through **JEE (Main)** via centralized counseling conducted by **JoSAA** and **CSAB**.",
  "relevant_facts_count": 3
}
```

#### 3. Ask Mitra (Real-time SSE Stream)
- **Method**: `POST`
- **Path**: `/ai/chat/stream`
- **When to use**: Frontend web and mobile applications providing a live ChatGPT-style streaming typing experience.
- **Headers**: `Accept: text/event-stream`, `Authorization: Bearer <access_token>`
- **Request Body**: Same as `/ai/chat`.
- **Response Stream (`text/event-stream`)**:
```http
HTTP/1.1 200 OK
Content-Type: text/event-stream; charset=utf-8
Cache-Control: no-cache

data: {"token": "###", "done": false}

data: {"token": " Placement", "done": false}

data: {"token": " Highlights", "done": false}

data: {"token": "", "done": true, "response": "### Placement Highlights\n- **Highest CTC**: 39+ LPA\n- **Marquee Recruiters**: Amazon, Microsoft, Synopsys, Intuit."}
```

#### 4. Get Session History
- **Method**: `GET`
- **Path**: `/ai/session/{session_id}`
- **When to use**: Retrieving active dialogue history for a session from the Redis checkpointer.
- **Headers**: `Authorization: Bearer <access_token>`

#### 5. Reload & Sync Session History (Dual-Store Check)
- **Method**: `GET` and `POST`
- **Path**: `/ai/session/{session_id}/reload`
- **When to use**: Triggered when a user reloads the browser, opens an existing session tab, or reconnects after being offline.
- **Behavior**: Simultaneously queries MongoDB and Redis, reconciles discrepancies, writes missing turns into MongoDB, and synchronizes state so user never misses chat turns.
- **Response**:
```json
{
  "session_id": "session_user_001",
  "status": "synchronized",
  "source": "simultaneous_dual_store",
  "messages_count": 8,
  "history": [
    {
      "sender": "user",
      "text": "Tell me about the permanent campus.",
      "timestamp": "2026-11-27T04:30:00"
    },
    {
      "sender": "ai",
      "text": "IIIT Bhagalpur's permanent campus spans 50 acres in Sabour along the banks of River Ganga.",
      "timestamp": "2026-11-27T04:30:04"
    }
  ]
}
```

---

### Group 04: Chat Session Management (Dual-Store & RabbitMQ)

#### 1. Send Chat Message
- **Method**: `POST`
- **Path**: `/chat/message`
- **When to use**: Sending human chat turns directly into the microservice chat pipeline.
- **Headers**: `Authorization: Bearer <access_token>`
- **Request Body**:
```json
{
  "chat_session_id": "session_user_001",
  "message": "When was the institute established?",
  "sender": "user"
}
```
- **Response**:
```json
{
  "status": "queued",
  "chat_session_id": "session_user_001",
  "message": "Message accepted and queued for persistence."
}
```

#### 2. List User Chat Sessions
- **Method**: `GET`
- **Path**: `/chat/sessions`
- **When to use**: Populating the chat session history sidebar on the frontend.
- **Headers**: `Authorization: Bearer <access_token>`
- **Response**:
```json
{
  "sessions": [
    {
      "chat_session_id": "session_user_001",
      "title": "B.Tech Programs and Admissions",
      "last_updated": "2026-11-27T04:35:00",
      "message_count": 6
    }
  ]
}
```

#### 3. Get Specific Chat Session
- **Method**: `GET`
- **Path**: `/chat/{chat_session_id}`
- **When to use**: Loading an archive chat thread from MongoDB.
- **Headers**: `Authorization: Bearer <access_token>`

#### 4. Reload & Dual-Store Sync
- **Method**: `POST`
- **Path**: `/chat/{chat_session_id}/reload`
- **When to use**: Explicit client sync request to merge and synchronize Redis checkpoints with MongoDB.

#### 5. Delete Chat Session
- **Method**: `DELETE`
- **Path**: `/chat/{chat_session_id}`
- **When to use**: User requests deletion of their conversation history.

---

### Group 05: Database Seeder (Web Scraper & AI Fact Extractor)

*All Database Seeder endpoints require Developer Authorization (`require_developer`).*

#### 1. Seeder Service Status
- **Method**: `GET`
- **Path**: `/database-seeder/status`
- **When to use**: Checking the readiness of LangChain scrapers, AI Fact Extractor, and Pinecone vector store.
- **Headers**: `X-Developer-Key: <dev_key>`

#### 2. Preview Scraped URL Content
- **Method**: `POST`
- **Path**: `/database-seeder/preview`
- **When to use**: Checking if a target institutional URL can be scraped cleanly and inspecting sanitized raw text before executing AI extraction.
- **Request Body**:
```json
{
  "url": "https://www.iiitbh.ac.in/about",
  "max_characters": 1200
}
```
- **Response**:
```json
{
  "url": "https://www.iiitbh.ac.in/about",
  "title": "About IIIT Bhagalpur",
  "content_preview": "Indian Institute of Information Technology Bhagalpur is an Institute of National Importance...",
  "total_characters": 4580,
  "status": "success"
}
```

#### 3. Extract & Review Institutional Facts (AI Fact Recognizer)
- **Method**: `POST`
- **Path**: `/database-seeder/extract`
- **When to use**: Running the LangChain scraper and the AI Fact Recognizer to extract structured facts matching Pinecone schema. **Does NOT store in the database**, allowing the human developer to inspect and approve facts.
- **Request Body**:
```json
{
  "url": "https://www.iiitbh.ac.in/academics",
  "category": "academics",
  "max_facts": 5
}
```
- **Response**:
```json
{
  "url": "https://www.iiitbh.ac.in/academics",
  "category": "academics",
  "facts_extracted": 3,
  "facts": [
    {
      "id": "iiitbh_mnc_program",
      "text": "IIIT Bhagalpur offers B.Tech in Mathematics and Computing (MnC) starting from academic session 2023-24.",
      "metadata": {
        "title": "Mathematics and Computing Program",
        "category": "academics",
        "source_url": "https://www.iiitbh.ac.in/academics",
        "confidence": 0.98,
        "scraped_at": "2026-11-27T04:45:00"
      }
    }
  ]
}
```

#### 4. Store Reviewed Facts into Vector DB
- **Method**: `POST`
- **Path**: `/database-seeder/store`
- **When to use**: After developer has reviewed, edited, or approved facts extracted from `/database-seeder/extract`. Generates 384-dimensional embeddings and stores them into Pinecone.
- **Request Body**:
```json
{
  "facts": [
    {
      "id": "iiitbh_mnc_program",
      "text": "IIIT Bhagalpur offers B.Tech in Mathematics and Computing (MnC).",
      "metadata": {
        "title": "Mathematics and Computing Program",
        "category": "academics",
        "source_url": "https://www.iiitbh.ac.in/academics",
        "confidence": 0.98
      }
    }
  ]
}
```
- **Response**:
```json
{
  "facts_stored": 1,
  "status": "success",
  "message": "Successfully stored 1 reviewed facts into Pinecone vector database."
}
```

#### 5. Direct End-to-End URL Seeding
- **Method**: `POST`
- **Path**: `/database-seeder/seed`
- **When to use**: Automated scraping and immediate ingestion into Pinecone in one call.
- **Request Body**:
```json
{
  "url": "https://www.iiitbh.ac.in/campus",
  "category": "campus",
  "max_facts": 5,
  "auto_store": true
}
```

---

### Group 06: Vector Database Management (Pinecone)

*Guarded by Developer Authorization (`require_developer`).*

#### 1. Get Vector DB Index Stats
- **Method**: `GET`
- **Path**: `/vector-db/stats`
- **When to use**: Checking total vector count, dimensions (384), index fullness, and namespaces.

#### 2. Inject Single Fact
- **Method**: `POST`
- **Path**: `/vector-db/inject`
- **When to use**: Manually adding an institutional fact vector into Pinecone.
- **Request Body**:
```json
{
  "id": "iiitbh_sabour_ganga",
  "text": "The permanent campus of IIIT Bhagalpur is spread over 50 acres along the banks of River Ganga in Sabour.",
  "metadata": {
    "title": "Sabour Campus Location",
    "category": "campus"
  }
}
```

#### 3. Inject Batch Facts
- **Method**: `POST`
- **Path**: `/vector-db/inject-batch`
- **When to use**: Bulk inserting up to 100 facts simultaneously.

#### 4. Delete Fact Vector
- **Method**: `DELETE`
- **Path**: `/vector-db/delete?id=iiitbh_sabour_ganga`
- **When to use**: Removing obsolete or superseded vectors by their ID.

---

### Group 07: Embedding Service (All-MiniLM-L6-v2)

#### 1. Embedding Model Info
- **Method**: `GET`
- **Path**: `/embedding/model-info`
- **When to use**: Verifying embedding dimension (384) and device accelerator (CPU/CUDA).

#### 2. Generate Single Embedding
- **Method**: `POST`
- **Path**: `/embedding/generate`
- **Request Body**: `{"text": "IIIT Bhagalpur placements"}`
- **Response**: `{"dimensions": 384, "embedding": [-0.045, 0.082, ...]}`

#### 3. Generate Batch Embeddings
- **Method**: `POST`
- **Path**: `/embedding/generate-batch`
- **Request Body**: `{"texts": ["Text 1", "Text 2"]}`

---

### Group 08: FastMCP Server (Claude / ChatGPT / Gemini Integration)

The FastMCP server exposes strictly **ONE tool** (`ask_mitra`) and institutional resources. External LLMs can converse with Mitra without needing full web UI access.

#### 1. MCP Server Status
- **Method**: `GET`
- **Path**: `/mcp/status`
- **Response**:
```json
{
  "server": "Mitra-IIITBhagalpur-MCP",
  "protocol": "FastMCP v4.2",
  "status": "ready",
  "tools": ["ask_mitra"],
  "resources": ["mitra://about", "mitra://topics"]
}
```

#### 2. Call `ask_mitra` Tool Bridge (Stateless RAG)
- **Method**: `POST`
- **Path**: `/mcp/ask`
- **When to use**: Calling the MCP tool via HTTP without requiring stdio client.
- **Request Body**:
```json
{
  "query": "What are the B.Tech branches and placement highlights at IIIT Bhagalpur?",
  "user_name": "External LLM User"
}
```
- **Response**: Returns verified Markdown directly grounded in Pinecone vector search.

#### 3. Read Institutional Resource
- **Method**: `GET`
- **Path**: `/mcp/resource?uri=mitra://about`
- **Supported URIs**:
  - `mitra://about`: Overview of IIIT Bhagalpur (INI, 50-acre Sabour campus, Ministry of Education).
  - `mitra://topics`: Supported knowledge categories (Academics, Placements, Campus, Admissions).

#### 4. Get Client Configuration
- **Method**: `GET`
- **Path**: `/mcp/config`
- **When to use**: Copying JSON configuration blocks directly into Claude Desktop or Cursor.

---

## 🤖 FastMCP Setup for External LLMs (Claude Desktop, Cursor, ChatGPT)

You can attach Mitra directly to Claude Desktop, Cursor, or any MCP-compatible AI assistant.

### Claude Desktop Configuration
Add the following to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "mitra-iiitbh": {
      "command": "python",
      "args": [
        "A:/Projects/Minor_Project/Backend/MCP/runner.py"
      ],
      "env": {
        "OPENROUTER_API_KEY": "your_openrouter_api_key_here",
        "PINECONE_API_KEY": "your_pinecone_api_key_here",
        "PINECONE_INDEX_NAME": "iiit-bhagalpur"
      }
    }
  }
}
```

Once configured, Claude can read `mitra://about` automatically and invoke the tool:
> `ask_mitra(query="What was the highest package at IIIT Bhagalpur?")`

---

## 💻 Frontend Developer Guide: Building the Mitra Web Application

This guide is designed for **Frontend Developers and AI Assistants** building a modern, responsive web application (React, Next.js, Vue, Svelte) for **Mitra (IIIT Bhagalpur AI Assistant)**. It provides end-to-end integration patterns, visual blueprints, TypeScript types, and copy-pasteable hooks.

---

### 1. Web Application Architecture & UI Blueprint

```mermaid
flowchart TD
    AppShell[App Shell / Root Layout] --> AuthModal[Auth Dialogs: Login / Signup / OTP]
    AppShell --> MainLayout[Main Workspace Layout]

    subgraph Sidebar [Collapsible Left Sidebar]
        BrandHeader[IIIT Bhagalpur Logo & Mitra Tagline]
        NewChatBtn["+ New Conversation"]
        SearchSessions[Search History Input]
        SessionList[Scrollable Conversation Threads]
        UserProfile[User Profile, Role Pill & Logout]
    end

    subgraph ChatWorkspace [Central Chat Screen]
        ChatHeader[Mitra Status Bar: Online / RAG Grounded / Dual-Sync Button]
        MessageFeed[Message Feed: GitHub Markdown + Code Blocks + Tables]
        StreamingBubble[Live Typing Animation & SSE Cursor]
        QuickPills[Quick Suggestion Chips: B.Tech, Placements, Campus, Fests]
        InputBar[Auto-Resizing Textarea + Submit / Stop Buttons]
    end

    subgraph AdminConsole [Developer / Seeder Modal /admin]
        SeederInput[Target URL Input + Category Select]
        PreviewCard[Sanitized Text Preview]
        FactReviewTable[Editable Fact Review Cards + Checkboxes]
        InjectBtn["Store Reviewed Facts to Vector DB"]
        StatsViewer[Pinecone Index Stats & Vector Search]
    end

    MainLayout --> Sidebar
    MainLayout --> ChatWorkspace
    MainLayout -.-> AdminConsole
```

---

### 2. Recommended Frontend Tech Stack

| Category | Recommended Libraries | Purpose |
| :--- | :--- | :--- |
| **Framework** | **Next.js 14+ (App Router)** or **Vite + React 18/19** | Modern SSR/SPA, fast HMR, file-based routing |
| **Styling** | **Tailwind CSS** + **Tailwind Typography (`@tailwindcss/typography`)** | Utility styling & beautiful markdown typography prose |
| **UI Components** | **shadcn/ui** (Radix UI) or **Chakra UI** | Accessible modals, popovers, dropdowns, buttons, toast alerts |
| **Markdown & Math** | **`react-markdown`**, **`remark-gfm`**, **`rehype-highlight`**, **`katex`** | Renders tables, code syntax highlighting, and LaTeX equations |
| **Icons** | **`lucide-react`** | High-quality icons (Send, Copy, Check, Reload, Sparkles, Trash) |
| **State & Cache** | **Zustand** or **TanStack Query (React Query)** | Minimal client state and query caching |

---

### 3. TypeScript Interfaces (`types/mitra.ts`)

Copy and paste these exact types into your frontend project to guarantee 100% type safety with backend responses:

```typescript
// ============================================================================
// types/mitra.ts - Type Definitions for Mitra IIIT Bhagalpur Web App
// ============================================================================

export type UserRole = "user" | "developer" | "admin";

export interface User {
  user_id: string;
  name: string;
  email: string;
  role: UserRole;
  created_at?: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
  user?: User;
}

export interface ChatMessageTurn {
  human_message: string;
  ai_response: string;
  time_asked?: string;
  metadata?: {
    sources?: string[];
    model?: string;
  };
}

export interface ChatSession {
  chat_session_id: string;
  user_id: string;
  title: string;
  messages: ChatMessageTurn[];
  created_at: string;
  updated_at: string;
}

export interface ChatSessionSummary {
  chat_session_id: string;
  user_id: string;
  title: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

// Real-Time SSE Stream Packet Types
export type SSEEvent =
  | { type: "start"; session_id: string; user_name: string }
  | { type: "sources"; sources: string[] }
  | { type: "chunk"; content: string }
  | { type: "done"; session_id: string };

// Database Seeder & Fact Extractor Types
export interface ScrapedFact {
  id: string;
  text: string;
  metadata: {
    title: string;
    category: "overview" | "academics" | "placements" | "campus" | "events" | "general";
    source_url?: string;
    confidence: number;
    scraped_at?: string;
  };
}

export interface FactExtractionResponse {
  url: string;
  category: string;
  facts_extracted: number;
  facts: ScrapedFact[];
}

export interface VectorDBStats {
  dimension: number;
  total_vector_count: number;
  namespaces: Record<string, { vector_count: number }>;
  backend: string;
}
```

---

### 4. Client Integration Recipes

#### Recipe A: Auth Manager with Automatic Token Refresh
Save this as `lib/apiClient.ts`. It manages the access token, injects the Bearer header, and automatically calls `/auth/refresh-token` on `401 Unauthorized`:

```typescript
// lib/apiClient.ts
const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

let accessToken: string | null = null;
let refreshToken: string | null = null;

export const setAuthTokens = (access: string, refresh: string) => {
  accessToken = access;
  refreshToken = refresh;
  if (typeof window !== "undefined") {
    localStorage.setItem("mitra_refresh_token", refresh);
  }
};

export const getAccessToken = () => accessToken;

export const apiFetch = async (endpoint: string, options: RequestInit = {}): Promise<Response> => {
  const headers = new Headers(options.headers || {});
  
  if (accessToken && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  let response = await fetch(`${BASE_URL}${endpoint}`, { ...options, headers });

  // Handle Token Expiry: If 401, exchange refresh_token for new access_token
  if (response.status === 401 && (refreshToken || localStorage.getItem("mitra_refresh_token"))) {
    const rfToken = refreshToken || localStorage.getItem("mitra_refresh_token");
    const refreshRes = await fetch(`${BASE_URL}/auth/refresh-token`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: rfToken }),
    });

    if (refreshRes.ok) {
      const tokenData = await refreshRes.json();
      setAuthTokens(tokenData.access_token, rfToken!);
      headers.set("Authorization", `Bearer ${tokenData.access_token}`);
      // Retry original request with fresh token
      response = await fetch(`${BASE_URL}${endpoint}`, { ...options, headers });
    } else {
      // Clear session if refresh token also expired
      accessToken = null;
      refreshToken = null;
      if (typeof window !== "undefined") {
        localStorage.removeItem("mitra_refresh_token");
        window.location.href = "/login";
      }
    }
  }

  return response;
};
```

---

#### Recipe B: Real-Time SSE Streaming Hook (`useMitraStream.ts`)
This hook streams answers token-by-token with GitHub Markdown support, live sources detection, and automatic queue persistence:

```typescript
// hooks/useMitraStream.ts
import { useState, useCallback } from "react";
import { getAccessToken } from "@/lib/apiClient";
import { SSEEvent } from "@/types/mitra";

export const useMitraStream = () => {
  const [streamingText, setStreamingText] = useState<string>("");
  const [sources, setSources] = useState<string[]>([]);
  const [isStreaming, setIsStreaming] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const streamChat = useCallback(
    async (
      message: string,
      sessionId: string,
      userName: string = "Student",
      onComplete?: (fullResponse: string, sources: string[]) => void
    ) => {
      setIsStreaming(true);
      setStreamingText("");
      setSources([]);
      setError(null);

      const token = getAccessToken();
      const headers: Record<string, string> = {
        "Content-Type": "application/json",
        Accept: "text/event-stream",
      };
      if (token) headers["Authorization"] = `Bearer ${token}`;

      try {
        const response = await fetch("http://127.0.0.1:8000/ai/chat/stream", {
          method: "POST",
          headers,
          body: JSON.stringify({
            message,
            session_id: sessionId,
            user_name: userName,
          }),
        });

        if (!response.ok) {
          throw new Error(`Server returned ${response.status}: ${response.statusText}`);
        }

        const reader = response.body?.getReader();
        const decoder = new TextDecoder("utf-8");
        let accumulated = "";
        let collectedSources: string[] = [];

        if (!reader) throw new Error("ReadableStream not supported by browser");

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          const chunk = decoder.decode(value, { stream: true });
          const lines = chunk.split("\n\n");

          for (const line of lines) {
            if (line.startsWith("data: ")) {
              const dataStr = line.replace("data: ", "").trim();
              if (dataStr === "[DONE]") {
                setIsStreaming(false);
                onComplete?.(accumulated, collectedSources);
                return;
              }

              try {
                const parsed: SSEEvent = JSON.parse(dataStr);
                if (parsed.type === "chunk") {
                  accumulated += parsed.content;
                  setStreamingText(accumulated);
                } else if (parsed.type === "sources") {
                  collectedSources = parsed.sources;
                  setSources(parsed.sources);
                } else if (parsed.type === "done") {
                  // Turn completed
                }
              } catch {
                // Ignore incomplete JSON buffers in partial chunks
              }
            }
          }
        }

        setIsStreaming(false);
        onComplete?.(accumulated, collectedSources);
      } catch (err: any) {
        setError(err.message || "Failed to communicate with Mitra.");
        setIsStreaming(false);
      }
    },
    []
  );

  return { streamChat, streamingText, sources, isStreaming, error };
};
```

---

#### Recipe C: Dual-Store Simultaneous Session Reload on Mount
**Critical for User Experience**: When the user reloads their browser, switches tabs, or reconnects, invoke this hook to query MongoDB and Redis checkpointer simultaneously:

```typescript
// hooks/useSessionSync.ts
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/apiClient";
import { ChatSession } from "@/types/mitra";

export const useSessionSync = (sessionId: string | null) => {
  const [session, setSession] = useState<ChatSession | null>(null);
  const [loading, setLoading] = useState<boolean>(false);

  const reloadAndSync = async () => {
    if (!sessionId) return;
    setLoading(true);
    try {
      // Calls dual-store simultaneous check endpoint
      const res = await apiFetch(`/ai/session/${sessionId}/reload`, {
        method: "GET",
      });
      if (res.ok) {
        const data: ChatSession = await res.json();
        setSession(data);
      }
    } catch (error) {
      console.error("Failed to sync session dual-store:", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    reloadAndSync();
  }, [sessionId]);

  return { session, setSession, loading, reloadAndSync };
};
```

---

#### Recipe D: Rich Markdown & Syntax-Highlighted Message Component
Renders GitHub Flavored Markdown, equations, tables, and code snippets with a 1-click copy button:

```tsx
// components/ChatMessageBubble.tsx
import React, { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Copy, Check, Sparkles } from "lucide-react";

interface Props {
  content: string;
  sender: "user" | "mitra";
  sources?: string[];
  isStreaming?: boolean;
}

export const ChatMessageBubble: React.FC<Props> = ({
  content,
  sender,
  sources,
  isStreaming,
}) => {
  const isUser = sender === "user";

  return (
    <div className={`flex w-full my-4 ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-3xl rounded-2xl p-5 shadow-sm ${
          isUser
            ? "bg-blue-600 text-white rounded-br-none"
            : "bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 text-gray-800 dark:text-gray-100 rounded-bl-none"
        }`}
      >
        {!isUser && (
          <div className="flex items-center gap-2 mb-2 text-xs font-semibold text-blue-600 dark:text-blue-400">
            <Sparkles className="w-4 h-4" />
            <span>Mitra • IIIT Bhagalpur Campus Guide</span>
          </div>
        )}

        <div className="prose dark:prose-invert max-w-none text-sm leading-relaxed">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              code({ node, inline, className, children, ...props }) {
                const [copied, setCopied] = useState(false);
                const codeString = String(children).replace(/\n$/, "");

                if (inline) {
                  return (
                    <code className="bg-gray-100 dark:bg-gray-800 px-1 py-0.5 rounded text-xs font-mono" {...props}>
                      {children}
                    </code>
                  );
                }

                return (
                  <div className="relative group my-3">
                    <pre className="bg-gray-950 text-gray-100 p-4 rounded-lg overflow-x-auto text-xs font-mono">
                      <code>{codeString}</code>
                    </pre>
                    <button
                      onClick={() => {
                        navigator.clipboard.writeText(codeString);
                        setCopied(true);
                        setTimeout(() => setCopied(false), 2000);
                      }}
                      className="absolute top-2 right-2 p-1.5 rounded bg-gray-800 text-gray-300 opacity-0 group-hover:opacity-100 transition"
                      title="Copy code"
                    >
                      {copied ? <Check className="w-3.5 h-3.5 text-green-400" /> : <Copy className="w-3.5 h-3.5" />}
                    </button>
                  </div>
                );
              },
              table({ children }) {
                return (
                  <div className="overflow-x-auto my-3">
                    <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700 text-xs border border-gray-200 dark:border-gray-800">
                      {children}
                    </table>
                  </div>
                );
              },
            }}
          >
            {content}
          </ReactMarkdown>

          {isStreaming && (
            <span className="inline-block w-2 h-4 ml-1 bg-blue-500 animate-pulse align-middle" />
          )}
        </div>

        {sources && sources.length > 0 && (
          <div className="mt-4 pt-3 border-t border-gray-100 dark:border-gray-800 flex flex-wrap gap-1.5 items-center">
            <span className="text-xs text-gray-400 font-medium">Grounded Sources:</span>
            {sources.map((src, i) => (
              <span
                key={i}
                className="text-[11px] px-2 py-0.5 rounded-full bg-blue-50 dark:bg-blue-950 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-900"
              >
                {src}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
```

---

### 5. Frontend Error Handling & Rate Limiting Best Practices

1. **Handling 429 Too Many Requests**:
   - The backend enforces a Sliding-Window Log rate limiter (e.g., 30 queries/minute for AI chat, 5/minute for login).
   - When a `429` status is received, extract the error message from `res.json()`, display a toast alert, and show a temporary cooldown countdown on the send button.
2. **Handling 403 Forbidden (Developer Routes)**:
   - Developer features like Knowledge Seeding and Vector Ingestion require developer authorization.
   - If the user's role is not `developer` or `admin`, hide the Developer Admin tab or prompt for the master key (`X-Developer-Key`).
3. **Empty Chat State & Quick Chips**:
   - Provide clickable starter prompt pills for first-time users:
     - `Tell me about B.Tech CSE & MnC programs at IIIT Bhagalpur`
     - `What is the highest placement package and top recruiters?`
     - `Where is the permanent 50-acre Sabour campus located?`
     - `When is the annual Enygma techno-cultural fest held?`

---

## 📬 Postman Collection Usage

A complete, pre-configured Postman Collection v2.1.0 is included in the project:
- **Root Path**: `IIIT_Bhagalpur_Mitra_AI_Postman_Collection.json`
- **Backend Path**: `Backend/postman_collection.json`

### Key Features of the Postman Collection:
1. **Auto-Token Capture**:
   - Running `/auth/login` or `/auth/verify-otp` automatically captures `access_token` and `refresh_token` and sets them into Collection Variables.
   - Subsequent requests to protected endpoints automatically use `Bearer {{access_token}}`.
2. **Pre-Configured Environments**:
   - `base_url`: `http://127.0.0.1:8000`
   - `dev_api_key`: `dev_secret_key_2026_xyz`
   - `session_id`: `session_iiitbh_demo_001`
   - `chat_session_id`: `session_iiitbh_demo_001`
3. **Organized in 8 Numbered Folders**: Exactly mirroring this document for instant navigation.

---

## ⚙️ Environment Configuration (`.env`)

Create a `.env` file inside the `Backend/` directory with the following variables:

```ini
# Application Core
ENVIRONMENT=development
PORT=8000
DEVELOPER_API_KEY=dev_secret_key_2026_xyz

# Authentication & JWT
JWT_SECRET=your_jwt_super_secret_key_2026_xyz
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=30

# MongoDB
MONGO_URI=mongodb://localhost:27017
MONGO_DB_NAME=iiitbh_mitra

# Redis (Checkpointer & Rate Limiter)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

# RabbitMQ (Message Broker)
RABBITMQ_HOST=localhost
RABBITMQ_PORT=5672
RABBITMQ_USER=guest
RABBITMQ_PASSWORD=guest
RABBITMQ_CHAT_QUEUE=chat_queue
EMAIL_QUEUE_NAME=email_queue

# Brevo Email Configuration (Optional - falls back to simulated logger)
BREVO_API_KEY=your_brevo_api_key_here
BREVO_SENDER_EMAIL=noreply@iiitbh.ac.in
BREVO_SENDER_NAME=IIIT Bhagalpur Mitra

# Pinecone Vector Database
PINECONE_API_KEY=your_pinecone_api_key_here
PINECONE_ENVIRONMENT=us-east-1
PINECONE_INDEX_NAME=iiit-bhagalpur

# LLM Providers (OpenRouter)
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=meta-llama/llama-3.3-70b-instruct
```

---

## 🚀 Running the Services

### Quick Launchers (1-Click Run Scripts)
From the root folder `A:\Projects\Minor_Project`:
- **Backend API Server**: Double-click `run_backend.bat` or run `.\run_backend.ps1`
- **Chat Consumer Worker**: Double-click `run_worker.bat` or run `.\run_worker.ps1`
- **Email Notification Worker**: Double-click `run_email_worker.bat` or run `.\run_email_worker.ps1`

---

### Manual Terminal Commands

#### 1. Start the FastAPI Gateway
```powershell
cd Backend
& .venv\Scripts\uvicorn.exe main:app --reload --host 127.0.0.1 --port 8000
```

#### 2. Start the Background RabbitMQ Chat Worker
```powershell
cd Backend
& .venv\Scripts\python.exe Chat/worker.py
```

#### 3. Start the Background RabbitMQ Email Worker
```powershell
cd Backend
& .venv\Scripts\python.exe email_service/worker.py
```

#### 4. Run FastMCP in Stdio Mode (for Claude Desktop / IDEs)
```powershell
cd Backend
& .venv\Scripts\python.exe MCP/runner.py
```

---

## 🏛️ Summary for AI Assistants & Developers

When using this codebase:
- **Chat sessions**: Dual-store check ensures zero missed messages; always call `/ai/session/{session_id}/reload` or `/chat/{chat_session_id}/reload` upon frontend session open.
- **RAG queries**: `ask_mitra` embeds query locally into 384-dim, retrieves top facts from Pinecone index `iiit-bhagalpur`, and guides the OpenRouter LLM using the `MITRA_SYSTEM_PROMPT`.
- **Developer tasks**: Always attach `X-Developer-Key` or a developer JWT to access `/database-seeder/*` and `/vector-db/*`.
- **Comments rule**: `Backend/main.py` must have **strictly zero comments** (`#` count: 0).
