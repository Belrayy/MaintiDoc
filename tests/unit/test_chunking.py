from maintidoc.ingestion.chunking import build_chunks
from maintidoc.schemas import ExtractedRecord


def test_chunks_keep_page_and_parent():
    record = ExtractedRecord(
        document_id="d", document_sha256="h", document_version="sha256:h",
        source_path="manual.pdf", element_id="p001_text_001",
        modality="text", page=1, content="A " * 300,
        acl_roles=["technician"],
    )
    chunks = build_chunks([record], chunk_size=100, overlap=20)
    assert len(chunks) > 1
    assert all(chunk.page == 1 for chunk in chunks)
    assert all(chunk.metadata["parent_element_id"] == record.element_id for chunk in chunks)
