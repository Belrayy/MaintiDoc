import csv
import io
from pathlib import Path

import fitz

from maintidoc.schemas import ExtractedRecord

def _clean_cell(value) -> str:
    if value is None:
        return ""
    return " ".join(str(value).replace("\n", " ").split())

def rows_to_markdown(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    width = max(len(row) for row in rows)
    normalized = [row + [""] * (width - len(row)) for row in rows]
    header = normalized[0]
    separator = ["---"] * width
    body = normalized[1:]
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(separator) + " |",
    ]
    lines.extend("| " + " | ".join(row) + " |" for row in body)
    return "\n".join(lines)

def validate_table(rows: list[list[str]]) -> list[str]:
    warnings = []
    if not rows:
        return ["Tableau vide."]
    widths = [len(row) for row in rows]
    if len(set(widths)) > 1:
        warnings.append("Nombre de cellules différent selon les lignes.")
    if not any(_clean_cell(cell) for cell in rows[0]):
        warnings.append("En-tête vide ou absent.")
    if len(rows) == 1:
        warnings.append("Le tableau ne contient aucune ligne de données.")
    return warnings

def extract_tables(
    pdf: fitz.Document,
    source_path: str = "",
    document_id: str = "document",
    document_sha256: str = "",
    document_version: str = "",
    acl_roles: list[str] | None = None,
) -> list[ExtractedRecord]:
    roles = acl_roles or ["technician", "supervisor"]
    records = []

    for page_index, page in enumerate(pdf):
        try:
            found = page.find_tables()
        except Exception:
            continue

        for table_index, table in enumerate(found.tables, start=1):
            raw_rows = table.extract() or []
            rows = [[_clean_cell(cell) for cell in row] for row in raw_rows]
            markdown = rows_to_markdown(rows)
            csv_buffer = io.StringIO()
            writer = csv.writer(csv_buffer)
            writer.writerows(rows)

            bbox = list(table.bbox) if getattr(table, "bbox", None) else None
            warnings = validate_table(rows)

            records.append(ExtractedRecord(
                document_id=document_id,
                document_sha256=document_sha256,
                document_version=document_version,
                source_path=source_path,
                element_id=f"p{page_index + 1:03d}_table_{table_index:03d}",
                modality="table",
                page=page_index + 1,
                content=markdown,
                acl_roles=roles,
                metadata={
                    "bbox": bbox,
                    "rows": len(rows),
                    "columns": max((len(row) for row in rows), default=0),
                    "validation_warnings": warnings,
                    "csv_content": csv_buffer.getvalue(),
                },
            ))

    return records
