import os
import sys

# Ensure Backend root is in sys.path
backend_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_root not in sys.path:
    sys.path.insert(0, backend_root)

from MCP.server import mcp

if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "stdio").strip().lower()
    if "--http" in sys.argv:
        transport = "http"
    elif "--sse" in sys.argv:
        transport = "sse"

    if transport in ("http", "streamable-http"):
        port = int(os.getenv("PORT", "8000"))
        mcp.run(transport="http", host="0.0.0.0", port=port, path="/mcp")
    elif transport == "sse":
        port = int(os.getenv("PORT", "8000"))
        mcp.run(transport="sse", host="0.0.0.0", port=port, path="/sse")
    else:
        # Default: Run the FastMCP server over standard I/O (stdio) for local clients
        mcp.run(transport="stdio")
