import os
from functools import lru_cache

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Filter,
    FieldCondition,
    MatchAny,
)

from maintidoc.retrieval.schemas import RetrievalResult


COLLECTION_NAME = "maintidoc_text"
MODEL_NAME = "BAAI/bge-m3"


@lru_cache(maxsize=1)
def get_model():
    device = os.getenv("MAINTIDOC_DEVICE", "cpu")

    return SentenceTransformer(
        MODEL_NAME,
        device=device,
    )


@lru_cache(maxsize=1)
def get_qdrant_client():
    return QdrantClient(
        url=os.getenv(
            "QDRANT_URL",
            "http://localhost:6333"
        ),
        api_key=os.getenv("QDRANT_API_KEY") or None,
    )


def semantic_search(
    query: str,
    top_k: int = 5,
    user_roles: list[str] | None = None,
) -> list[RetrievalResult]:

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be greater than zero.")

    if not user_roles:
        return []

    model = get_model()
    client = get_qdrant_client()

    embedding = model.encode(
        query,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )

    query_filter = Filter(
        must=[
            FieldCondition(
                key="acl_roles",
                match=MatchAny(any=user_roles),
            ),
            FieldCondition(
                key="modality",
                match=MatchAny(any=["text", "table"]),
            ),
        ]
    )

    response = client.query_points(
        collection_name=COLLECTION_NAME,
        query=embedding.tolist(),
        query_filter=query_filter,
        limit=top_k,
        with_payload=True,
        with_vectors=False,
    )

    results = []

    for rank, point in enumerate(response.points, start=1):
        payload = point.payload or {}

        results.append(
            RetrievalResult(
                source_id=payload.get("element_id", str(point.id)),
                page=payload.get("page", 0),
                modality=payload.get("modality", "text"),
                rank=rank,
                raw_score=float(point.score),
                content=payload.get("content"),
                asset_path=payload.get("asset_path"),
                document_id=payload.get("document_id"),
                document_version=payload.get("document_version"),
                figure_id=payload.get("figure_id"),
            )
        )

    return results
