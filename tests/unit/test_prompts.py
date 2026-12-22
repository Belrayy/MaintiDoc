from maintidoc.generation.prompts import build_messages


def test_evidence_packet_is_bounded():
    evidence = [
        {
            "source_id": f"source-{index}",
            "page": index,
            "content": "x" * 5_000,
        }
        for index in range(20)
    ]

    messages = build_messages("Question ?", evidence)
    evidence_text = messages[1]["content"].split("Preuves autorisées:\n", 1)[1]

    assert len(evidence_text) <= 8_000
    assert "source-6" in evidence_text
    assert "source-7" not in evidence_text


def test_evidence_packet_includes_document_id():
    evidence = [
        {
            "source_id": "source-1",
            "document_id": "doc-123",
            "page": 4,
            "content": "preuve",
        }
    ]

    messages = build_messages("Question ?", evidence)
    evidence_text = messages[1]["content"].split("Preuves autorisées:\n", 1)[1]

    assert "document_id=doc-123" in evidence_text
