from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams


def test_qdrant_local_storage_survives_reopen(tmp_path):
    storage = tmp_path / "qdrant"
    client = QdrantClient(path=str(storage))
    client.create_collection(
        "maintidoc_test",
        vectors_config=VectorParams(size=3, distance=Distance.COSINE),
    )
    client.upsert(
        "maintidoc_test",
        points=[
            PointStruct(
                id=1,
                vector=[1.0, 0.0, 0.0],
                payload={"element_id": "p001"},
            )
        ],
        wait=True,
    )
    client.close()

    reopened = QdrantClient(path=str(storage))
    points = reopened.retrieve(
        "maintidoc_test",
        ids=[1],
        with_payload=True,
    )
    reopened.close()

    assert len(points) == 1
    assert points[0].payload["element_id"] == "p001"
