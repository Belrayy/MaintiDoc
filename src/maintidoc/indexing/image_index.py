import uuid
from pathlib import Path

from PIL import Image
from qdrant_client.models import PointStruct
from sentence_transformers import SentenceTransformer

from maintidoc.config import resolve_device, settings
from maintidoc.indexing.qdrant_manager import IMAGE_COLLECTION, MaintiDocQdrant


class ImageIndexer:
    def __init__(
        self,
        model_name="sentence-transformers/clip-ViT-B-32",
        device=None,
    ):
        self.model = SentenceTransformer(
            model_name,
            device=resolve_device(device or settings.maintidoc_device),
        )
        self.db = MaintiDocQdrant()
        self.vector_size = self.model.get_sentence_embedding_dimension()
        self.db.create_collection(IMAGE_COLLECTION, self.vector_size)

    def _point_id(self, record):
        metadata = record.get("metadata", {})
        document_id = record.get("document_id", metadata.get("document_id", ""))
        version = record.get("document_version", metadata.get("document_version", "1"))
        element_id = record.get("element_id", metadata.get("element_id", ""))

        identity = f"{document_id}:{version}:{element_id}"
        return str(uuid.uuid5(uuid.NAMESPACE_URL, identity))

    def index_records_image(self, records):
        points = []

        for record in records:
            metadata = record.get("metadata", {})

            modality = record.get("modality", metadata.get("modality"))

            if modality != "image":
                continue

            asset_path = record.get(
                "absolute_asset_path",
                record.get("asset_path", metadata.get("asset_path")),
            )

            if not asset_path or not Path(asset_path).is_file():
                continue

            with Image.open(asset_path) as image:
                image = image.convert("RGB")
                embedding = self.model.encode(
                    image,
                    normalize_embeddings=True
                )

            payload = {
                "document_id": record.get(
                    "document_id",
                    metadata.get("document_id")
                ),
                "document_version": str(
                    record.get(
                        "document_version",
                        metadata.get("document_version", "1")
                    )
                ),
                "page": record.get("page", metadata.get("page")),
                "element_id": record.get(
                    "element_id",
                    metadata.get("element_id")
                ),
                "modality": "image",
                "figure_id": record.get(
                    "figure_id",
                    metadata.get("figure_id")
                ),
                "asset_path": str(Path(asset_path).resolve()),
                "acl_roles": record.get(
                    "acl_roles",
                    metadata.get("acl_roles", [])
                )
            }

            points.append(
                PointStruct(
                    id=self._point_id(record),
                    vector=embedding.tolist(),
                    payload=payload
                )
            )

        self.db.upsert(IMAGE_COLLECTION, points)
        return len(points)

    def search_images(self, image_path, limit=5):
        with Image.open(image_path) as image:
            image = image.convert("RGB")
            embedding = self.model.encode(
                image,
                normalize_embeddings=True
            ).tolist()

        results = self.db.client.query_points(
            collection_name=IMAGE_COLLECTION,
            query=embedding,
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
        self.db.delete_document(IMAGE_COLLECTION, document_id)

    def close(self):
        self.db.close()

def index_records_image(records, device=None):
    """Module-level wrapper for image/figure indexing."""
    indexer = ImageIndexer(device=device)
    try:
        return indexer.index_records_image(records)
    finally:
        indexer.close()