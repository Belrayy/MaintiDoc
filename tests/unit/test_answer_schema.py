import pytest
from pydantic import ValidationError

from maintidoc.schemas import AnswerResponse


def test_answer_schema_rejects_unknown_status():
    with pytest.raises(ValidationError):
        AnswerResponse.model_validate(
            {"status": "unknown", "answer": "x", "citations": []}
        )


def test_answer_schema_accepts_insufficient_evidence():
    answer = AnswerResponse.model_validate(
        {
            "status": "insufficient_evidence",
            "answer": "Preuve insuffisante.",
            "citations": [],
            "uncertainties": ["aucune preuve"],
        }
    )
    assert answer.status == "insufficient_evidence"
