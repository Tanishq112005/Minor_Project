import logging
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field

from MCP.server import ask_mitra, mcp
from middleware.rate_limiter import rate_limiter

logger = logging.getLogger(__name__)

mcp_router = APIRouter(prefix="/mcp", tags=["mcp"])


class AskMitraRequest(BaseModel):
    """Payload to query Mitra through the MCP tool bridge."""

    query: str = Field(..., min_length=1, description="Question about IIIT Bhagalpur")
    user_name: Optional[str] = Field(
        default="Student", description="User's name for personalized response"
    )
    auth_token: Optional[str] = Field(
        default=None, description="Optional JWT bearer token for authenticated user"
    )


class AskMitraResponse(BaseModel):
    """Response returned from Mitra MCP tool."""

    status: str = "success"
    query: str
    response: str
    tool: str = "ask_mitra"


@mcp_router.get(
    "/status",
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=60, window_seconds=60, key_prefix="mcp_status"))
    ],
)
def get_mcp_status():
    """Return status and configuration instructions for connecting Claude, ChatGPT, and Gemini."""
    return {
        "status": "active",
        "server_name": mcp.name,
        "protocol": "Model Context Protocol (MCP)",
        "framework": "FastMCP",
        "tools_exposed": ["ask_mitra"],
        "resources": [
            "mitra://about",
            "mitra://topics",
            "mitra://auth",
        ],
        "compatible_clients": [
            "Claude Desktop",
            "ChatGPT (Custom GPT / Actions)",
            "Google Gemini",
            "Cursor IDE",
            "Any standard MCP client",
        ],
        "connection_modes": {
            "stdio": "python -m MCP.runner",
            "rest_bridge": "/mcp/ask",
        },
    }


@mcp_router.post(
    "/ask",
    response_model=AskMitraResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=40, window_seconds=60, key_prefix="mcp_ask"))
    ],
)
def query_mitra_tool(payload: AskMitraRequest):
    """REST endpoint to invoke the 'ask_mitra' tool directly from external AI agents."""
    answer = ask_mitra(
        query=payload.query,
        user_name=payload.user_name or "Student",
        auth_token=payload.auth_token,
    )
    return AskMitraResponse(
        status="success",
        query=payload.query,
        response=answer,
        tool="ask_mitra",
    )


@mcp_router.get(
    "/resource",
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(rate_limiter(max_requests=40, window_seconds=60, key_prefix="mcp_res"))
    ],
)
def get_resource(
    uri: str = Query(..., description="URI of the resource, e.g. mitra://about or mitra://topics"),
):
    """Fetch content of an MCP resource by URI."""
    from MCP.server import (
        resource_about_mitra,
        resource_auth_instructions,
        resource_topics_guide,
    )

    clean_uri = uri.strip().lower()
    if clean_uri in ("mitra://about", "about"):
        content = resource_about_mitra()
    elif clean_uri in ("mitra://topics", "topics"):
        content = resource_topics_guide()
    elif clean_uri in ("mitra://auth", "auth"):
        content = resource_auth_instructions()
    else:
        content = (
            f"# Unknown Resource: {uri}\n\nAvailable resources: `mitra://about`, `mitra://topics`, `mitra://auth`."
        )

    return {
        "uri": uri,
        "content": content,
        "mime_type": "text/markdown",
    }


@mcp_router.get("/config")
def get_client_config():
    """Return ready-to-use configuration snippet for Claude Desktop or Cursor."""
    import os

    python_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", ".venv", "Scripts", "python.exe")
    )
    backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    return {
        "claude_desktop_config": {
            "mcpServers": {
                "iiit_bhagalpur_mitra": {
                    "command": python_path,
                    "args": ["-m", "MCP.runner"],
                    "cwd": backend_path,
                }
            }
        },
        "description": "Add this snippet to %APPDATA%/Claude/claude_desktop_config.json to attach Mitra with Claude.",
    }
