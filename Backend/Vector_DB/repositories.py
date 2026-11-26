import hashlib
import logging
import uuid
from typing import Any, Dict, List, Optional
from config.embedding_client import embedding_client
from config.pinecone_client import pinecone_client

logger = logging.getLogger(__name__)


class VectorDBRepository:
    """Repository layer responsible strictly for vector database operations."""

    def __init__(self):
        self.pinecone = pinecone_client
        self.embedder = embedding_client

    def inject_single(
        self,
        text: str,
        vector_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        namespace: str = "default",
    ) -> Dict[str, Any]:
        """Embed a single text and inject it into the vector database."""
        vid = vector_id or f"doc_{hashlib.md5(text.encode('utf-8')).hexdigest()[:12]}_{uuid.uuid4().hex[:6]}"
        meta = dict(metadata or {})
        meta["text"] = text

        vector = self.embedder.embed_sentence(text)
        res = self.pinecone.upsert_vectors(
            vectors=[(vid, vector, meta)],
            namespace=namespace,
        )
        return {
            "status": "success",
            "count": 1,
            "namespace": namespace,
            "ids": [vid],
            "message": f"Successfully injected document '{vid}' into namespace '{namespace}'.",
        }

    def inject_batch(
        self,
        documents: List[Dict[str, Any]],
        namespace: str = "default",
    ) -> Dict[str, Any]:
        """Batch-embed multiple documents and inject them into the vector database."""
        if not documents:
            return {
                "status": "success",
                "count": 0,
                "namespace": namespace,
                "ids": [],
                "message": "No documents provided.",
            }

        texts: List[str] = []
        ids: List[str] = []
        meta_list: List[Dict[str, Any]] = []

        for i, doc in enumerate(documents):
            t = doc.get("text", "")
            texts.append(t)
            vid = doc.get("id") or f"doc_{hashlib.md5(t.encode('utf-8')).hexdigest()[:12]}_{i}_{uuid.uuid4().hex[:4]}"
            ids.append(vid)

            m = dict(doc.get("metadata", {}))
            m["text"] = t
            meta_list.append(m)

        embeddings = self.embedder.embed_sentences(texts)
        vectors = [(vid, emb, m) for vid, emb, m in zip(ids, embeddings, meta_list)]
        self.pinecone.upsert_vectors(vectors=vectors, namespace=namespace)

        return {
            "status": "success",
            "count": len(vectors),
            "namespace": namespace,
            "ids": ids,
            "message": f"Successfully batch-injected {len(vectors)} documents into namespace '{namespace}'.",
        }

    def inject_knowledge(
        self,
        knowledge_items: Optional[List[Dict[str, Any]]] = None,
        namespace: str = "iiit_bhagalpur",
        force: bool = False,
    ) -> Dict[str, Any]:
        """Inject curated institutional knowledge into target namespace."""
        from AI.prompts import IIIT_BHAGALPUR_KNOWLEDGE_BASE

        items = knowledge_items if knowledge_items is not None else IIIT_BHAGALPUR_KNOWLEDGE_BASE
        if not items:
            return {
                "status": "success",
                "count": 0,
                "namespace": namespace,
                "ids": [],
                "message": "No static knowledge items provided. Use Database_sedder to dynamically scrape and inject facts into the vector database.",
            }
        return self.inject_batch(documents=items, namespace=namespace)

    def search(
        self,
        query: str,
        top_k: int = 5,
        namespace: str = "default",
        filter: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Perform similarity search using natural language query."""
        query_vec = self.embedder.embed_sentence(query)
        res = self.pinecone.query_vectors(
            vector=query_vec,
            top_k=top_k,
            namespace=namespace,
            filter=filter,
            include_metadata=True,
        )
        matches = res.get("matches", [])
        formatted_matches: List[Dict[str, Any]] = []
        for m in matches:
            meta = m.get("metadata", {})
            formatted_matches.append({
                "id": m.get("id"),
                "score": float(m.get("score", 0.0)),
                "text": meta.get("text", ""),
                "metadata": meta,
            })
        return formatted_matches

    def delete(
        self,
        ids: Optional[List[str]] = None,
        delete_all: bool = False,
        namespace: str = "default",
    ) -> Dict[str, Any]:
        """Delete vectors by IDs or wipe an entire namespace."""
        res = self.pinecone.delete_vectors(
            ids=ids,
            delete_all=delete_all,
            namespace=namespace,
        )
        msg = (
            f"Wiped entire namespace '{namespace}'."
            if delete_all
            else f"Deleted {len(ids or [])} vectors from namespace '{namespace}'."
        )
        return {"status": "deleted", "namespace": namespace, "message": msg}

    def get_stats(self) -> Dict[str, Any]:
        """Fetch index stats across all namespaces."""
        return self.pinecone.describe_index_stats()


vector_db_repository = VectorDBRepository()
