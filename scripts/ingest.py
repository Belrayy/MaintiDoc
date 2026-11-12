import argparse
import json
from pathlib import Path

from maintidoc.ingestion.pipeline import process_pdf

parser = argparse.ArgumentParser()
parser.add_argument("pdf", help="Chemin vers le PDF à ingérer")
parser.add_argument("--output", default="data/processed")
parser.add_argument("--force", action="store_true")
parser.add_argument("--no-ocr", action="store_true")
args = parser.parse_args()

result = process_pdf(
    Path(args.pdf),
    output_dir=args.output,
    force=args.force,
    ocr_enabled=not args.no_ocr,
)
print(json.dumps(result, ensure_ascii=False, indent=2))
