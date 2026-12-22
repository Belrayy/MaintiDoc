import re

from maintidoc.schemas import ExtractedRecord


def _split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    text = re.sub(r"[ \t]+", " ", text).strip()
    if not text:
        return []
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            boundary = max(
                text.rfind(". ", start, end),
                text.rfind("; ", start, end),
                text.rfind("\n", start, end),
            )
            if boundary > start + chunk_size // 2:
                end = boundary + 1

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)

    return chunks

def build_chunks(
    records: list[ExtractedRecord],
    chunk_size: int = 1000,
    overlap: int = 150,
) -> list[ExtractedRecord]:
    if chunk_size <= 0:
        raise ValueError("chunk_size doit être supérieur à zéro.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap doit être compris entre 0 et chunk_size - 1.")

    chunks = []
    for record in records:
        if record.modality != "text" or not record.content.strip():
            continue

        parts = _split_text(record.content, chunk_size, overlap)
        for index, content in enumerate(parts, start=1):
            chunks.append(record.model_copy(update={
                "element_id": f"{record.element_id}_chunk_{index:03d}",
                "content": content,
                "metadata": {
                    **record.metadata,
                    "chunk_index": index,
                    "chunk_count": len(parts),
                    "parent_element_id": record.element_id,
                    "chunk_size": chunk_size,
                    "overlap": overlap,
                },
            }))

    return chunks
