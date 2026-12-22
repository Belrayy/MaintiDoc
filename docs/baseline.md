# Baseline mesurée

Date: 2026-12-22

## Extraction

- PDF disponible: `data/raw/Manuel_Maintenance_SAN_Projet_Integrateur.pdf`
- Pages: 9
- Records: 39
- Textes/chunks: 22
- Tableaux: 9
- Images: 8
- Extraction texte: 22 pages avec PyMuPDF

Ces nombres proviennent du manifeste et du JSONL déjà produits. Ils ne sont pas
une estimation.

## Qualité logicielle

- `uv run pytest -q`: 9 tests réussis
- `uv run ruff check src scripts apps tests`: aucune erreur
- `uv run python -m compileall -q src scripts apps`: aucune erreur

## Services externes

- Ollama: serveur démarré via
  `%LOCALAPPDATA%\Programs\Ollama\ollama.exe serve`.
- Modèles disponibles: `llama3.2:3b`, `qwen3.5:4b`.
- Test structuré: `qwen3.5:4b` a produit un JSON valide avec `think=False`.
- Docker Compose: API, Qdrant et Streamlit démarrés avec succès.
- Qdrant: collections persistantes `maintidoc_text` (31 points) et
  `maintidoc_images` (8 points).
- API: `GET /health` répond `{"status":"ok"}`.
- `/chat`: parcours Docker complet testé avec Ollama. La réponse a été
  correctement convertie en `insufficient_evidence` après rejet d'une citation
  absente du paquet de preuves.
