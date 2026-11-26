
import json
from pathlib import Path

document_id = "doc_38078f060d3c7489"
records_files = list(Path("data/processed").rglob("records.jsonl"))

records_path = next(
    (
        path for path in records_files
        if document_id in str(path)
    ),
    None
)

if records_path is None:
    raise FileNotFoundError(
        f"No records.jsonl found for {document_id}"
    )

print(f"File: {records_path}")

with records_path.open("r", encoding="utf-8") as file:
    for index, line in enumerate(file):
        if index >= 10:
            break

        record = json.loads(line)

        print(f"\n--- RECORD {index + 1} ---")
        print("Keys:", list(record.keys()))
        print(json.dumps(record, ensure_ascii=False, indent=2)[:2500])
