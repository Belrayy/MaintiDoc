import argparse
import json
from pathlib import Path

import httpx

TOKEN_PATH = Path(".maintidoc-token")


def load_token() -> str:
    if not TOKEN_PATH.is_file():
        raise RuntimeError("Connexion requise: lancer login.")
    return TOKEN_PATH.read_text(encoding="utf-8").strip()


def request(
    api: str,
    method: str,
    path: str,
    *,
    token: str | None = None,
    **kwargs,
) -> dict:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    response = httpx.request(
        method,
        f"{api.rstrip('/')}{path}",
        headers=headers,
        timeout=60,
        **kwargs,
    )
    response.raise_for_status()
    return response.json()


def main() -> None:
    parser = argparse.ArgumentParser(description="Client CLI MaintiDoc")
    parser.add_argument("--api", default="http://localhost:8000")
    subparsers = parser.add_subparsers(dest="command", required=True)

    login = subparsers.add_parser("login")
    login.add_argument("--user", required=True)
    login.add_argument("--password", required=True)

    chat = subparsers.add_parser("chat")
    chat.add_argument("question")
    chat.add_argument("--records", required=True)

    history = subparsers.add_parser("history")
    history.add_argument("equipment_id")

    tickets = subparsers.add_parser("tickets")
    tickets.add_argument("--equipment", default=None)

    draft = subparsers.add_parser("draft")
    draft.add_argument("--draft-id", required=True)
    draft.add_argument("--equipment", required=True)
    draft.add_argument("--subject", required=True)
    draft.add_argument("--description", required=True)
    draft.add_argument("--trace", required=True)

    approve = subparsers.add_parser("approve")
    approve.add_argument("draft_id")
    approve.add_argument("--trace", required=True)

    reject = subparsers.add_parser("reject")
    reject.add_argument("draft_id")
    reject.add_argument("--trace", required=True)

    commit = subparsers.add_parser("commit")
    commit.add_argument("draft_id")
    commit.add_argument("--idempotency", required=True)
    commit.add_argument("--trace", required=True)

    args = parser.parse_args()
    token = None
    if args.command != "login":
        token = load_token()

    if args.command == "login":
        data = request(
            args.api,
            "POST",
            "/auth/login",
            json={"user_id": args.user, "password": args.password},
        )
        TOKEN_PATH.write_text(data["access_token"], encoding="utf-8")
        result = {"status": "connected"}
    elif args.command == "chat":
        result = request(
            args.api,
            "POST",
            "/chat",
            token=token,
            json={"question": args.question, "records_path": args.records},
        )
    elif args.command == "history":
        result = request(
            args.api,
            "GET",
            f"/equipment/{args.equipment_id}/history",
            token=token,
        )
    elif args.command == "tickets":
        result = request(
            args.api,
            "GET",
            "/tickets/open",
            token=token,
            params={"equipment_id": args.equipment},
        )
    elif args.command == "draft":
        result = request(
            args.api,
            "POST",
            "/tickets/drafts",
            token=token,
            json={
                "draft_id": args.draft_id,
                "equipment_id": args.equipment,
                "subject": args.subject,
                "description": args.description,
                "trace_id": args.trace,
            },
        )
    elif args.command == "approve":
        result = request(
            args.api,
            "POST",
            f"/tickets/{args.draft_id}/approve",
            token=token,
            params={"trace_id": args.trace},
        )
    elif args.command == "reject":
        result = request(
            args.api,
            "POST",
            f"/tickets/{args.draft_id}/reject",
            token=token,
            params={"trace_id": args.trace},
        )
    else:
        result = request(
            args.api,
            "POST",
            f"/tickets/{args.draft_id}/commit",
            token=token,
            json={
                "idempotency_key": args.idempotency,
                "trace_id": args.trace,
            },
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
