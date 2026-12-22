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

## CUDA / GPU

`MAINTIDOC_DEVICE=auto` utilise CUDA dès qu'une GPU NVIDIA est disponible,
sinon il revient automatiquement à `cpu`. Pour imposer CUDA:

```dotenv
MAINTIDOC_DEVICE=cuda
```

Une valeur `cuda` explicite échoue clairement si aucune GPU CUDA n'est
disponible. Vérifier la sélection:

```powershell
uv run python -c "import torch; from maintidoc.config import resolve_device, settings; print(torch.cuda.is_available(), resolve_device(settings.maintidoc_device))"
```

Pour Docker avec NVIDIA Container Toolkit:

```powershell
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build
```

Le mode GPU active CUDA uniquement pour le service `api`. Le service `mcp`
reste léger et utilise la base SQLite fictive. Vérifier l'accès GPU dans
le conteneur:

```powershell
docker compose -f docker-compose.yml -f docker-compose.gpu.yml exec api `
  python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

Sur Docker Desktop Windows, activer l'utilisation GPU WSL2 et vérifier
`nvidia-smi` dans le terminal WSL. Le pilote NVIDIA doit être installé sur
l'hôte; les paquets CUDA sont fournis par les dépendances PyTorch.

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

## Sécurité

- Les rôles sont validés côté serveur et les jetons HMAC sont vérifiés.
- Les chemins `records_path` et les assets sont confinés à `data/processed`.
- Les sources sont filtrées selon les ACL du document.
- Les uploads sont limités à un PDF valide et les rôles ACL sont contrôlés.
- Les preuves PDF sont traitées comme des données non fiables dans le prompt.
- Toute création de ticket exige une approbation humaine vérifiée.

## Client CLI

Le client en ligne de commande remplace Telegram/Discord pour la démonstration:

```powershell
uv run python scripts/cli.py --api http://localhost:8000 login --user demo --password <mot-de-passe>
uv run python scripts/cli.py chat "Que signifie le voyant orange ?" --records data/processed/doc_38078f060d3c7489/caec09fa5cadf689/records.jsonl
uv run python scripts/cli.py history EQ-001
uv run python scripts/cli.py tickets --equipment EQ-001
uv run python scripts/cli.py draft --draft-id draft-1 --equipment EQ-001 --subject "Alerte" --description "Contrôle requis" --trace cli
uv run python scripts/cli.py approve draft-1 --trace cli
uv run python scripts/cli.py commit draft-1 --idempotency cli-1 --trace cli
```

Le jeton est enregistré dans `.maintidoc-token`, ignoré par Git.

Le service MCP est disponible sur `127.0.0.1:8001/mcp`. La route API
`GET /health/gpu` indique si CUDA est disponible dans le conteneur.

Le script d'évaluation exécute E0 à E4 et écrit les mesures dans MLflow
(tracking local `mlruns`). Les questions annotées sont dans
`data/evaluation/questions.jsonl`.

Les routes `/sources/{source_id}`, `/documents/ingest`,
`/equipment/{id}/history`, `/tickets/open` et `/tickets/{draft_id}/commit`
sont protégées par le jeton et les rôles. Les chemins de sources sont limités
au répertoire `data/processed`.

## Limites

- Les données métier sont fictives et ne doivent pas être reliées à un SAN réel.
- L'authentification de démonstration exige un secret et un hash de mot de passe
  configurés dans `.env`.
- Le modèle Ollama, Qdrant et les modèles d'embedding doivent être disponibles.
- La pertinence sémantique des citations nécessite une revue humaine ou un
  vérificateur distinct; le contrôle structural ne suffit pas.
