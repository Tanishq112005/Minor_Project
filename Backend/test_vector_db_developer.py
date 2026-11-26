import os
import sys
from pathlib import Path

# Add Backend to sys.path
backend_path = Path(__file__).resolve().parent
sys.path.insert(0, str(backend_path))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
DEV_KEY = os.getenv("DEVELOPER_API_KEY", "dev_secret_key_2026_xyz")
HEADERS = {"X-Developer-Key": DEV_KEY}


def main():
    print("=== 1. Testing Developer Security & Authorization ===")
    # Without credentials -> MUST be 403 Forbidden
    res_unauthorized = client.get("/vector-db/stats")
    print(f"GET /vector-db/stats (No Key): {res_unauthorized.status_code}")
    assert res_unauthorized.status_code == 403, f"Expected 403, got {res_unauthorized.status_code}"

    res_invalid = client.post(
        "/vector-db/inject",
        json={"text": "Unauthorized test document"},
        headers={"X-Developer-Key": "wrong_key_123"},
    )
    print(f"POST /vector-db/inject (Wrong Key): {res_invalid.status_code}")
    assert res_invalid.status_code == 403

    # With valid developer credentials -> MUST succeed
    res_authorized = client.get("/vector-db/stats", headers=HEADERS)
    print(f"GET /vector-db/stats (Valid Key): {res_authorized.status_code}")
    assert res_authorized.status_code == 200
    stats = res_authorized.json()
    print(f"Current Vector DB Stats: dimension={stats.get('dimension')}, count={stats.get('total_vector_count')}")

    print("\n=== 2. Testing Single Document Injection ===")
    doc_single = {
        "text": "IIIT Bhagalpur offers specialized robotics and autonomous vehicles research facilities.",
        "id": "doc_robotics_01",
        "namespace": "developer_test_ns",
        "metadata": {"department": "Mechatronics", "topic": "Robotics"},
    }
    res_inject_single = client.post("/vector-db/inject", json=doc_single, headers=HEADERS)
    print(f"POST /vector-db/inject: {res_inject_single.status_code}")
    assert res_inject_single.status_code == 201
    single_data = res_inject_single.json()
    print(f"Injected ID: {single_data.get('ids')}, Status: {single_data.get('status')}")
    assert single_data["count"] == 1
    assert "doc_robotics_01" in single_data["ids"]

    print("\n=== 3. Testing Batch Document Injection ===")
    batch_docs = {
        "namespace": "developer_test_ns",
        "documents": [
            {
                "text": "Computer Science department at IIIT Bhagalpur focuses on distributed systems and cryptography.",
                "id": "doc_cse_01",
                "metadata": {"department": "CSE", "faculty": "Dr. Kumar"},
            },
            {
                "text": "Electronics lab houses modern VLSI cadence software and FPGA development kits.",
                "id": "doc_ece_01",
                "metadata": {"department": "ECE", "lab": "VLSI Lab"},
            },
            {
                "text": "Data Science curriculum covers large language models and neural generative AI.",
                "id": "doc_dsai_01",
                "metadata": {"department": "DSAI", "focus": "Generative AI"},
            },
        ],
    }
    res_inject_batch = client.post("/vector-db/inject/batch", json=batch_docs, headers=HEADERS)
    print(f"POST /vector-db/inject/batch: {res_inject_batch.status_code}")
    assert res_inject_batch.status_code == 201
    batch_data = res_inject_batch.json()
    print(f"Batch Injected Count: {batch_data.get('count')}, IDs: {batch_data.get('ids')}")
    assert batch_data["count"] == 3

    print("\n=== 4. Testing Semantic Search on Injected Vectors ===")
    search_query = {
        "query": "Where can students design microchips and hardware circuits with FPGA?",
        "top_k": 3,
        "namespace": "developer_test_ns",
    }
    res_search = client.post("/vector-db/search", json=search_query, headers=HEADERS)
    print(f"POST /vector-db/search: {res_search.status_code}")
    assert res_search.status_code == 200
    search_data = res_search.json()
    matches = search_data.get("matches", [])
    print(f"Matches count: {len(matches)}")
    for i, m in enumerate(matches):
        print(f"  {i+1}. ID: {m['id']} (Score: {m['score']:.4f}) | Text: '{m.get('text')}'")
    assert len(matches) > 0
    assert matches[0]["id"] == "doc_ece_01", f"Expected 'doc_ece_01' as top match, got {matches[0]['id']}"

    print("\n=== 5. Testing Institutional Knowledge Injection ===")
    res_knowledge = client.post(
        "/vector-db/inject/knowledge",
        json={"namespace": "iiit_bhagalpur", "force": True},
        headers=HEADERS,
    )
    print(f"POST /vector-db/inject/knowledge: {res_knowledge.status_code}")
    assert res_knowledge.status_code == 201
    know_data = res_knowledge.json()
    print(f"Knowledge documents indexed: {know_data.get('count')}")
    assert know_data["count"] >= 8

    print("\n=== 6. Testing Vector Deletion Endpoint ===")
    delete_req = {
        "ids": ["doc_robotics_01"],
        "namespace": "developer_test_ns",
        "delete_all": False,
    }
    res_del = client.request("DELETE", "/vector-db/delete", json=delete_req, headers=HEADERS)
    print(f"DELETE /vector-db/delete: {res_del.status_code}")
    assert res_del.status_code == 200
    del_data = res_del.json()
    print(f"Delete message: {del_data.get('message')}")

    print("\n=== ALL VECTOR_DB DEVELOPER API TESTS PASSED SUCCESSFULLY! ===")


if __name__ == "__main__":
    main()
