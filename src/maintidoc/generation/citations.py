import numpy as np

from maintidoc.config import settings
from maintidoc.schemas import AnswerResponse


def validate_citations(
    answer: AnswerResponse,
    evidence: list[dict],
) -> list[str]:
    evidence_by_id = {
        item.get("source_id"): item
        for item in evidence
        if item.get("source_id")
    }
    issues = []
    for citation in answer.citations:
        evidence_item = evidence_by_id.get(citation.source_id)
        if evidence_item is None:
            issues.append(f"Référence absente des preuves: {citation.source_id}")
            continue
        if citation.document_id != evidence_item.get("document_id"):
            issues.append(f"Document incohérent: {citation.source_id}")
        if citation.page != evidence_item.get("page"):
            issues.append(f"Page incohérente: {citation.source_id}")
    if answer.status == "answer" and not answer.citations:
        issues.append("Une réponse doit contenir au moins une citation.")
    if answer.status != "answer" and answer.citations:
        issues.append("Une abstention ne doit pas citer une preuve comme réponse.")
    return issues


def validate_citation_semantics(
    answer: AnswerResponse,
    evidence: list[dict],
    *,
    model=None,
    threshold: float | None = None,
) -> list[str]:
    if answer.status != "answer" or not answer.citations:
        return []
    if model is None:
        from maintidoc.retrieval.semantic import get_model

        model = get_model()

    evidence_by_id = {
        item.get("source_id"): item
        for item in evidence
        if item.get("source_id")
    }
    minimum = (
        settings.citation_similarity_threshold
        if threshold is None
        else threshold
    )
    issues = []
    answer_embedding = np.asarray(
        model.encode(answer.answer, normalize_embeddings=True)
    )
    for citation in answer.citations:
        evidence_item = evidence_by_id.get(citation.source_id)
        if evidence_item is None:
            continue
        evidence_text = str(evidence_item.get("content") or "")
        if not evidence_text.strip():
            issues.append(f"Preuve vide: {citation.source_id}")
            continue
        evidence_embedding = np.asarray(
            model.encode(evidence_text, normalize_embeddings=True)
        )
        similarity = float(
            np.dot(answer_embedding, evidence_embedding)
        )
        if similarity < minimum:
            issues.append(
                f"Citation non soutenue sémantiquement: "
                f"{citation.source_id} ({similarity:.3f})"
            )
    return issues
