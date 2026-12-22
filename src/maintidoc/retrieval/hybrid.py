from collections import defaultdict
from dataclasses import replace

from maintidoc.config import settings
from maintidoc.retrieval.lexical import lexical_search
from maintidoc.retrieval.rerank import rerank_candidates
from maintidoc.retrieval.schemas import RetrievalResult
from maintidoc.retrieval.semantic import semantic_search
from maintidoc.retrieval.visual import visual_search


def reciprocal_rank_fusion(
    result_lists: list[list[RetrievalResult]],
    k: int = 60,
) -> list[RetrievalResult]:

    scores = defaultdict(float)
    best_results = {}

    for results in result_lists:

        for result in results:

            key = (
                result.document_id,
                result.document_version,
                result.source_id,
                result.modality,
            )

            scores[key] += 1.0 / (
                k + result.rank
            )

            if key not in best_results:
                best_results[key] = result

    ordered_keys = sorted(
        scores,
        key=lambda key: scores[key],
        reverse=True,
    )

    fused_results = []

    for rank, key in enumerate(ordered_keys, start=1):

        original = best_results[key]

        fused_results.append(
            replace(
                original,
                rank=rank,
                fusion_score=scores[key],
            )
        )

    return fused_results


def hybrid_search(
    query: str,
    records_path: str,
    top_k: int = 5,
    user_roles: list[str] | None = None,
    semantic_top_k: int = 10,
    lexical_top_k: int = 10,
    visual_top_k: int = 5,
    include_visual: bool = True,
    include_lexical: bool = True,
    rerank: bool | None = None,
) -> list[RetrievalResult]:

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if not user_roles:
        return []

    semantic_results = semantic_search(
        query=query,
        top_k=semantic_top_k,
        user_roles=user_roles,
    )

    result_lists = [semantic_results]

    if include_lexical:
        lexical_results = lexical_search(
            query=query,
            records_path=records_path,
            top_k=lexical_top_k,
            user_roles=user_roles,
        )
        result_lists.append(lexical_results)

    if include_visual:

        visual_results = visual_search(
            query=query,
            top_k=visual_top_k,
            user_roles=user_roles,
        )

        result_lists.append(visual_results)

    fused_results = reciprocal_rank_fusion(
        result_lists=result_lists,
    )

    should_rerank = settings.reranker_enabled if rerank is None else rerank
    if should_rerank:
        textual = [
            item
            for item in fused_results
            if item.modality in {"text", "table"}
        ]
        visual = [
            item
            for item in fused_results
            if item.modality not in {"text", "table"}
        ]
        reranked = rerank_candidates(
            query,
            textual,
            top_k=top_k,
        )
        return reranked + visual[: max(0, top_k - len(reranked))]

    return fused_results[:top_k]
