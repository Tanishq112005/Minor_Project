import asyncio
import json
import os
import sys
from pathlib import Path

# Add Backend to sys.path
backend_path = Path(__file__).resolve().parent
sys.path.insert(0, str(backend_path))

from AI.agent import run_agent, run_agent_stream, seed_iiit_bhagalpur_knowledge
from AI.checkpointer import checkpointer
from AI.state import AIChatRequest
from fastapi.testclient import TestClient
from main import app


def test_agent_sync():
    print("=== 1. Testing IIIT Bhagalpur Knowledge Seeding ===")
    count = seed_iiit_bhagalpur_knowledge(force=True)
    print(f"Indexed facts count: {count}")
    assert count >= 8, f"Expected at least 8 facts, got {count}"

    print("\n=== 2. Testing Synchronous AI Agent Invocation ===")
    query = "Tell me about the B.Tech branches and admissions in IIIT Bhagalpur"
    res = run_agent(message=query, session_id="session_test_01", user_name="Aarav")
    print(f"Query: '{query}'")
    print(f"Session ID: {res['session_id']}")
    print(f"User addressed: {res['user_name']}")
    print(f"Sources retrieved: {res.get('sources')}")
    print(f"\nResponse excerpt:\n{res['response'][:350]}...\n")

    assert "IIIT Bhagalpur" in res["response"] or "Mitra" in res["response"]
    assert len(res["response"]) > 100


async def test_agent_streaming():
    print("=== 3. Testing Real-Time SSE Token Streaming ===")
    query = "Where is the permanent campus of IIIT Bhagalpur located and what is special about it?"
    stream_gen = run_agent_stream(message=query, session_id="stream_test_02", user_name="Priya")

    events = []
    text_chunks = []
    async for packet in stream_gen:
        events.append(packet)
        assert packet.startswith("data: "), f"Invalid SSE format: {packet}"
        raw_data = packet[6:].strip()
        if raw_data == "[DONE]":
            break
        try:
            parsed = json.loads(raw_data)
            if parsed.get("type") == "chunk":
                text_chunks.append(parsed.get("content", ""))
        except Exception:
            pass

    full_streamed = "".join(text_chunks)
    print(f"Streamed {len(events)} SSE packets.")
    print(f"Full streamed text length: {len(full_streamed)} chars")
    print(f"Stream sample: {full_streamed[:250]}...")
    assert len(full_streamed) > 50
    assert "Sabour" in full_streamed or "Ganga" in full_streamed or "Bhagalpur" in full_streamed


def test_fastapi_endpoints():
    print("\n=== 4. Testing FastAPI AI HTTP & SSE Endpoints ===")
    client = TestClient(app)

    # 1. Sync chat
    res = client.post(
        "/ai/chat",
        json={"message": "What is the highest package in placements?", "user_name": "Rohan"},
    )
    print("/ai/chat status:", res.status_code)
    assert res.status_code == 200
    data = res.json()
    assert "response" in data
    assert "session_id" in data
    print(f"Sync response excerpt: {data['response'][:150]}...")

    # 2. SSE Stream via POST
    stream_res = client.post(
        "/ai/chat/stream",
        json={"message": "What fests take place at IIIT Bhagalpur?", "user_name": "Sneha"},
    )
    print("/ai/chat/stream (POST) status:", stream_res.status_code)
    assert stream_res.status_code == 200
    assert "text/event-stream" in stream_res.headers.get("content-type", "")
    lines = [line for line in stream_res.text.split("\n") if line.startswith("data: ")]
    print(f"POST SSE stream lines: {len(lines)}")
    assert len(lines) >= 3

    # 3. SSE Stream via GET (native browser EventSource support)
    get_res = client.get("/ai/chat/stream?message=Tell+me+about+Enygma+fest&user_name=Kabir")
    print("/ai/chat/stream (GET) status:", get_res.status_code)
    assert get_res.status_code == 200
    assert "text/event-stream" in get_res.headers.get("content-type", "")

    # 4. Seed Knowledge endpoint
    seed_res = client.post("/ai/seed-knowledge?force=true")
    print("/ai/seed-knowledge status:", seed_res.status_code, seed_res.json())
    assert seed_res.status_code == 200
    assert seed_res.json()["status"] == "success"

    print("\n=== ALL AI AGENT & SSE STREAMING TESTS PASSED! ===")


if __name__ == "__main__":
    test_agent_sync()
    asyncio.run(test_agent_streaming())
    test_fastapi_endpoints()
