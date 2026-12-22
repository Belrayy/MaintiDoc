from maintidoc.retrieval.hybrid import reciprocal_rank_fusion
from maintidoc.schemas import RetrievalResult


def test_rrf_deduplicates_by_element():
    result = RetrievalResult(
        source_id="p001_text_001",
        page=1,
        modality="text",
        rank=1,
        raw_score=1.0,
        document_id="doc",
        document_version="sha256:x",
    )
    fused = reciprocal_rank_fusion([[result], [result]])
    assert len(fused) == 1
    assert fused[0].fusion_score > 0
