import os
import re

from functools import lru_cache

import torch
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from transformers import MarianTokenizer, MarianMTModel

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Filter,
    FieldCondition,
    MatchAny,
)

from maintidoc.retrieval.schemas import RetrievalResult


COLLECTION_NAME = "maintidoc_images"

CLIP_MODEL = "sentence-transformers/clip-ViT-B-32"

TRANSLATION_MODEL = "Helsinki-NLP/opus-mt-fr-en"


TECHNICAL_TERMS = re.compile(
    r"\b(?:"
    r"AL-\d+|INC-\d+|B\d{2}|"
    r"DIAG-FC-\d+|PROC-SAN-\d+|"
    r"HBA|WWPN|MPIO|LUN|SAN|"
    r"Fibre Channel|FC|RAID|"
    r"zoning|multipathing"
    r")\b",
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def get_clip_model():

    device = os.getenv("MAINTIDOC_DEVICE", "cpu")

    return SentenceTransformer(
        CLIP_MODEL,
        device=device,
    )


@lru_cache(maxsize=1)
def get_translation_model():

    device = os.getenv("MAINTIDOC_DEVICE", "cpu")

    tokenizer = MarianTokenizer.from_pretrained(
        TRANSLATION_MODEL
    )
    model = MarianMTModel.from_pretrained(
        TRANSLATION_MODEL
    ).to(device)
    model.eval()

    return tokenizer, model


@lru_cache(maxsize=1)
def get_qdrant_client():

    return QdrantClient(
        url=os.getenv(
            "QDRANT_URL",
            "http://localhost:6333",
        ),
        api_key=os.getenv("QDRANT_API_KEY") or None,
    )


def translate_query(query: str) -> str:

    protected_terms = []

    def protect(match):

        placeholder = f"ZXQTERM{len(protected_terms)}QXZ"

        protected_terms.append(
            (placeholder, match.group(0))
        )

        return placeholder

    protected_query = TECHNICAL_TERMS.sub(
        protect,
        query,
    )

    tokenizer, model = get_translation_model()

    inputs = tokenizer(
        protected_query,
        return_tensors="pt",
        truncation=True,
        max_length=512,
    ).to(model.device)

    with torch.no_grad():
        output_ids = model.generate(
            **inputs,
            max_new_tokens=512,
        )

    translated = tokenizer.decode(
        output_ids[0],
        skip_special_tokens=True,
    )

    for placeholder, original in protected_terms:
        translated = translated.replace(
            placeholder,
            original,
        )

    return translated


def visual_search(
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

    translated_query = translate_query(query)

    model = get_clip_model()
    client = get_qdrant_client()

    embedding = model.encode(
        translated_query,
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
                match=MatchAny(any=["image", "figure"]),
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

    for rank, point in enumerate(
        response.points, start=1
    ):

        payload = point.payload or {}

        results.append(
            RetrievalResult(
                source_id=payload.get(
                    "element_id",
                    str(point.id),
                ),
                page=payload.get("page", 0),
                modality=payload.get("modality", "image"),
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