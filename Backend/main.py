from contextlib import asynccontextmanager
import os
from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from AI.routes import ai_router
from Auth.routes import auth_router
from Chat.routes import chat_router
from Database_sedder.routes import database_seeder_router
from Embedding.routes import embedding_router
from MCP.routes import mcp_router
from MCP.server import get_mcp_http_app, get_mcp_sse_app
from middleware.auth_middleware import AuthMiddleware
from middleware.developer_middleware import require_developer
from middleware.rate_limiter import rate_limiter
from Vector_DB.routes import vector_db_router

mcp_http_app = get_mcp_http_app(path="/mcp")
mcp_sse_app = get_mcp_sse_app(path="/sse")


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp_http_app.lifespan(app):
        async with mcp_sse_app.lifespan(app):
            yield


app = FastAPI(
    title="Mitra — IIIT Bhagalpur AI & MCP API",
    description="Official AI Campus Guide API and Remote Model Context Protocol (MCP) Server for IIIT Bhagalpur.",
    version="1.0.0",
    lifespan=lifespan,
)

cors_origins_env = os.getenv(
    "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
)
cors_origins = [
    origin.strip() for origin in cors_origins_env.split(",") if origin.strip()
]

app.add_middleware(AuthMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

health_router = APIRouter()
developer_router = APIRouter(prefix="/developer", tags=["developer"])


@health_router.get("/")
def root_status():
    return {
        "status": "healthy",
        "service": "Mitra IIIT Bhagalpur AI & MCP Server",
        "mcp_http_endpoint": "/mcp",
        "mcp_sse_endpoint": "/mcp-sse/sse",
        "mcp_rest_bridge": "/mcp/ask",
        "openapi_schema": "/openapi.json",
        "docs": "/docs",
    }


@health_router.get("/health")
def health_check():
    return {"status": "healthy"}


@developer_router.get(
    "/status",
    dependencies=[
        Depends(require_developer),
        Depends(rate_limiter(max_requests=10, window_seconds=60, key_prefix="dev_api")),
    ],
)
def developer_status():
    return {
        "status": "active",
        "access": "developer_granted",
        "rate_limiting": "sliding_window_log_active",
    }


app.include_router(health_router)
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(developer_router)
app.include_router(embedding_router)
app.include_router(ai_router)
app.include_router(vector_db_router)
app.include_router(database_seeder_router)
app.include_router(mcp_router)

# Mount FastMCP remote transports after REST routers so /mcp/* REST routes remain intact
app.mount("/mcp-sse", mcp_sse_app)
app.mount("/", mcp_http_app)


