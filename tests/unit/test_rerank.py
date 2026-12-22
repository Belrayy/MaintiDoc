from maintidoc.retrieval.rerank import rerank_candidates
from maintidoc.retrieval.schemas import RetrievalResult


class FakeReranker:
    def predict(self, pairs):
        return [0.1 if "faible" in pair[1] else 0.9 for pair in pairs]


def test_rerank_candidates_orders_multilingual_content():
    candidates = [
        RetrievalResult(
            source_id="faible",
            page=1,
            modality="text",
            rank=1,
            raw_score=0.1,
            content="contenu faible",
        ),
        RetrievalResult(
            source_id="fort",
            page=2,
            modality="table",
            rank=2,
            raw_score=0.2,
            content="contenu pertinent",
        ),
    ]

    ranked = rerank_candidates(
        "question",
        candidates,
        model=FakeReranker(),
    )

    assert [item.source_id for item in ranked] == ["fort", "faible"]
    assert [item.rank for item in ranked] == [1, 2]
