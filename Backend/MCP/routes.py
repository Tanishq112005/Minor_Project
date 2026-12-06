import logging
import os
import sys
from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status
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
        ],
        "compatible_clients": [
            "Claude Desktop",
            "ChatGPT (Custom GPT / Actions)",
            "Google Gemini",
            "Cursor IDE",
            "Any standard MCP client",
        ],
        "connection_modes": {
            "streamable_http": "/mcp",
            "sse": "/mcp-sse/sse",
            "stdio": "python -m MCP.runner",
            "rest_bridge": "/mcp/ask",
            "chatgpt_actions_schema": "/mcp/actions-openapi.json",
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
        resource_topics_guide,
    )

    clean_uri = uri.strip().lower()
    if clean_uri in ("mitra://about", "about"):
        content = resource_about_mitra()
    elif clean_uri in ("mitra://topics", "topics"):
        content = resource_topics_guide()
    else:
        content = (
            f"# Unknown Resource: {uri}\n\nAvailable resources: `mitra://about`, `mitra://topics`."
        )

    return {
        "uri": uri,
        "content": content,
        "mime_type": "text/markdown",
    }


def _resolve_public_base_url(request: Request) -> str:
    """Resolve the public HTTPS/HTTP base URL behind proxies like Render."""
    forwarded_proto = request.headers.get("x-forwarded-proto")
    forwarded_host = request.headers.get("x-forwarded-host") or request.headers.get("host")
    if forwarded_host:
        proto = (forwarded_proto or request.url.scheme or "https").split(",")[0].strip()
        host = forwarded_host.split(",")[0].strip()
        return f"{proto}://{host}".rstrip("/")
    return str(request.base_url).rstrip("/")


@mcp_router.get("/actions-openapi.json")
def get_chatgpt_actions_openapi(request: Request):
    """Return a clean OpenAPI 3.1.0 schema containing only Mitra MCP tools for ChatGPT Custom GPT Actions."""
    base_url = _resolve_public_base_url(request)
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "Mitra — IIIT Bhagalpur Official Assistant",
            "version": "1.0.0",
            "description": (
                "Official knowledge API for IIIT Bhagalpur (admissions, B.Tech/M.Tech/PhD programs, "
                "Sabour campus, placements, fests, and clubs)."
            ),
        },
        "servers": [{"url": base_url}],
        "paths": {
            "/mcp/ask": {
                "post": {
                    "operationId": "askMitra",
                    "summary": "Ask Mitra any question about IIIT Bhagalpur",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["query"],
                                    "properties": {
                                        "query": {
                                            "type": "string",
                                            "description": "Question about IIIT Bhagalpur",
                                        },
                                        "user_name": {
                                            "type": "string",
                                            "default": "Student",
                                            "description": "Optional user name",
                                        },
                                    },
                                }
                            }
                        },
                    },
                    "responses": {
                        "200": {
                            "description": "Verified Markdown response from Mitra",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "status": {"type": "string"},
                                            "query": {"type": "string"},
                                            "response": {"type": "string"},
                                            "tool": {"type": "string"},
                                        },
                                    }
                                }
                            },
                        }
                    },
                }
            },
            "/mcp/resource": {
                "get": {
                    "operationId": "getMitraResource",
                    "summary": "Fetch IIIT Bhagalpur overview or topics guide",
                    "parameters": [
                        {
                            "name": "uri",
                            "in": "query",
                            "required": True,
                            "schema": {
                                "type": "string",
                                "enum": ["mitra://about", "mitra://topics"],
                            },
                            "description": "Resource URI (mitra://about or mitra://topics)",
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Markdown resource content",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "uri": {"type": "string"},
                                            "content": {"type": "string"},
                                            "mime_type": {"type": "string"},
                                        },
                                    }
                                }
                            },
                        }
                    },
                }
            },
        },
    }


@mcp_router.get("/config")
def get_client_config(request: Request):
    """Return ready-to-use remote MCP and local stdio configuration snippets."""
    base_url = _resolve_public_base_url(request)
    backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    return {
        "remote_mcp": {
            "streamable_http_url": f"{base_url}/mcp",
            "sse_url": f"{base_url}/mcp-sse/sse",
            "chatgpt_actions_openapi_url": f"{base_url}/mcp/actions-openapi.json",
            "cursor_or_mcp_client_config": {
                "mcpServers": {
                    "iiit_bhagalpur_mitra": {
                        "url": f"{base_url}/mcp",
                    }
                }
            },
        },
        "claude_desktop_config": {
            "mcpServers": {
                "iiit_bhagalpur_mitra": {
                    "command": sys.executable,
                    "args": ["-m", "MCP.runner"],
                    "cwd": backend_path,
                }
            }
        },
        "description": (
            "Use remote_mcp.streamable_http_url for remote MCP clients (Claude, Cursor, Gemini, ChatGPT MCP) "
            "or remote_mcp.chatgpt_actions_openapi_url for ChatGPT Custom GPT Actions."
        ),
    }
