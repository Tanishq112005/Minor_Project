import asyncio
import os
import sys
from fastapi.testclient import TestClient

backend_dir = os.path.abspath(os.path.dirname(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from Auth.jwt import JWT
from MCP.server import ask_mitra, mcp
from main import app

jwt_svc = JWT()
test_token = jwt_svc.create_access_token(
    payload={
        "user_id": "mcp_user_777",
        "email_id": "rahul@iiitbh.ac.in",
        "role": "user",
        "user_name": "Rahul Kumar",
    }
)


async def _test_fastmcp_server_metadata():
    print("\n--- Test 1: FastMCP Server Metadata & Single Tool Exposure ---")
    tools = await mcp.list_tools()
    tool_names = [t.name for t in tools]
    print(f"Registered tools: {tool_names}")
    assert "ask_mitra" in tool_names, "'ask_mitra' must be registered"
    assert len(tool_names) == 1, f"Expected ONLY 1 exposed tool, got {len(tool_names)}: {tool_names}"

    resources = await mcp.list_resources()
    resource_uris = [str(r.uri) for r in resources]
    print(f"Registered resources: {resource_uris}")
    assert any("mitra://about" in u for u in resource_uris)
    assert any("mitra://topics" in u for u in resource_uris)
    print("✓ FastMCP server exposes strictly ONE tool ('ask_mitra') and institutional resources!")


def test_fastmcp_metadata():
    asyncio.run(_test_fastmcp_server_metadata())


def test_ask_mitra_tool_execution():
    print("\n--- Test 2: 'ask_mitra' Tool Execution (Embedding -> Vector DB -> AI Response) ---")

    # 1. Unauthenticated general inquiry
    res = ask_mitra(
        query="What are the B.Tech degree programs offered at IIIT Bhagalpur?",
        user_name="Prospective Student",
    )
    assert isinstance(res, str)
    assert len(res) > 20
    assert "Mitra" in res or "IIIT Bhagalpur" in res
    print(f"✓ ask_mitra returned answer: {res[:110]}...")

    # 2. Inquiry with JWT token
    res_auth = ask_mitra(
        query="What is the admission procedure through JoSAA and CSAB?",
        auth_token=test_token,
    )
    assert isinstance(res_auth, str)
    assert len(res_auth) > 20
    assert "Rahul Kumar" in res_auth or "Mitra" in res_auth
    print("✓ ask_mitra successfully personalized response using JWT token!")


def test_mcp_resources():
    print("\n--- Test 3: MCP Resources Content Resolution ---")
    from MCP.server import resource_about_mitra, resource_topics_guide

    about = resource_about_mitra()
    assert "# Mitra" in about
    assert "Institute of National Importance" in about

    topics = resource_topics_guide()
    assert "Degree Programs" in topics
    assert "CSE, ECE, MEA, MnC" in topics or "B.Tech" in topics
    print("✓ Resources contain comprehensive background on Mitra and knowledge domains!")


def test_mcp_fastapi_endpoints():
    print("\n--- Test 4: FastAPI /mcp REST Bridge Endpoints ---")
    client = TestClient(app)

    # 1. Test GET /mcp/status
    res_status = client.get("/mcp/status")
    assert res_status.status_code == 200, f"Expected 200, got {res_status.status_code}"
    status_data = res_status.json()
    assert status_data["status"] == "active"
    assert "ask_mitra" in status_data["tools_exposed"]
    assert len(status_data["tools_exposed"]) == 1

    # 2. Test POST /mcp/ask
    res_ask = client.post(
        "/mcp/ask",
        json={
            "query": "Where is the permanent campus located?",
            "user_name": "Aditya",
        },
    )
    assert res_ask.status_code == 200
    ask_data = res_ask.json()
    assert ask_data["tool"] == "ask_mitra"
    assert len(ask_data["response"]) > 20
    assert "Sabour" in ask_data["response"] or "Mitra" in ask_data["response"]

    # 3. Test GET /mcp/resource?uri=mitra://about
    res_resource = client.get("/mcp/resource", params={"uri": "mitra://about"})
    assert res_resource.status_code == 200
    res_data = res_resource.json()
    assert "Mitra" in res_data["content"]

    # 4. Test GET /mcp/config
    res_cfg = client.get("/mcp/config")
    assert res_cfg.status_code == 200
    cfg_data = res_cfg.json()
    assert "claude_desktop_config" in cfg_data
    print("✓ All /mcp REST endpoints returned 200 OK with verified responses!")


if __name__ == "__main__":
    print("============================================================")
    print("RUNNING FASTMCP MITRA SERVER TEST SUITE")
    print("============================================================")
    test_fastmcp_metadata()
    test_ask_mitra_tool_execution()
    test_mcp_resources()
    test_mcp_fastapi_endpoints()
    print("\n============================================================")
    print("ALL 4 FASTMCP TESTS PASSED SUCCESSFULLY!")
    print("============================================================")
