import os
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PayloadSchemaType,
)


TEXT_COLLECTION = "maintidoc_text"
IMAGE_COLLECTION = "maintidoc_images"


class MaintiDocQdrant:
    def __init__(self, url=None):
        self.client = QdrantClient(
            url=url or os.getenv("QDRANT_URL", "http://localhost:6333")
        )

    def create_collection(self, collection_name, vector_size):
        if self.client.collection_exists(collection_name):
            return

        self.client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=vector_size,
                distance=Distance.COSINE
            )
        )

        for field in [
            "document_id",
            "document_version",
            "modality",
            "acl_roles"
        ]:
            self.client.create_payload_index(
                collection_name=collection_name,
                field_name=field,
                field_schema=(
                    PayloadSchemaType.KEYWORD
                    if field != "document_version"
                    else PayloadSchemaType.KEYWORD
                )
            )

    def upsert(self, collection_name, points):
        if points:
            self.client.upsert(
                collection_name=collection_name,
                points=points,
                wait=True
            )

    def delete_document(self, collection_name, document_id):
        from qdrant_client.models import Filter, FieldCondition, MatchValue

        self.client.delete(
            collection_name=collection_name,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=document_id)
                    )
                ]
            ),
            wait=True
        )

    def close(self):
        self.client.close()