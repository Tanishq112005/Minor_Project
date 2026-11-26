import asyncio
import os
import sys
from datetime import datetime, timezone
from fastapi.testclient import TestClient

# Ensure Backend directory is on sys.path
backend_dir = os.path.abspath(os.path.dirname(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from AI.checkpointer import RedisCheckpointSaver, checkpointer
from AI.agent import run_agent, run_agent_stream
from Chat.chat_producer import chat_producer, ChatProducer
from Chat.chat_consumer import chat_consumer, ChatConsumer
from Chat.repostories import chat_repository
from main import app


def test_redis_checkpointer():
    print("\n--- Test 1: Redis Checkpointer ---")
    saver = RedisCheckpointSaver(key_prefix="test:checkpoint")
    config = {"configurable": {"thread_id": "test_session_101", "checkpoint_ns": ""}}
    checkpoint = {
        "v": 1,
        "id": "cp_001",
        "ts": "2026-11-27T00:00:00Z",
        "channel_values": {"messages": ["hello"], "user_name": "TestStudent"},
        "channel_versions": {"messages": 1},
        "versions_seen": {},
    }
    metadata = {"step": 1, "source": "test"}
    new_versions = {"messages": 1}

    res_config = saver.put(config, checkpoint, metadata, new_versions)
    assert res_config is not None, "Saver put returned None"

    read_tuple = saver.get_tuple(config)
    assert read_tuple is not None, "Failed to retrieve checkpoint tuple"
    assert read_tuple.checkpoint["id"] == "cp_001"
    print("✓ Redis checkpointer put and get_tuple passed!")


def test_chat_producer_and_consumer_direct():
    print("\n--- Test 2: Chat Producer and Consumer Direct Pipeline ---")
    session_id = "test_sess_direct_001"
    user_id = "user_test_99"

    # 1. Publish chat turn
    success = chat_producer.send_chat_turn(
        chat_session_id=session_id,
        user_id=user_id,
        human_message="Tell me about IIIT Bhagalpur campus.",
        ai_response="IIIT Bhagalpur has a 50-acre permanent campus at Sabour along the banks of River Ganga.",
        metadata={"sources": ["Campus & Location"], "model": "google/gemini-2.0-flash-exp:free"},
    )
    assert success, "chat_producer.send_chat_turn failed"

    # 2. Drain from queue through consumer
    drained = chat_consumer.drain_fallback_queue()
    assert drained >= 1, f"Expected at least 1 message drained, got {drained}"

    # 3. Verify chat stored in MongoDB Chat collection via ChatRepository
    chat_doc = chat_repository.get_chat_by_id(session_id, user_id=user_id)
    assert chat_doc is not None, "Chat document not found in repository"
    assert chat_doc["chat_session_id"] == session_id
    assert chat_doc["user_id"] == user_id
    assert len(chat_doc["messages"]) == 1
    assert "Sabour" in chat_doc["messages"][0]["ai_response"]

    # 4. Append second turn to same session
    chat_producer.send_chat_turn(
        chat_session_id=session_id,
        user_id=user_id,
        human_message="What B.Tech programs are offered?",
        ai_response="IIIT Bhagalpur offers B.Tech in CSE, ECE, MEA, and DSAI.",
    )
    chat_consumer.drain_fallback_queue()

    updated_doc = chat_repository.get_chat_by_id(session_id, user_id=user_id)
    assert len(updated_doc["messages"]) == 2
    assert "CSE, ECE" in updated_doc["messages"][1]["ai_response"]
    print("✓ Chat Producer and Consumer direct persistence passed with multi-turn chat!")


def test_ai_agent_with_chat_persistence():
    print("\n--- Test 3: AI Agent Integration with Queue Persistence ---")
    session_id = "ai_agent_test_sess_002"
    user_id = "student_rahul"

    # 1. Execute run_agent
    result = run_agent(
        message="What is the admission process for IIIT Bhagalpur?",
        session_id=session_id,
        user_name="Rahul",
        user_id=user_id,
    )
    assert result["session_id"] == session_id
    assert "Mitra" in result["response"] or "IIIT Bhagalpur" in result["response"]

    # 2. Drain consumer queue to persist
    chat_consumer.drain_fallback_queue()

    # 3. Verify saved in repository
    chat_doc = chat_repository.get_chat_by_id(session_id, user_id=user_id)
    assert chat_doc is not None, "Chat document not persisted after run_agent"
    assert len(chat_doc["messages"]) >= 1
    assert "admission" in chat_doc["messages"][0]["human_message"].lower()
    print("✓ AI Agent synchronous invocation auto-persisted to chat repository!")


async def _run_stream_test():
    session_id = "ai_stream_test_sess_003"
    user_id = "student_sneha"

    chunks = []
    async for event in run_agent_stream(
        message="Tell me about the annual fests at IIIT Bhagalpur",
        session_id=session_id,
        user_name="Sneha",
        user_id=user_id,
    ):
        chunks.append(event)

    assert len(chunks) > 0, "No chunks received from stream"
    assert any("start" in c for c in chunks)
    assert any("[DONE]" in c for c in chunks)

    # Drain consumer queue
    chat_consumer.drain_fallback_queue()

    chat_doc = chat_repository.get_chat_by_id(session_id, user_id=user_id)
    assert chat_doc is not None, "Chat document not persisted after run_agent_stream"
    assert len(chat_doc["messages"]) >= 1
    print("✓ AI Agent streaming invocation auto-persisted to chat repository!")


def test_ai_stream_persistence():
    print("\n--- Test 4: AI Stream Integration with Queue Persistence ---")
    asyncio.run(_run_stream_test())


def test_fastapi_endpoints():
    print("\n--- Test 5: FastAPI /ai/chat and /ai/chat/stream Endpoints ---")
    client = TestClient(app)

    # 1. Test POST /ai/chat
    chat_payload = {
        "message": "Who is the Director of IIIT Bhagalpur?",
        "session_id": "api_test_sess_004",
        "user_name": "Priya",
        "user_id": "user_priya_01",
    }
    res = client.post("/ai/chat", json=chat_payload)
    assert res.status_code == 200, f"POST /ai/chat returned {res.status_code}: {res.text}"
    data = res.json()
    assert data["session_id"] == "api_test_sess_004"
    assert "response" in data

    # 2. Test POST /ai/chat/stream
    stream_res = client.post("/ai/chat/stream", json={
        "message": "What is the placement record?",
        "session_id": "api_stream_sess_005",
        "user_name": "Aman",
        "user_id": "user_aman_02",
    })
    assert stream_res.status_code == 200
    assert "text/event-stream" in stream_res.headers["content-type"]
    assert "data: " in stream_res.text

    # Drain queue and check persistence
    chat_consumer.drain_fallback_queue()
    doc1 = chat_repository.get_chat_by_id("api_test_sess_004", user_id="user_priya_01")
    assert doc1 is not None, "Doc 1 not persisted via API endpoint"

    doc2 = chat_repository.get_chat_by_id("api_stream_sess_005", user_id="user_aman_02")
    assert doc2 is not None, "Doc 2 not persisted via API stream endpoint"
    print("✓ FastAPI endpoints with chat persistence passed!")


if __name__ == "__main__":
    print("============================================================")
    print("RUNNING CHAT QUEUE PERSISTENCE & AI CHECKPOINTER TEST SUITE")
    print("============================================================")
    test_redis_checkpointer()
    test_chat_producer_and_consumer_direct()
    test_ai_agent_with_chat_persistence()
    test_ai_stream_persistence()
    test_fastapi_endpoints()
    print("\n============================================================")
    print("ALL TESTS PASSED SUCCESSFULLY! (5/5)")
    print("============================================================")
