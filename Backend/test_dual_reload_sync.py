import os
import sys
from datetime import datetime, timezone
from fastapi.testclient import TestClient

backend_dir = os.path.abspath(os.path.dirname(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from AI.checkpointer import checkpointer
from Chat.controller import chat_controller
from Chat.repostories import chat_repository
from main import app


def test_scenario_a_mongo_to_redis_restore():
    print("\n--- Test 1: Scenario A - MongoDB has history, Redis is cold ---")
    session_id = "test_reload_scenario_a"
    user_id = "user_a"

    # Reset any previous state
    checkpointer.delete_thread(session_id)
    chat_repository.delete_chat(session_id, user_id)

    # 1. Manually populate MongoDB only
    msg = {
        "human_message": "Tell me about the permanent campus.",
        "ai_response": "The permanent campus is at Sabour, Bhagalpur.",
        "time_asked": datetime.now(timezone.utc),
    }
    chat_repository.create_chat(
        user_id=user_id,
        title="Sabour Campus Inquiry",
        initial_messages=[msg],
        chat_session_id=session_id,
    )

    # Ensure Redis checkpointer is initially empty for this thread
    redis_before = checkpointer.get_thread_checkpoint_messages(session_id)
    assert len(redis_before) == 0, "Redis should be initially empty"

    # 2. Reload and sync
    res = chat_controller.reload_and_sync_chat(session_id, user_id)
    assert len(res.messages) == 1
    assert "Sabour" in res.messages[0].ai_response

    # 3. Verify Redis has now been restored with the MongoDB history
    redis_after = checkpointer.get_thread_checkpoint_messages(session_id)
    assert len(redis_after) == 1, f"Expected 1 turn in Redis, got {len(redis_after)}"
    assert "Sabour" in redis_after[0]["ai_response"]
    print("✓ Scenario A passed: MongoDB history restored to Redis on reload!")


def test_scenario_b_redis_to_mongo_sync():
    print("\n--- Test 2: Scenario B - Redis has new turn, MongoDB is missing it ---")
    session_id = "test_reload_scenario_b"
    user_id = "user_b"

    # Reset any previous state
    checkpointer.delete_thread(session_id)
    chat_repository.delete_chat(session_id, user_id)

    # 1. Populate Redis only
    redis_turn = [{
        "human_message": "What is the B.Tech cutoff?",
        "ai_response": "Cutoffs are determined via JoSAA and CSAB rounds.",
        "time_asked": datetime.now(timezone.utc),
    }]
    checkpointer.sync_thread_messages(
        thread_id=session_id,
        user_name=user_id,
        messages=redis_turn,
    )

    # Verify MongoDB does not have this session yet
    mongo_before = chat_repository.get_chat_by_id(session_id, user_id)
    assert mongo_before is None, "MongoDB should not have this session yet"

    # 2. Reload and sync
    res = chat_controller.reload_and_sync_chat(session_id, user_id)
    assert len(res.messages) == 1
    assert "Cutoffs" in res.messages[0].ai_response

    # 3. Verify MongoDB has now received and saved the turn from Redis
    mongo_after = chat_repository.get_chat_by_id(session_id, user_id)
    assert mongo_after is not None, "MongoDB document should be created"
    assert len(mongo_after["messages"]) == 1
    assert "Cutoffs" in mongo_after["messages"][0]["ai_response"]
    print("✓ Scenario B passed: Redis checkpointer turns synced to MongoDB on reload!")


def test_scenario_c_simultaneous_merge():
    print("\n--- Test 3: Scenario C - Simultaneous Divergence Merged ---")
    session_id = "test_reload_scenario_c"
    user_id = "user_c"

    # Reset any previous state
    checkpointer.delete_thread(session_id)
    chat_repository.delete_chat(session_id, user_id)

    # 1. Put Turn 1 into MongoDB
    turn1 = {
        "human_message": "When was IIIT Bhagalpur founded?",
        "ai_response": "IIIT Bhagalpur was established in 2017.",
        "time_asked": datetime.now(timezone.utc),
    }
    chat_repository.create_chat(
        user_id=user_id,
        title="Foundation",
        initial_messages=[turn1],
        chat_session_id=session_id,
    )

    # 2. Put Turn 2 into Redis
    turn2 = [{
        "human_message": "What are the branches?",
        "ai_response": "CSE, ECE, MEA, and DSAI.",
        "time_asked": datetime.now(timezone.utc),
    }]
    checkpointer.sync_thread_messages(
        thread_id=session_id,
        user_name=user_id,
        messages=turn2,
    )

    # 3. Execute reload and sync
    res = chat_controller.reload_and_sync_chat(session_id, user_id)

    # Both Turn 1 and Turn 2 must be present in response
    assert len(res.messages) == 2, f"Expected 2 merged messages, got {len(res.messages)}"
    assert any("2017" in m.ai_response for m in res.messages)
    assert any("CSE, ECE" in m.ai_response for m in res.messages)

    # 4. Check that MongoDB now contains BOTH turns
    mongo_doc = chat_repository.get_chat_by_id(session_id, user_id)
    assert len(mongo_doc["messages"]) == 2

    # 5. Check that Redis checkpointer now contains BOTH turns
    redis_turns = checkpointer.get_thread_checkpoint_messages(session_id)
    assert len(redis_turns) == 2
    print("✓ Scenario C passed: Both MongoDB and Redis simultaneously merged and synchronized!")


def test_scenario_d_api_reload_endpoints():
    print("\n--- Test 4: Scenario D - API Reload Endpoints ---")
    client = TestClient(app)
    session_id = "test_reload_api_endpoint"
    user_id = "anonymous_student"

    # 1. Put turn in Redis
    checkpointer.sync_thread_messages(
        thread_id=session_id,
        user_name=user_id,
        messages=[{
            "human_message": "Tell me about Enygma fest.",
            "ai_response": "Enygma is the annual techno-cultural fest of IIIT Bhagalpur.",
        }],
    )

    # 2. Call GET /ai/session/{session_id}/reload
    get_res = client.get(f"/ai/session/{session_id}/reload")
    assert get_res.status_code == 200, f"GET returned {get_res.status_code}: {get_res.text}"
    get_data = get_res.json()
    assert get_data["chat_session_id"] == session_id
    assert len(get_data["messages"]) == 1
    assert "Enygma" in get_data["messages"][0]["ai_response"]

    # 3. Call POST /ai/session/{session_id}/reload
    post_res = client.post(f"/ai/session/{session_id}/reload")
    assert post_res.status_code == 200
    post_data = post_res.json()
    assert post_data["chat_session_id"] == session_id
    assert len(post_data["messages"]) == 1

    # 4. Verify MongoDB received it
    doc = chat_repository.get_chat_by_id(session_id, user_id)
    assert doc is not None
    assert len(doc["messages"]) == 1
    print("✓ Scenario D passed: /ai/session/.../reload endpoints return synchronized results!")


if __name__ == "__main__":
    print("============================================================")
    print("RUNNING DUAL MONGODB + REDIS SIMULTANEOUS RELOAD TEST SUITE")
    print("============================================================")
    test_scenario_a_mongo_to_redis_restore()
    test_scenario_b_redis_to_mongo_sync()
    test_scenario_c_simultaneous_merge()
    test_scenario_d_api_reload_endpoints()
    print("\n============================================================")
    print("ALL 4 DUAL-RELOAD SYNC TESTS PASSED SUCCESSFULLY!")
    print("============================================================")
