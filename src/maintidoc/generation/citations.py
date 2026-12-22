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
