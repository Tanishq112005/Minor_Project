import hashlib
import logging
import math
import os
from typing import Any, Dict, List, Optional, Tuple, Union
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class PineconeClient:

    def __init__(
        self,
        api_key: Optional[str] = None,
        index_name: Optional[str] = None,
        namespace: Optional[str] = None,
        dimension: int = 384,
        metric: str = "cosine",
    ):
        self.api_key = api_key or os.getenv("PINECONE_API_KEY", "")
        self.index_name = index_name or os.getenv(
            "PINECONE_INDEX_NAME", "minor-project-index"
        )
        self.default_namespace = namespace or os.getenv(
            "PINECONE_NAMESPACE", "default"
        )
        self.dimension = int(os.getenv("PINECONE_DIMENSION", str(dimension)))
        self.metric = os.getenv("PINECONE_METRIC", metric)

        self._pc = None
        self._index = None
        self._connected = None
        # In-memory vector store fallback: {namespace: {vector_id: {"id": str, "values": list[float], "metadata": dict}}}
        self._memory_store: Dict[str, Dict[str, Dict[str, Any]]] = {}

    def _get_pc(self):
        if self._pc is not None:
            return self._pc
        if not self.api_key or self.api_key == "your_pinecone_api_key_here":
            return None

        try:
            from pinecone import Pinecone

            self._pc = Pinecone(api_key=self.api_key)
            return self._pc
        except Exception as e:
            logger.warning(f"Failed to initialize Pinecone instance ({e}).")
            return None

    def get_index(self):
        if self._connected is False:
            return None
        if self._index is not None and self._connected is True:
            return self._index

        pc = self._get_pc()
        if not pc:
            self._connected = False
            logger.info("Pinecone API key not configured. Using in-memory vector store.")
            return None

        try:
            # Check existing indexes
            existing_indexes = [idx.name for idx in pc.list_indexes()]
            if self.index_name not in existing_indexes:
                logger.info(
                    f"Pinecone index '{self.index_name}' not found. Attempting to create index..."
                )
                from pinecone import ServerlessSpec

                cloud = os.getenv("PINECONE_CLOUD", "aws")
                region = os.getenv("PINECONE_REGION", "us-east-1")
                pc.create_index(
                    name=self.index_name,
                    dimension=self.dimension,
                    metric=self.metric,
                    spec=ServerlessSpec(cloud=cloud, region=region),
                )
                logger.info(f"Created Pinecone serverless index '{self.index_name}'.")

            self._index = pc.Index(self.index_name)
            self._connected = True
            logger.info(f"Connected to Pinecone index '{self.index_name}'.")
            return self._index
        except Exception as e:
            self._connected = False
            logger.warning(
                f"Pinecone index connection failed ({e}). Using in-memory vector store fallback."
            )
            return None

    def upsert_vectors(
        self,
        vectors: List[Union[Dict[str, Any], Tuple[str, List[float], Dict[str, Any]]]],
        namespace: Optional[str] = None,
    ) -> Dict[str, Any]:
        ns = namespace or self.default_namespace

        # Normalize vectors into [{"id": ..., "values": [...], "metadata": {...}}]
        formatted_vectors: List[Dict[str, Any]] = []
        for v in vectors:
            if isinstance(v, tuple):
                vid, vals = v[0], v[1]
                meta = v[2] if len(v) > 2 else {}
                formatted_vectors.append({"id": str(vid), "values": vals, "metadata": meta})
            elif isinstance(v, dict):
                formatted_vectors.append({
                    "id": str(v["id"]),
                    "values": v["values"],
                    "metadata": v.get("metadata", {}),
                })

        idx = self.get_index()
        if idx:
            try:
                upsert_response = idx.upsert(vectors=formatted_vectors, namespace=ns)
                return {
                    "upserted_count": getattr(
                        upsert_response, "upserted_count", len(formatted_vectors)
                    ),
                    "status": "success",
                    "namespace": ns,
                }
            except Exception as e:
                logger.warning(
                    f"Pinecone upsert failed ({e}). Storing in in-memory vector fallback."
                )

        # In-Memory Fallback
        if ns not in self._memory_store:
            self._memory_store[ns] = {}

        for item in formatted_vectors:
            self._memory_store[ns][item["id"]] = item

        return {
            "upserted_count": len(formatted_vectors),
            "status": "success",
            "namespace": ns,
            "backend": "in_memory",
        }

    def query_vectors(
        self,
        vector: List[float],
        top_k: int = 5,
        namespace: Optional[str] = None,
        filter: Optional[Dict[str, Any]] = None,
        include_metadata: bool = True,
    ) -> Dict[str, Any]:
        ns = namespace or self.default_namespace
        idx = self.get_index()

        if idx:
            try:
                response = idx.query(
                    vector=vector,
                    top_k=top_k,
                    namespace=ns,
                    filter=filter,
                    include_metadata=include_metadata,
                )
                matches = []
                for m in response.get("matches", []):
                    matches.append({
                        "id": getattr(m, "id", m.get("id")),
                        "score": getattr(m, "score", m.get("score")),
                        "metadata": getattr(m, "metadata", m.get("metadata")),
                    })
                return {
                    "matches": matches,
                    "namespace": ns,
                }
            except Exception as e:
                logger.warning(
                    f"Pinecone query failed ({e}). Falling back to in-memory cosine similarity search."
                )

        # In-Memory Cosine Similarity Calculation
        if ns not in self._memory_store or not self._memory_store[ns]:
            return {"matches": [], "namespace": ns, "backend": "in_memory"}

        def cosine_similarity(v1: List[float], v2: List[float]) -> float:
            dot_product = sum(a * b for a, b in zip(v1, v2))
            norm_v1 = math.sqrt(sum(a * a for a in v1))
            norm_v2 = math.sqrt(sum(b * b for b in v2))
            if norm_v1 == 0 or norm_v2 == 0:
                return 0.0
            return dot_product / (norm_v1 * norm_v2)

        scored_matches = []
        for vid, item in self._memory_store[ns].items():
            # Apply basic metadata filter if provided
            if filter:
                match_filter = True
                item_meta = item.get("metadata", {})
                for k, expected_v in filter.items():
                    if item_meta.get(k) != expected_v:
                        match_filter = False
                        break
                if not match_filter:
                    continue

            sim_score = cosine_similarity(vector, item["values"])
            match_dict = {
                "id": vid,
                "score": round(sim_score, 6),
            }
            if include_metadata:
                match_dict["metadata"] = item.get("metadata", {})
            scored_matches.append(match_dict)

        # Sort by similarity score descending
        scored_matches.sort(key=lambda x: x["score"], reverse=True)
        top_matches = scored_matches[:top_k]

        return {
            "matches": top_matches,
            "namespace": ns,
            "backend": "in_memory",
        }

    def fetch_vectors(
        self, ids: List[str], namespace: Optional[str] = None
    ) -> Dict[str, Any]:
        ns = namespace or self.default_namespace
        idx = self.get_index()

        if idx:
            try:
                res = idx.fetch(ids=ids, namespace=ns)
                return dict(res)
            except Exception as e:
                logger.warning(f"Pinecone fetch failed: {e}")

        # In-Memory Fallback
        ns_store = self._memory_store.get(ns, {})
        found_vectors = {vid: ns_store[vid] for vid in ids if vid in ns_store}
        return {
            "vectors": found_vectors,
            "namespace": ns,
            "backend": "in_memory",
        }

    def delete_vectors(
        self,
        ids: Optional[List[str]] = None,
        delete_all: bool = False,
        namespace: Optional[str] = None,
        filter: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        ns = namespace or self.default_namespace
        idx = self.get_index()

        if idx:
            try:
                idx.delete(ids=ids, delete_all=delete_all, namespace=ns, filter=filter)
                return {"status": "deleted", "namespace": ns}
            except Exception as e:
                logger.warning(f"Pinecone delete failed: {e}")

        # In-Memory Fallback
        if ns in self._memory_store:
            if delete_all:
                self._memory_store[ns].clear()
            elif ids:
                for vid in ids:
                    self._memory_store[ns].pop(vid, None)
            elif filter:
                to_remove = []
                for vid, item in self._memory_store[ns].items():
                    item_meta = item.get("metadata", {})
                    if all(item_meta.get(k) == v for k, v in filter.items()):
                        to_remove.append(vid)
                for vid in to_remove:
                    del self._memory_store[ns][vid]

        return {"status": "deleted", "namespace": ns, "backend": "in_memory"}

    def describe_index_stats(self) -> Dict[str, Any]:
        idx = self.get_index()
        if idx:
            try:
                return dict(idx.describe_index_stats())
            except Exception as e:
                logger.warning(f"Pinecone describe_index_stats failed: {e}")

        total_count = sum(len(store) for store in self._memory_store.values())
        namespaces = {ns: {"vector_count": len(store)} for ns, store in self._memory_store.items()}
        return {
            "dimension": self.dimension,
            "index_fullness": 0.0,
            "total_vector_count": total_count,
            "namespaces": namespaces,
            "backend": "in_memory",
        }

    def upsert_text(
        self,
        text: str,
        vector_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        namespace: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Embed a single text string using the 384-dim Hugging Face embedding model and upsert to Pinecone."""
        from config.embedding_client import embedding_client

        emb = embedding_client.embed_sentence(text)
        vid = vector_id or f"txt_{hashlib.md5(text.encode()).hexdigest()[:12]}"
        meta = dict(metadata or {})
        meta["text"] = text
        return self.upsert_vectors(vectors=[(vid, emb, meta)], namespace=namespace)

    def upsert_texts(
        self,
        items: List[Union[str, Dict[str, Any]]],
        namespace: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Batch-embed multiple text strings or dictionaries and upsert to Pinecone."""
        from config.embedding_client import embedding_client

        texts: List[str] = []
        meta_list: List[Dict[str, Any]] = []
        id_list: List[str] = []

        for i, item in enumerate(items):
            if isinstance(item, str):
                texts.append(item)
                meta_list.append({"text": item})
                id_list.append(f"txt_{hashlib.md5(item.encode()).hexdigest()[:12]}_{i}")
            elif isinstance(item, dict):
                t = item.get("text", "")
                texts.append(t)
                m = dict(item.get("metadata", {}))
                m["text"] = t
                meta_list.append(m)
                vid = item.get("id") or f"txt_{hashlib.md5(t.encode()).hexdigest()[:12]}_{i}"
                id_list.append(vid)

        embeddings = embedding_client.embed_sentences(texts)
        vectors = [(vid, emb, m) for vid, emb, m in zip(id_list, embeddings, meta_list)]
        return self.upsert_vectors(vectors=vectors, namespace=namespace)

    def search_by_text(
        self,
        query_text: str,
        top_k: int = 5,
        namespace: Optional[str] = None,
        filter: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Search similar texts in Pinecone using a natural language query sentence."""
        from config.embedding_client import embedding_client

        query_embedding = embedding_client.embed_sentence(query_text)
        res = self.query_vectors(
            vector=query_embedding,
            top_k=top_k,
            namespace=namespace,
            filter=filter,
            include_metadata=True,
        )
        return res.get("matches", [])


pinecone_client = PineconeClient()
