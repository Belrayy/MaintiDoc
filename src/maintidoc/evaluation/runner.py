import json
from pathlib import Path

from maintidoc.evaluation.metrics import mrr_at_k, ndcg_at_k, recall_at_k


def evaluate_questions(
    questions_path: str | Path,
    search,
) -> dict[str, float]:
    results = {"recall_at_5": 0.0, "ndcg_at_5": 0.0, "mrr_at_10": 0.0}
    count = 0
    with Path(questions_path).open(encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            question = json.loads(line)
            ranked = [item.source_id for item in search(question["question"])]
            relevant = set(question["relevant_element_ids"])
            relevance = {
                source_id: 1
                for source_id in relevant
            }
            results["recall_at_5"] += recall_at_k(ranked, relevant, 5)
            results["ndcg_at_5"] += ndcg_at_k(ranked, relevance, 5)
            results["mrr_at_10"] += mrr_at_k(ranked, relevant, 10)
            count += 1
    if count:
        results = {name: value / count for name, value in results.items()}
    return results


def evaluate_experiments(
    questions_path: str | Path,
    searchers: dict[str, object],
) -> dict[str, dict[str, float]]:
    return {
        name: evaluate_questions(questions_path, search)
        for name, search in searchers.items()
    }


def log_experiments(
    experiments: dict[str, dict[str, float]],
    *,
    parameters: dict[str, object] | None = None,
) -> None:
    import mlflow

    mlflow.set_experiment("MaintiDoc")
    for name, metrics in experiments.items():
        with mlflow.start_run(run_name=name):
            if parameters:
                mlflow.log_params(parameters)
            mlflow.log_metrics(metrics)
