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

- `uv run pytest -q`: 12 tests réussis
- `uv run ruff check src scripts apps tests`: 16 erreurs d'import/variables
  inutilisées encore présentes
- `uv run python -m compileall -q src scripts apps`: aucune erreur

## Services externes

- Ollama: serveur démarré via
  `%LOCALAPPDATA%\Programs\Ollama\ollama.exe serve`.
- Modèles disponibles: `llama3.2:3b`, `qwen3.5:4b`, `qwen3.5:0.8b`.
- Test structuré: `qwen3.5:0.8b` produit un JSON valide avec `think=False`.
- Test agent: `run_agent` termine avec `qwen3.5:0.8b`; le modèle produit
  une abstention structurée sans problème de citation. Une citation
  incohérente déclenche toujours l'abstention contrôlée prévue.
- Docker Compose: API, Qdrant et Streamlit démarrés avec succès.
- Qdrant: collections persistantes `maintidoc_text` (31 points) et
  `maintidoc_images` (8 points).
- API: `GET /health` répond `{"status":"ok"}`.
- `/chat`: parcours Docker complet testé avec Ollama. La réponse a été
  correctement convertie en `insufficient_evidence` après rejet d'une citation
  absente du paquet de preuves.

### Activer `qwen3.5:0.8b` sous Windows

1. Ouvrir un terminal PowerShell et démarrer Ollama:

   ```powershell
   & "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" serve
   ```

2. Dans un second terminal, vérifier que le modèle est installé:

   ```powershell
   & "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" list
   ```

   La liste doit contenir `qwen3.5:0.8b`.

3. Vérifier que `.env` contient:

   ```dotenv
   OLLAMA_HOST=http://localhost:11434
   OLLAMA_MODEL=qwen3.5:0.8b
   ```

4. Relancer le test:

   ```powershell
   uv run python -c "from maintidoc.generation.ollama_client import generate_answer; print(generate_answer('Question de test ?', []).model_dump_json())"
   ```

Si `ollama.exe serve` affiche « existing instance found » ou si le port 11434
est refusé, fermer l'application Ollama puis relancer `serve`. Ne pas utiliser
`ollama pull` tant que `ollama list` ne confirme pas que le modèle manque.
