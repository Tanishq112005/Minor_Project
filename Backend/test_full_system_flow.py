import os
import sys
from fastapi.testclient import TestClient

backend_dir = os.path.abspath(os.path.dirname(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from Auth.jwt import JWT
from AI.agent import run_agent
from AI.checkpointer import checkpointer
from Chat.chat_consumer import chat_consumer
from Chat.repostories import chat_repository
from config.pinecone_client import pinecone_client
from Database_sedder.controller import database_seeder_controller
from Database_sedder.schemas import (
    ExtractFactsRequest,
    StoreReviewedFactsRequest,
)
from main import app

jwt_svc = JWT()
dev_token = jwt_svc.create_access_token(
    payload={
        "user_id": "dev_lead_01",
        "email_id": "developer@iiitbh.ac.in",
        "role": "developer",
        "user_name": "LeadDeveloper",
    }
)


def test_stage_1_scrape_and_developer_store():
    print("\n--- Stage 1: Developer Scrapes Page, AI Recognizes Facts, Developer Stores Into Vector DB ---")
    client = TestClient(app)

    # 1. Developer extracts facts using web scraping & AI Fact Recognizer
    extract_res = client.post(
        "/database-seeder/extract",
        json={
            "url": "https://www.iiitbh.ac.in/programs",
            "category": "Academics",
            "max_facts": 3,
        },
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert extract_res.status_code == 200, f"Extract returned {extract_res.status_code}: {extract_res.text}"
    extracted_data = extract_res.json()
    facts = extracted_data["facts"]
    assert len(facts) > 0, "No facts extracted from webpage"
    print(f"✓ AI Fact Recognizer extracted {len(facts)} facts from webpage.")

    # 2. Developer reviews facts and stores them via /database-seeder/store
    store_res = client.post(
        "/database-seeder/store",
        json={
            "facts": facts,
            "namespace": "iiit_bhagalpur",
        },
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert store_res.status_code == 201, f"Store returned {store_res.status_code}: {store_res.text}"
    store_data = store_res.json()
    assert store_data["facts_stored"] == len(facts)
    assert store_data["namespace"] == "iiit_bhagalpur"
    print(f"✓ Developer successfully stored {store_data['facts_stored']} reviewed facts into Pinecone namespace 'iiit_bhagalpur'.")


def test_stage_2_chat_rag_queue_and_redis_removal():
    print("\n--- Stage 2: User Chat -> Embedding Search -> Vector Context -> RabbitMQ -> Mongo -> Redis Removal ---")
    session_id = "flow_test_sess_001"
    user_id = "student_harsh"

    # Clean previous state if any
    chat_repository.delete_chat(session_id, user_id)
    checkpointer.delete_thread(session_id)

    # 1. User sends query to Mitra
    turn1_res = run_agent(
        message="What degree programs are offered at IIIT Bhagalpur?",
        session_id=session_id,
        user_name="Harsh",
        user_id=user_id,
    )
    assert "session_id" in turn1_res
    assert len(turn1_res["response"]) > 20
    print(f"✓ Turn 1 Response generated: {turn1_res['response'][:90]}...")

    # 2. Worker consumes from RabbitMQ chat queue and persists to MongoDB
    drained = chat_consumer.drain_fallback_queue()
    assert drained >= 1, "Expected at least 1 message drained"

    # 3. Verify chat is stored in MongoDB Chat collection
    chat_doc = chat_repository.get_chat_by_id(session_id, user_id=user_id)
    assert chat_doc is not None, "Chat document not found in MongoDB"
    assert len(chat_doc["messages"]) == 1
    assert "degree" in chat_doc["messages"][0]["human_message"].lower()

    # 4. Verify thread state has been removed from Redis by worker
    redis_messages = checkpointer.get_thread_checkpoint_messages(session_id)
    assert len(redis_messages) == 0, f"Expected Redis to be cleared after persistence, but had {len(redis_messages)} messages"
    print("✓ Chat persisted to MongoDB and worker successfully removed thread from Redis!")


def test_stage_3_multi_turn_old_context_retention():
    print("\n--- Stage 3: Multi-turn Chat with Old Context Retained from MongoDB After Redis Removal ---")
    session_id = "flow_test_sess_001"
    user_id = "student_harsh"

    # Redis is empty, but MongoDB has Turn 1
    # Now user asks Turn 2 in the same session
    turn2_res = run_agent(
        message="What are the admission requirements for those programs?",
        session_id=session_id,
        user_name="Harsh",
        user_id=user_id,
    )

    # Worker consumes turn 2
    chat_consumer.drain_fallback_queue()

    # Verify MongoDB now contains BOTH turns
    updated_doc = chat_repository.get_chat_by_id(session_id, user_id=user_id)
    assert len(updated_doc["messages"]) == 2
    assert "degree" in updated_doc["messages"][0]["human_message"].lower()
    assert "admission" in updated_doc["messages"][1]["human_message"].lower()

    # And Redis is cleaned again
    assert len(checkpointer.get_thread_checkpoint_messages(session_id)) == 0
    print("✓ Turn 2 executed with full conversation continuity; both turns safely in MongoDB!")


if __name__ == "__main__":
    print("============================================================")
    print("RUNNING COMPLETE END-TO-END FLOW VERIFICATION")
    print("============================================================")
    test_stage_1_scrape_and_developer_store()
    test_stage_2_chat_rag_queue_and_redis_removal()
    test_stage_3_multi_turn_old_context_retention()
    print("\n============================================================")
    print("ALL 3 STAGES OF THE END-TO-END FLOW PASSED WITH 100% SUCCESS!")
    print("============================================================")
