import hashlib
from pathlib import Path

import fitz

from maintidoc.schemas import ExtractedRecord


def _image_record(
    data: bytes,
    extension: str,
    output_dir: Path,
    document_id: str,
    document_sha256: str,
    document_version: str,
    source_path: str,
    page_number: int,
    element_id: str,
    roles: list[str],
    metadata: dict,
) -> ExtractedRecord:
    digest = hashlib.sha256(data).hexdigest()[:12]
    filename = f"{element_id}_{digest}.{extension}"
    destination = output_dir / filename
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)

    return ExtractedRecord(
        document_id=document_id,
        document_sha256=document_sha256,
        document_version=document_version,
        source_path=source_path,
        element_id=element_id,
        modality="image",
        page=page_number,
        content="",
        asset_path=str(destination),
        acl_roles=roles,
        metadata={**metadata, "sha256": hashlib.sha256(data).hexdigest()},
    )

def extract_images(
    pdf: fitz.Document,
    output_dir: str | Path,
    source_path: str = "",
    document_id: str = "document",
    document_sha256: str = "",
    document_version: str = "",
    acl_roles: list[str] | None = None,
    render_vector_fallback: bool = True,
) -> list[ExtractedRecord]:
    output_dir = Path(output_dir)
    roles = acl_roles or ["technician", "supervisor"]
    records = []

    for page_index, page in enumerate(pdf):
        page_number = page_index + 1
        image_count = 0
        seen_xrefs = set()

        for image_info in page.get_images(full=True):
            xref = image_info[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            extracted = pdf.extract_image(xref)
            data = extracted.get("image")
            extension = extracted.get("ext", "bin")
            if not data:
                continue

            image_count += 1
            records.append(_image_record(
                data=data,
                extension=extension,
                output_dir=output_dir,
                document_id=document_id,
                document_sha256=document_sha256,
                document_version=document_version,
                source_path=source_path,
                page_number=page_number,
                element_id=f"p{page_number:03d}_image_{image_count:03d}",
                roles=roles,
                metadata={
                    "kind": "embedded_original",
                    "xref": xref,
                    "width": extracted.get("width"),
                    "height": extracted.get("height"),
                },
            ))

        if render_vector_fallback and image_count == 0:
            drawings = page.get_drawings()
            if drawings:
                rect = fitz.Rect(drawings[0]["rect"])
                for drawing in drawings[1:]:
                    rect |= fitz.Rect(drawing["rect"])
                rect &= page.rect
                if not rect.is_empty and rect.width > 5 and rect.height > 5:
                    pixmap = page.get_pixmap(clip=rect, dpi=180, alpha=False)
                    data = pixmap.tobytes("png")
                    records.append(_image_record(
                        data=data,
                        extension="png",
                        output_dir=output_dir,
                        document_id=document_id,
                        document_sha256=document_sha256,
                        document_version=document_version,
                        source_path=source_path,
                        page_number=page_number,
                        element_id=f"p{page_number:03d}_image_vector_fallback",
                        roles=roles,
                        metadata={
                            "kind": "rendered_vector_fallback",
                            "bbox": [rect.x0, rect.y0, rect.x1, rect.y1],
                            "note": "Rendu de secours, pas le fichier vectoriel original.",
                        },
                    ))

    return records
