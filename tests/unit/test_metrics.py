from maintidoc.evaluation.metrics import mrr_at_k, ndcg_at_k, recall_at_k


def test_retrieval_metrics():
    ranked = ["a", "b", "c"]
    relevant = {"b", "c"}
    assert recall_at_k(ranked, relevant, 3) == 1.0
    assert mrr_at_k(ranked, relevant, 10) == 0.5
    assert ndcg_at_k(ranked, {"b": 1, "c": 2}, 3) > 0.0
