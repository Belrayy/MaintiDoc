from maintidoc.generation import ollama_client


def test_generate_answer_disables_thinking(monkeypatch):
    captured = {}

    class FakeClient:
        def __init__(self, host):
            captured["host"] = host

        def chat(self, **kwargs):
            captured.update(kwargs)

            class Message:
                content = (
                    '{"status":"insufficient_evidence","answer":"Pas de preuve.",'
                    '"citations":[],"uncertainties":[],"clarification_question":null}'
                )

            class Response:
                message = Message()

            return Response()

    monkeypatch.setattr(ollama_client.ollama, "Client", FakeClient)
    answer = ollama_client.generate_answer("Question ?", [])

    assert answer.status == "insufficient_evidence"
    assert captured["think"] is False
