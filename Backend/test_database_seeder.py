import os
import sys
from fastapi.testclient import TestClient

backend_dir = os.path.abspath(os.path.dirname(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from Auth.jwt import JWT
from Database_sedder.controller import database_seeder_controller
from Database_sedder.loader import web_loader
from Database_sedder.schemas import (
    ExtractFactsRequest,
    PreviewUrlRequest,
    SeedFromUrlRequest,
)
from main import app

jwt_svc = JWT()
dev_token = jwt_svc.create_access_token(
    payload={
        "user_id": "dev_001",
        "email_id": "dev@iiitbh.ac.in",
        "role": "developer",
        "user_name": "DevUser",
    }
)
user_token = jwt_svc.create_access_token(
    payload={
        "user_id": "user_001",
        "email_id": "student@iiitbh.ac.in",
        "role": "user",
        "user_name": "Student",
    }
)


def test_web_loader_scraping():
    print("\n--- Test 1: Web Scraping Loader ---")
    doc = web_loader.load_url("https://www.iiitbh.ac.in")
    assert doc is not None
    assert "text" in doc
    assert len(doc["text"]) > 50
    assert "IIIT Bhagalpur" in doc["text"] or "Sabour" in doc["text"]
    assert doc["word_count"] > 10
    print(f"✓ Scraped {doc['word_count']} words, title: '{doc.get('title')}', loader: {doc.get('loader')}")


def test_controller_fact_extraction():
    print("\n--- Test 2: AI Fact Recognizer Extraction ---")
    req = ExtractFactsRequest(
        url="https://www.iiitbh.ac.in/admission",
        category="Admissions",
        max_facts=5,
        include_raw_text=True,
    )
    res = database_seeder_controller.extract_facts(req)
    assert res.status == "success"
    assert res.facts_extracted > 0
    assert len(res.facts) <= 5

    first_fact = res.facts[0]
    assert first_fact.id.startswith("fact_")
    assert len(first_fact.text) > 15
    assert first_fact.metadata.category is not None
    assert first_fact.metadata.source_url == "https://www.iiitbh.ac.in/admission"
    assert 0.0 <= first_fact.metadata.confidence <= 1.0
    print(f"✓ Extracted {len(res.facts)} vector-ready facts. Example fact:")
    print(f"   ID: {first_fact.id}")
    print(f"   Title: {first_fact.metadata.title}")
    print(f"   Text: {first_fact.text[:100]}...")


def test_controller_seed_to_vector_db():
    print("\n--- Test 3: Seed from URL and Upsert into Vector DB ---")
    req = SeedFromUrlRequest(
        url="https://www.iiitbh.ac.in/placements",
        category="Placements",
        max_facts=4,
        namespace="iiit_bhagalpur",
        auto_inject=True,
    )
    res = database_seeder_controller.seed_from_url(req)
    assert res.status == "success"
    assert res.facts_extracted > 0
    assert res.facts_injected > 0
    print(f"✓ Extracted {res.facts_extracted} facts and injected {res.facts_injected} into namespace '{res.namespace}'")


def test_developer_authorization_and_endpoints():
    print("\n--- Test 4: Developer-Only Security & Endpoints ---")
    client = TestClient(app)

    # 1. Unauthenticated request must return 403 Forbidden
    res_unauth = client.post("/database-seeder/preview", json={"url": "https://www.iiitbh.ac.in"})
    assert res_unauth.status_code in (401, 403), f"Expected 401 or 403, got {res_unauth.status_code}"

    # 2. Regular user (role='user') must return 403 Forbidden
    res_user = client.post(
        "/database-seeder/preview",
        json={"url": "https://www.iiitbh.ac.in"},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert res_user.status_code == 403, f"Expected 403, got {res_user.status_code}"

    # 3. Developer (role='developer') -> /preview
    res_dev_preview = client.post(
        "/database-seeder/preview",
        json={"url": "https://www.iiitbh.ac.in"},
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert res_dev_preview.status_code == 200
    preview_data = res_dev_preview.json()
    assert preview_data["status"] == "success"
    assert preview_data["character_count"] > 0

    # 4. Developer using X-Developer-Key -> /preview
    res_api_key_preview = client.post(
        "/database-seeder/preview",
        json={"url": "https://www.iiitbh.ac.in"},
        headers={"X-Developer-Key": "dev_secret_key_2026_xyz"},
    )
    assert res_api_key_preview.status_code == 200

    # 4. Developer -> /extract
    res_dev_extract = client.post(
        "/database-seeder/extract",
        json={"url": "https://www.iiitbh.ac.in", "max_facts": 4},
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert res_dev_extract.status_code == 200
    extract_data = res_dev_extract.json()
    assert extract_data["facts_extracted"] > 0

    # 5. Developer -> /seed
    res_dev_seed = client.post(
        "/database-seeder/seed",
        json={"url": "https://www.iiitbh.ac.in", "max_facts": 3, "auto_inject": True},
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert res_dev_seed.status_code == 201
    seed_data = res_dev_seed.json()
    assert seed_data["facts_injected"] > 0

    # 6. Developer -> /status
    res_dev_status = client.get(
        "/database-seeder/status",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert res_dev_status.status_code == 200
    status_data = res_dev_status.json()
    assert status_data["access"] == "developer_only"
    assert status_data["service"] == "Database_sedder"
    print("✓ Developer authentication and access control enforced perfectly (401, 403, 200, 201)!")


if __name__ == "__main__":
    print("============================================================")
    print("RUNNING DATABASE SEEDER & FACT RECOGNIZER TEST SUITE")
    print("============================================================")
    test_web_loader_scraping()
    test_controller_fact_extraction()
    test_controller_seed_to_vector_db()
    test_developer_authorization_and_endpoints()
    print("\n============================================================")
    print("ALL 4 DATABASE SEEDER TESTS PASSED SUCCESSFULLY!")
    print("============================================================")
