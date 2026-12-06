import os
from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from AI.routes import ai_router
from Auth.routes import auth_router
from Chat.routes import chat_router
from Database_sedder.routes import database_seeder_router
from Embedding.routes import embedding_router
from MCP.routes import mcp_router
from middleware.auth_middleware import AuthMiddleware
from middleware.developer_middleware import require_developer
from middleware.rate_limiter import rate_limiter
from Vector_DB.routes import vector_db_router

app = FastAPI()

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


