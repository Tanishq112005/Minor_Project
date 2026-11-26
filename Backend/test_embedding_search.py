import os
import sys
from pathlib import Path

# Add Backend to sys.path
backend_path = Path(__file__).resolve().parent
sys.path.insert(0, str(backend_path))

from config.embedding_client import embedding_client
from config.pinecone_client import pinecone_client


def main():
    print("=== 1. Testing Embedding Client ===")
    text = "Hello world from the minor project backend"
    vec = embedding_client.embed_sentence(text)
    print(f"Input sentence: '{text}'")
    print(f"Embedding dimension: {len(vec)}")
    assert len(vec) == 384, f"Expected 384 dimensions, got {len(vec)}"
    norm = sum(x * x for x in vec) ** 0.5
    print(f"Embedding L2 norm: {norm:.6f}")
    assert abs(norm - 1.0) < 1e-3, "Expected normalized vector (norm=1)"

    sentences = [
        "How can I reset my user password?",
        "What are the authentication routes in the system?",
        "Pinecone vector database index for fast semantic similarity search",
    ]
    batch_vecs = embedding_client.embed_sentences(sentences)
    print(f"\nBatch embedded {len(batch_vecs)} sentences:")
    assert len(batch_vecs) == 3
    for s, v in zip(sentences, batch_vecs):
        print(f"  - '{s[:40]}...': {len(v)} dimensions, norm={sum(x*x for x in v)**0.5:.4f}")
        assert len(v) == 384

    print("\n=== 2. Testing Pinecone Text Upsert & Vector DB Integration ===")
    docs = [
        {
            "text": "User authentication endpoints for login, signup, and JWT tokens",
            "id": "doc_auth",
            "metadata": {"category": "auth"},
        },
        {
            "text": "Forgot password flow with Brevo OTP email delivery and Redis storage",
            "id": "doc_otp",
            "metadata": {"category": "email"},
        },
        {
            "text": "Pinecone vector database client for 384 dimension sentence search",
            "id": "doc_vector",
            "metadata": {"category": "database"},
        },
    ]

    upsert_res = pinecone_client.upsert_texts(docs)
    print(f"Upserted {len(docs)} documents to Pinecone store: {upsert_res.get('status')}")

    print("\n=== 3. Testing Semantic Search by Natural Language Query ===")
    query = "How to recover forgotten password and receive OTP code in email?"
    print(f"Query text: '{query}'")
    matches = pinecone_client.search_by_text(query, top_k=3)
    print(f"Matches retrieved ({len(matches)}):")
    for i, m in enumerate(matches):
        meta = m.get("metadata", {})
        print(f"  {i+1}. ID: {m['id']} | Score: {m['score']:.4f} | Text: '{meta.get('text')}'")

    assert len(matches) > 0, "Expected matches from vector search"
    top_match = matches[0]
    print(f"\nTop match: ID={top_match['id']} (Score: {top_match['score']:.4f})")
    assert top_match["id"] == "doc_otp", f"Expected 'doc_otp' as top match, got {top_match['id']}"

    print("\n=== ALL EMBEDDING & VECTOR SEARCH CHECKS PASSED SUCCESSFULLY! ===")


if __name__ == "__main__":
    main()
