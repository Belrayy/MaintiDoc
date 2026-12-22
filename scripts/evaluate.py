from maintidoc.evaluation.runner import evaluate_questions
from maintidoc.retrieval.semantic import semantic_search


def search(question: str):
    return semantic_search(question, top_k=10, user_roles=["technician"])


print(evaluate_questions("data/evaluation/questions.jsonl", search))
