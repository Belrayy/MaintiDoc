import json
import re

from pathlib import Path
from functools import lru_cache

from rank_bm25 import BM25Okapi

from maintidoc.retrieval.schemas import RetrievalResult


TOKEN_PATTERN = re.compile(
    r"[A-Za-z]+(?:[-_][A-Za-z0-9]+)*|\d+"
)


def tokenize(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text.lower())


def load_records(
    records_path: str | Path,
) -> list[dict]:

    records_path = Path(records_path)

    if not records_path.is_file():
        raise FileNotFoundError(records_path)

    records = []

    with records_path.open(
        "r",
        encoding="utf-8",
    ) as file:

        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON at line {line_number}"
                ) from exc

            records.append(record)

    return records



@lru_cache(maxsize=8)
def build_bm25_index(
    records_path: str,
    modified_time: float,
    roles: tuple[str, ...],
):
    records = load_records(records_path)

    eligible_records = [
        record
        for record in records
        if record.get("modality") in {"text", "table"}
        and isinstance(record.get("content"), str)
        and record["content"].strip()
        and set(record.get("acl_roles", [])) & set(roles)
    ]

    tokenized_corpus = [
        tokenize(record["content"])
        for record in eligible_records
    ]

    if not tokenized_corpus:
        return [], None

    return eligible_records, BM25Okapi(tokenized_corpus)


def lexical_search(
    query: str,
    records_path: str | Path,
    top_k: int = 5,
    user_roles: list[str] | None = None,
) -> list[RetrievalResult]:

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be greater than zero.")

    if not user_roles:
        return []

    records_path = Path(records_path).resolve()

    records, bm25 = build_bm25_index(
        str(records_path),
        records_path.stat().st_mtime,
        tuple(sorted(user_roles)),
    )

    if bm25 is None:
        return []

    query_tokens = tokenize(query)

    if not query_tokens:
        return []

    scores = bm25.get_scores(query_tokens)

    authorized = [
        (index, record, float(scores[index]))
        for index, record in enumerate(records)
        if set(record.get("acl_roles", [])) & set(user_roles)
    ]

    authorized.sort(
        key=lambda item: item[2],
        reverse=True,
    )

    results = []

    for rank, (index, record, score) in enumerate(
        authorized[:top_k],
        start=1,
    ):

        if score <= 0:
            continue

        results.append(
            RetrievalResult(
                source_id=record["element_id"],
                page=record["page"],
                modality=record["modality"],
                rank=rank,
                raw_score=score,
                content=record.get("content"),
                asset_path=record.get("asset_path"),
                document_id=record.get("document_id"),
                document_version=record.get("document_version"),
                figure_id=record.get("figure_id"),
            )
        )

    return results
