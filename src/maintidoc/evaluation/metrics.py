import math


def recall_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 0.0
    return len(set(ranked[:k]) & relevant) / len(relevant)


def ndcg_at_k(ranked: list[str], relevance: dict[str, int], k: int) -> float:
    dcg = sum(
        (2 ** relevance.get(source_id, 0) - 1) / math.log2(index + 2)
        for index, source_id in enumerate(ranked[:k])
    )
    ideal = sorted(relevance.values(), reverse=True)[:k]
    idcg = sum(
        (2 ** grade - 1) / math.log2(index + 2)
        for index, grade in enumerate(ideal)
    )
    return dcg / idcg if idcg else 0.0


def mrr_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    for index, source_id in enumerate(ranked[:k], start=1):
        if source_id in relevant:
            return 1.0 / index
    return 0.0
