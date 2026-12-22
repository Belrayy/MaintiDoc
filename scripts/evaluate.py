from maintidoc.evaluation.runner import evaluate_experiments, log_experiments
from maintidoc.retrieval.hybrid import hybrid_search
from maintidoc.retrieval.semantic import semantic_search

RECORDS_PATH = (
    "data/processed/doc_38078f060d3c7489/"
    "caec09fa5cadf689/records.jsonl"
)


def search_e0(question: str):
    return semantic_search(question, top_k=10, user_roles=["technician"])


def search_e1(question: str):
    return hybrid_search(
        question,
        RECORDS_PATH,
        top_k=10,
        user_roles=["technician"],
        include_lexical=False,
        rerank=False,
    )


def search_e2(question: str):
    return hybrid_search(
        question,
        RECORDS_PATH,
        top_k=10,
        user_roles=["technician"],
        rerank=False,
    )


def search_e3(question: str):
    return hybrid_search(
        question,
        RECORDS_PATH,
        top_k=10,
        user_roles=["technician"],
        rerank=True,
    )


def search_e4(question: str):
    return hybrid_search(
        question,
        RECORDS_PATH,
        top_k=10,
        user_roles=["technician"],
        semantic_top_k=20,
        lexical_top_k=20,
        visual_top_k=10,
        rerank=True,
    )


experiments = evaluate_experiments(
    "data/evaluation/questions.jsonl",
    {
        "E0_dense": search_e0,
        "E1_dense_visual_rrf": search_e1,
        "E2_hybrid_rrf": search_e2,
        "E3_hybrid_rerank": search_e3,
        "E4_hybrid_rerank_wide": search_e4,
    },
)
print(experiments)
log_experiments(
    experiments,
    parameters={
        "records_path": RECORDS_PATH,
        "user_roles": "technician",
    },
)
