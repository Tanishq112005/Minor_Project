import os
import sys

# Ensure Backend root is in sys.path
backend_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_root not in sys.path:
    sys.path.insert(0, backend_root)

from MCP.server import mcp

if __name__ == "__main__":
    # Run the FastMCP server over standard I/O (stdio)
    # Compatible with Claude Desktop, Cursor, ChatGPT, and Gemini MCP clients
    mcp.run(transport="stdio")
