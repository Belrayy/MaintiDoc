import argparse
import json
import logging
from pathlib import Path
from typing import Any

from maintidoc.indexing.text_index import index_records_text
from maintidoc.indexing.image_index import index_records_image

logger = logging.getLogger(__name__)

TEXT_MODALITIES = {"text", "table"}
IMAGE_MODALITIES = {"image", "figure"}


def load_records(records_path: Path) -> list[dict[str, Any]]:
    """Load records from a JSONL file."""

    if not records_path.exists():
        raise FileNotFoundError(
            f"Records file not found: {records_path}"
        )

    records = []

    with records_path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON at line {line_number}: {exc}"
                ) from exc

            records.append(record)

    if not records:
        raise ValueError("No records found in the JSONL file.")

    return records


def validate_records(
    records: list[dict[str, Any]]
) -> None:
    """Validate mandatory metadata and document consistency."""

    required_fields = {
        "document_id",
        "document_version",
        "element_id",
        "modality",
        "page",
        "acl_roles",
    }

    document_ids = set()
    document_versions = set()
    element_ids = set()

    for index, record in enumerate(records):
        missing = required_fields - record.keys()

        if missing:
            raise ValueError(
                f"Record {index} is missing fields: {missing}"
            )

        if not isinstance(record["acl_roles"], list):
            raise ValueError(
                f"Invalid acl_roles in record {index}"
            )

        document_ids.add(record["document_id"])
        document_versions.add(record["document_version"])
        element_ids.add(record["element_id"])

    if len(document_ids) != 1:
        raise ValueError(
            "Records contain multiple document IDs."
        )

    if len(document_versions) != 1:
        raise ValueError(
            "Records contain multiple document versions."
        )

    if len(element_ids) != len(records):
        raise ValueError(
            "Duplicate element_id detected."
        )


def prepare_records(
    records: list[dict[str, Any]],
    processed_root: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Separate and prepare text and image records."""

    text_records = []
    image_records = []

    for record in records:
        modality = record["modality"].lower()

        if modality in TEXT_MODALITIES:
            content = record.get("content")

            if not isinstance(content, str) or not content.strip():
                logger.warning(
                    "Skipping empty text record: %s",
                    record["element_id"],
                )
                continue

            text_records.append(record)

        elif modality in IMAGE_MODALITIES:
            asset_path = record.get("asset_path")

            if not asset_path:
                logger.warning(
                    "Skipping image without asset_path: %s",
                    record["element_id"],
                )
                continue

            normalized_path = Path(
                str(asset_path).replace("\\", "/")
            )

            absolute_path = (
                processed_root / normalized_path
            ).resolve()

            if not absolute_path.is_file():
                logger.warning(
                    "Image asset not found: %s",
                    absolute_path,
                )
                continue

            prepared_record = record.copy()
            prepared_record["absolute_asset_path"] = str(
                absolute_path
            )

            image_records.append(prepared_record)

        else:
            logger.warning(
                "Unsupported modality '%s' for record %s",
                modality,
                record["element_id"],
            )

    return text_records, image_records


def index_document(
    records_path: str | Path,
) -> dict[str, Any]:
    """Index all supported records of a document."""

    records_path = Path(records_path).resolve()

    logger.info("Starting document indexing: %s", records_path)

    records = load_records(records_path)

    validate_records(records)

    document_id = records[0]["document_id"]
    document_version = records[0]["document_version"]

    processed_root = records_path.parents[2]

    text_records, image_records = prepare_records(
        records=records,
        processed_root=processed_root,
    )

    logger.info(
        "Document: %s | Version: %s",
        document_id,
        document_version,
    )

    logger.info(
        "Records to index: %d text/table, %d images",
        len(text_records),
        len(image_records),
    )

    text_result = None
    image_result = None

    if text_records:
        logger.info("Starting text indexing...")

        text_result = index_records_text(
            records=text_records
        )

    if image_records:
        logger.info("Starting image indexing...")

        image_result = index_records_image(
            records=image_records
        )

    result = {
        "document_id": document_id,
        "document_version": document_version,
        "total_records": len(records),
        "text_records": len(text_records),
        "image_records": len(image_records),
        "text_indexing": text_result,
        "image_indexing": image_result,
        "status": "completed",
    }

    logger.info("Document indexing completed.")

    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Index a MaintiDoc document."
    )

    parser.add_argument(
        "--records",
        type=Path,
        required=True,
        help="Path to the document records.jsonl file.",
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    result = index_document(args.records)

    print(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
