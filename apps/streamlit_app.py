import httpx
import streamlit as st

st.set_page_config(page_title="MaintiDoc", page_icon="🛠")
st.title("MaintiDoc")
api_url = st.sidebar.text_input("API", "http://localhost:8000")
token = st.sidebar.text_input("Jeton", type="password")
question = st.text_area("Question")

if st.button("Envoyer") and question:
    try:
        response = httpx.post(
            f"{api_url}/chat",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "question": question,
                "records_path": "data/processed/doc_38078f060d3c7489/"
                "caec09fa5cadf689/records.jsonl",
            },
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        st.write(data.get("answer", ""))
        st.json(data)
    except httpx.HTTPError as exc:
        st.error(f"API indisponible: {exc}")
