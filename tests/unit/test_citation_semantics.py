import numpy as np

from maintidoc.generation.citations import validate_citation_semantics
from maintidoc.schemas import AnswerResponse, Citation


class FakeEmbeddingModel:
    def encode(self, text, normalize_embeddings=True):
        del normalize_embeddings
        if text == "Réponse pertinente":
            return np.array([1.0, 0.0])
        return np.array([0.8, 0.2])


def test_semantic_citation_validation_rejects_low_similarity():
    answer = AnswerResponse(
        status="answer",
        answer="Réponse pertinente",
        citations=[
            Citation(
                source_id="source-1",
                document_id="doc-1",
                page=1,
            )
        ],
    )
    evidence = [
        {
            "source_id": "source-1",
            "content": "preuve différente",
        }
    ]

    issues = validate_citation_semantics(
        answer,
        evidence,
        model=FakeEmbeddingModel(),
        threshold=0.95,
    )

    assert len(issues) == 1
    assert "non soutenue" in issues[0]
