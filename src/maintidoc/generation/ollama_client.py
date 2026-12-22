import json

import ollama

from maintidoc.config import settings
from maintidoc.generation.prompts import build_messages
from maintidoc.schemas import AnswerResponse


def generate_answer(question: str, evidence: list[dict]) -> AnswerResponse:
    client = ollama.Client(host=settings.ollama_host)
    response = client.chat(
        model=settings.ollama_model,
        messages=build_messages(question, evidence),
        format=AnswerResponse.model_json_schema(),
        think=False,
        options={"temperature": 0},
    )
    content = response.message.content
    if not content:
        raise RuntimeError("Ollama a renvoyé une réponse vide.")
    data = json.loads(content)
    return AnswerResponse.model_validate(data)
