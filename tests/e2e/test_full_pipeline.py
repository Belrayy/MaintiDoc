import json
from pathlib import Path

import fitz
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from maintidoc.ingestion.pipeline import process_pdf
from maintidoc.schemas import AnswerResponse, Citation


def test_pdf_to_qdrant_to_json_pipeline(tmp_path):
    pdf_path = tmp_path / "manual.pdf"
    with fitz.open() as pdf:
        page = pdf.new_page()
        page.insert_text((72, 72), "Voyant orange: chemin FC dégradé.")
        pdf.save(pdf_path)

    result = process_pdf(
        pdf_path,
        output_dir=tmp_path / "processed",
        acl_roles=["technician"],
        ocr_enabled=False,
    )
    records_path = tmp_path / "processed" / result["records_file"]
    records = [
        json.loads(line)
        for line in records_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    text_record = next(
        record
        for record in records
        if record["modality"] == "text"
    )

    storage = tmp_path / "qdrant"
    client = QdrantClient(path=str(storage))
    client.create_collection(
        "maintidoc_e2e",
        vectors_config=VectorParams(size=3, distance=Distance.COSINE),
    )
    client.upsert(
        "maintidoc_e2e",
        points=[
            PointStruct(
                id=1,
                vector=[1.0, 0.0, 0.0],
                payload={
                    "element_id": text_record["element_id"],
                    "document_id": text_record["document_id"],
                    "page": text_record["page"],
                    "content": text_record["content"],
                },
            )
        ],
        wait=True,
    )
    response = client.query_points(
        "maintidoc_e2e",
        query=[1.0, 0.0, 0.0],
        limit=1,
        with_payload=True,
    )
    client.close()

    payload = response.points[0].payload
    answer = AnswerResponse(
        status="answer",
        answer="Le voyant orange indique un chemin FC dégradé.",
        citations=[
            Citation(
                source_id=payload["element_id"],
                document_id=payload["document_id"],
                page=payload["page"],
                excerpt=payload["content"],
            )
        ],
    )
    streamlit_app = Path("apps/streamlit_app.py")

    assert answer.status == "answer"
    assert answer.citations[0].source_id == text_record["element_id"]
    compile(streamlit_app.read_text(encoding="utf-8"), str(streamlit_app), "exec")
