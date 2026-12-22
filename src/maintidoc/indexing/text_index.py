import uuid

from qdrant_client.models import FieldCondition, Filter, MatchValue, PointStruct
from sentence_transformers import SentenceTransformer

from maintidoc.config import resolve_device, settings
from maintidoc.indexing.qdrant_manager import TEXT_COLLECTION, MaintiDocQdrant


class TextIndexer:
    def __init__(self, model_name="BAAI/bge-m3", device=None):
        self.model = SentenceTransformer(
            model_name,
            device=resolve_device(device or settings.maintidoc_device),
        )
        self.db = MaintiDocQdrant()
        self.vector_size = self.model.get_sentence_embedding_dimension()
        self.db.create_collection(TEXT_COLLECTION, self.vector_size)

    def _point_id(self, record):
        metadata = record.get("metadata", {})
        document_id = record.get("document_id", metadata.get("document_id", ""))
        version = record.get("document_version", metadata.get("document_version", "1"))
        element_id = record.get("element_id", metadata.get("element_id", ""))

        identity = f"{document_id}:{version}:{element_id}"
        return str(uuid.uuid5(uuid.NAMESPACE_URL, identity))

    def index_records_text(self, records):
        texts = []
        valid_records = []

        for record in records:
            metadata = record.get("metadata", {})
            modality = record.get("modality", metadata.get("modality", "text"))

            if modality not in ("text", "table"):
                continue

            content = record.get("content") or record.get("text") or ""

            if not content.strip():
                continue

            texts.append(content)
            valid_records.append((record, content))

        if not valid_records:
            return 0

        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=True
        )

        points = []

        for (record, content), embedding in zip(valid_records, embeddings):
            metadata = record.get("metadata", {})

            payload = {
                "document_id": record.get("document_id", metadata.get("document_id")),
                "document_version": str(
                    record.get("document_version", metadata.get("document_version", "1"))
                ),
                "page": record.get("page", metadata.get("page")),
                "element_id": record.get("element_id", metadata.get("element_id")),
                "modality": record.get("modality", metadata.get("modality", "text")),
                "content": content,
                "source_path": record.get("source_path", metadata.get("source_path")),
                "asset_path": record.get("asset_path", metadata.get("asset_path")),
                "acl_roles": record.get("acl_roles", metadata.get("acl_roles", []))
            }

            points.append(
                PointStruct(
                    id=self._point_id(record),
                    vector=embedding.tolist(),
                    payload=payload
                )
            )

        self.db.upsert(TEXT_COLLECTION, points)
        return len(points)

    def search_text(
        self,
        query,
        limit=5,
        document_id=None,
        document_version=None,
        acl_roles=None
    ):
        from qdrant_client.models import MatchAny

        embedding = self.model.encode(
            query,
            normalize_embeddings=True
        ).tolist()

        conditions = []

        if document_id:
            conditions.append(
                FieldCondition(
                    key="document_id",
                    match=MatchValue(value=document_id)
                )
            )

        if document_version:
            conditions.append(
                FieldCondition(
                    key="document_version",
                    match=MatchValue(value=str(document_version))
                )
            )

        if acl_roles:
            conditions.append(
                FieldCondition(
                    key="acl_roles",
                    match=MatchAny(any=acl_roles)
                )
            )

        query_filter = Filter(must=conditions) if conditions else None

        results = self.db.client.query_points(
            collection_name=TEXT_COLLECTION,
            query=embedding,
            query_filter=query_filter,
            limit=limit,
            with_payload=True
        )

        return [
            {
                "id": str(point.id),
                "score": point.score,
                "payload": point.payload
            }
            for point in results.points
        ]

    def delete_document(self, document_id):
        self.db.delete_document(TEXT_COLLECTION, document_id)

    def close(self):
        self.db.close()

def index_records_text(records, device=None):
    """Module-level wrapper for text/table indexing."""
    indexer = TextIndexer(device=device)
    try:
        return indexer.index_records_text(records)
    finally:
        indexer.close()