from dataclasses import replace
from functools import lru_cache

from sentence_transformers import CrossEncoder

from maintidoc.config import resolve_device, settings
from maintidoc.retrieval.schemas import RetrievalResult


@lru_cache(maxsize=1)
def get_reranker():
    return CrossEncoder(
        settings.reranker_model,
        device=resolve_device(settings.maintidoc_device),
        max_length=512,
    )


def rerank_candidates(
    query: str,
    candidates: list[RetrievalResult],
    *,
    model=None,
    top_k: int | None = None,
) -> list[RetrievalResult]:
    if not candidates:
        return []
    reranker = model or get_reranker()
    pairs = [
        [query, candidate.content or ""]
        for candidate in candidates
    ]
    scores = reranker.predict(pairs)
    ranked = sorted(
        zip(candidates, scores, strict=True),
        key=lambda item: float(item[1]),
        reverse=True,
    )
    limit = top_k or len(ranked)
    return [
        replace(
            candidate,
            rank=index,
            raw_score=float(score),
        )
        for index, (candidate, score) in enumerate(ranked[:limit], start=1)
    ]
