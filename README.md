# MaintiDoc

Plateforme documentaire multimodale pour un SAN fictif. Le dépôt contient
l'ingestion PDF, les index Qdrant, le retrieval hybride, un workflow LangGraph,
des outils MCP fictifs, une API FastAPI, Streamlit, l'évaluation et Docker.

## Installation

```powershell
uv sync
Copy-Item .env.example .env
uv run python scripts/seed_demo.py
uv run python scripts/ingest.py data/raw/Manuel_Maintenance_SAN_Projet_Integrateur.pdf
uv run pytest
```

Configurer `.env` avant utilisation. `OLLAMA_MODEL` doit correspondre à un
modèle réellement installé (`ollama list`). Aucun modèle ne doit être supposé
disponible.

Le modèle par défaut est `qwen3.5:0.8b`. Pour utiliser un autre modèle,
modifier `OLLAMA_MODEL` dans `.env`.

Sur Windows, si `ollama` n'est pas dans le `PATH` :

```powershell
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" serve
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" list
```

## Services

```powershell
docker compose up -d --build
uv run uvicorn maintidoc.api.main:app --reload
uv run streamlit run apps/streamlit_app.py
```

Qdrant est exposé uniquement sur `127.0.0.1`. Ollama reste un service hôte
accessible via `host.docker.internal`.

## Validation

```powershell
uv run ruff check .
uv run pytest -q
uv run python scripts/evaluate.py
```

## Limites

- Les données métier sont fictives et ne doivent pas être reliées à un SAN réel.
- L'authentification de démonstration exige un secret et un hash de mot de passe
  configurés dans `.env`.
- Le modèle Ollama, Qdrant et les modèles d'embedding doivent être disponibles.
- La pertinence sémantique des citations nécessite une revue humaine ou un
  vérificateur distinct; le contrôle structural ne suffit pas.
