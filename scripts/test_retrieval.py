import json
import dataclasses

from maintidoc.retrieval.semantic import semantic_search
from maintidoc.retrieval.lexical import lexical_search
from maintidoc.retrieval.visual import visual_search
from maintidoc.retrieval.hybrid import hybrid_search


RECORDS_PATH = (
    "../data/processed/doc_38078f060d3c7489/"
    "caec09fa5cadf689/records.jsonl"
)

ROLES = ["technician"]

QUERY = "Que signifie l'alarme AL-01 ?"


def display_results(title, results):

    print(f"\n{'=' * 60}")
    print(title)
    print("=" * 60)

    for result in results:

        print(
            json.dumps(
                dataclasses.asdict(result),
                indent=2,
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":

    semantic = semantic_search(
        query=QUERY,
        top_k=5,
        user_roles=ROLES,
    )

    display_results("SEMANTIC SEARCH", semantic)

    lexical = lexical_search(
        query=QUERY,
        records_path=RECORDS_PATH,
        top_k=5,
        user_roles=ROLES,
    )

    display_results("LEXICAL SEARCH", lexical)

    visual = visual_search(
        query=QUERY,
        top_k=5,
        user_roles=ROLES,
    )

    display_results("VISUAL SEARCH", visual)

    hybrid = hybrid_search(
        query=QUERY,
        records_path=RECORDS_PATH,
        top_k=10,
        user_roles=ROLES,
    )

    display_results("HYBRID SEARCH", hybrid)
