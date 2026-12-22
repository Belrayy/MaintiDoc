import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import fitz
from PIL import Image

from maintidoc.schemas import DocumentManifest, ExtractedRecord
from maintidoc.ingestion.pdf_parser import (
    extract_pages, make_document_id, sha256_file
)
from maintidoc.ingestion.tables import extract_tables
from maintidoc.ingestion.images import extract_images
from maintidoc.ingestion.chunking import build_chunks

def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

def _write_preview(source: Path, destination: Path, max_size=(500, 500)) -> None:
    try:
        with Image.open(source) as image:
            image.thumbnail(max_size)
            destination.parent.mkdir(parents=True, exist_ok=True)
            image.convert("RGB").save(destination, format="JPEG", quality=85)
    except (OSError, ValueError):
        return

def _record_to_dict(record: ExtractedRecord) -> dict:
    return record.model_dump(mode="json")

def _load_manifest(manifest_path: Path) -> dict:
    if not manifest_path.exists():
        return {"documents": {}}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        if "documents" not in data:
            return {"documents": {}}
        return data
    except (json.JSONDecodeError, OSError):
        return {"documents": {}}

def process_pdf(
    pdf_path: str | Path,
    output_dir: str | Path = "data/processed",
    acl_roles: list[str] | None = None,
    chunk_size: int = 1000,
    overlap: int = 150,
    ocr_enabled: bool = True,
    force: bool = False,
) -> dict:
    pdf_path = Path(pdf_path).expanduser().resolve()
    output_dir = Path(output_dir).expanduser().resolve()
    if not pdf_path.is_file():
        raise FileNotFoundError(pdf_path)
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("Le fichier fourni doit être un PDF.")

    digest = sha256_file(pdf_path)
    document_id = make_document_id(pdf_path)
    version = f"sha256:{digest}"
    manifest_path = output_dir / "manifest.json"
    manifest = _load_manifest(manifest_path)
    previous = manifest["documents"].get(document_id)

    if previous and previous.get("document_sha256") == digest and not force:
        return {
            "status": "unchanged",
            "document_id": document_id,
            "document_sha256": digest,
            "message": "Document inchangé : aucune réextraction effectuée.",
        }

    document_dir = output_dir / document_id / digest[:16]
    text_dir = document_dir / "text"
    table_dir = document_dir / "tables"
    image_dir = document_dir / "images"
    preview_dir = document_dir / "previews"

    if document_dir.exists():
        shutil.rmtree(document_dir)
    for directory in (text_dir, table_dir, image_dir, preview_dir):
        directory.mkdir(parents=True, exist_ok=True)

    roles = acl_roles or ["technician", "supervisor"]
    errors = []
    artifacts = []

    with fitz.open(pdf_path) as pdf:
        page_records = extract_pages(
            pdf, str(pdf_path), document_id, digest, version,
            roles, ocr_enabled=ocr_enabled,
        )
        table_records = extract_tables(
            pdf, str(pdf_path), document_id, digest, version, roles,
        )
        image_records = extract_images(
            pdf, image_dir, str(pdf_path), document_id, digest, version, roles,
        )
        page_count = len(pdf)

    chunks = build_chunks(page_records, chunk_size, overlap)
    all_records = page_records + table_records + image_records + chunks

    for record in page_records:
        target = text_dir / f"{record.element_id}.txt"
        target.write_text(record.content, encoding="utf-8")
        record.asset_path = str(target.relative_to(output_dir))
        artifacts.append({"path": record.asset_path, "type": "text"})

    for record in table_records:
        stem = record.element_id
        md_path = table_dir / f"{stem}.md"
        csv_path = table_dir / f"{stem}.csv"
        md_path.write_text(record.content, encoding="utf-8")
        csv_path.write_text(record.metadata.get("csv_content", ""), encoding="utf-8")
        record.asset_path = str(md_path.relative_to(output_dir))
        record.metadata["csv_asset_path"] = str(csv_path.relative_to(output_dir))
        artifacts.extend([
            {"path": record.asset_path, "type": "table_markdown"},
            {"path": record.metadata["csv_asset_path"], "type": "table_csv"},
        ])
        if record.metadata.get("validation_warnings"):
            errors.extend(
                f"{record.element_id}: {warning}"
                for warning in record.metadata["validation_warnings"]
            )

    for record in image_records:
        source = Path(record.asset_path)
        record.asset_path = str(source.relative_to(output_dir))
        preview = preview_dir / f"{record.element_id}.jpg"
        _write_preview(source, preview)
        record.metadata["preview_path"] = (
            str(preview.relative_to(output_dir)) if preview.exists() else None
        )
        artifacts.append({"path": record.asset_path, "type": "original_image"})
        if preview.exists():
            artifacts.append({
                "path": str(preview.relative_to(output_dir)),
                "type": "ui_preview",
            })

    for record in chunks:
        record.asset_path = next(
            (item.asset_path for item in page_records
             if item.element_id == record.metadata.get("parent_element_id")),
            None,
        )

    records_path = document_dir / "records.jsonl"
    with records_path.open("w", encoding="utf-8") as file:
        for record in all_records:
            file.write(json.dumps(_record_to_dict(record), ensure_ascii=False) + "\n")

    records_relative = str(records_path.relative_to(output_dir))
    artifacts.append({"path": records_relative, "type": "records_jsonl"})

    result = DocumentManifest(
        document_id=document_id,
        document_sha256=digest,
        document_version=version,
        source_path=str(pdf_path),
        page_count=page_count,
        status="processed",
        records_file=records_relative,
        artifacts=artifacts,
        errors=errors,
    )
    manifest["documents"][document_id] = result.model_dump(mode="json")
    _write_json(manifest_path, manifest)

    return result.model_dump(mode="json")

def delete_document(
    document_id: str,
    output_dir: str | Path = "data/processed",
    delete_all_versions: bool = True,
) -> bool:
    output_dir = Path(output_dir).expanduser().resolve()
    manifest_path = output_dir / "manifest.json"
    manifest = _load_manifest(manifest_path)
    entry = manifest["documents"].get(document_id)

    if not entry:
        return False

    if delete_all_versions:
        shutil.rmtree(output_dir / document_id, ignore_errors=True)
    else:
        for artifact in entry.get("artifacts", []):
            path = output_dir / artifact["path"]
            if path.is_file():
                path.unlink()

    del manifest["documents"][document_id]
    _write_json(manifest_path, manifest)
    return True

def list_documents(output_dir: str | Path = "data/processed") -> list[dict]:
    manifest = _load_manifest(Path(output_dir) / "manifest.json")
    return list(manifest["documents"].values())
