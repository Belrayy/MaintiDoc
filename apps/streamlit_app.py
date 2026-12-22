import httpx
import streamlit as st

st.set_page_config(page_title="MaintiDoc", page_icon="🛠", layout="wide")
st.title("MaintiDoc")

api_url = st.sidebar.text_input("API", "http://localhost:8000").rstrip("/")
records_path = st.sidebar.text_input(
    "Records JSONL",
    "data/processed/doc_38078f060d3c7489/"
    "caec09fa5cadf689/records.jsonl",
)


def headers() -> dict[str, str]:
    token = st.session_state.get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def api_call(method: str, path: str, **kwargs):
    response = httpx.request(
        method,
        f"{api_url}{path}",
        headers=headers(),
        timeout=60,
        **kwargs,
    )
    response.raise_for_status()
    return response.json()


with st.sidebar:
    st.subheader("Connexion")
    user_id = st.text_input("Utilisateur", "demo")
    password = st.text_input("Mot de passe", type="password")
    if st.button("Se connecter"):
        try:
            data = api_call(
                "POST",
                "/auth/login",
                json={"user_id": user_id, "password": password},
            )
            st.session_state["token"] = data["access_token"]
            st.success("Connecté")
        except httpx.HTTPError as exc:
            st.error(f"Connexion impossible: {exc}")

tab_chat, tab_business, tab_ticket = st.tabs(
    ["Chat", "Historique / tickets", "Brouillon ticket"]
)

with tab_chat:
    question = st.text_area("Question")
    if st.button("Envoyer") and question:
        try:
            data = api_call(
                "POST",
                "/chat",
                json={"question": question, "records_path": records_path},
            )
            st.write(data.get("answer", ""))
            st.json(data)
            for citation in data.get("citations", []):
                source_id = citation.get("source_id")
                if source_id:
                    source_url = (
                        f"{api_url}/sources/{source_id}"
                        f"?records_path={records_path}"
                    )
                    source_response = httpx.get(
                        source_url,
                        headers=headers(),
                        timeout=60,
                    )
                    source_response.raise_for_status()
                    st.download_button(
                        f"Télécharger {source_id}",
                        source_response.content,
                        file_name=source_id,
                    )
        except httpx.HTTPError as exc:
            st.error(f"API indisponible: {exc}")

with tab_business:
    equipment_id = st.text_input("Equipment ID", "EQ-001")
    col_history, col_tickets = st.columns(2)
    with col_history:
        if st.button("Afficher l'historique"):
            try:
                st.json(api_call(
                    "GET",
                    f"/equipment/{equipment_id}/history",
                ))
            except httpx.HTTPError as exc:
                st.error(str(exc))
    with col_tickets:
        if st.button("Afficher les tickets ouverts"):
            try:
                st.json(api_call(
                    "GET",
                    "/tickets/open",
                    params={"equipment_id": equipment_id},
                ))
            except httpx.HTTPError as exc:
                st.error(str(exc))

with tab_ticket:
    draft_id = st.text_input("Draft ID", "draft-demo")
    ticket_equipment = st.text_input("Équipement", "EQ-001")
    subject = st.text_input("Sujet", "Alerte SAN")
    description = st.text_area("Description")
    trace_id = st.text_input("Trace ID", "streamlit-demo")
    if st.button("Créer le brouillon"):
        try:
            st.json(api_call(
                "POST",
                "/tickets/drafts",
                json={
                    "draft_id": draft_id,
                    "equipment_id": ticket_equipment,
                    "subject": subject,
                    "description": description,
                    "trace_id": trace_id,
                },
            ))
        except httpx.HTTPError as exc:
            st.error(str(exc))
    col_approve, col_reject, col_commit = st.columns(3)
    with col_approve:
        if st.button("Approuver"):
            try:
                st.json(api_call(
                    "POST",
                    f"/tickets/{draft_id}/approve",
                    params={"trace_id": trace_id},
                ))
            except httpx.HTTPError as exc:
                st.error(str(exc))
    with col_reject:
        if st.button("Refuser"):
            try:
                st.json(api_call(
                    "POST",
                    f"/tickets/{draft_id}/reject",
                    params={"trace_id": trace_id},
                ))
            except httpx.HTTPError as exc:
                st.error(str(exc))
    with col_commit:
        idempotency_key = st.text_input("Clé d'idempotence", "ticket-demo")
        if st.button("Créer le ticket"):
            try:
                st.json(api_call(
                    "POST",
                    f"/tickets/{draft_id}/commit",
                    json={
                        "idempotency_key": idempotency_key,
                        "trace_id": trace_id,
                    },
                ))
            except httpx.HTTPError as exc:
                st.error(str(exc))
