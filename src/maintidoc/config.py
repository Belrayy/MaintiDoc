import torch
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def resolve_device(requested: str | None = None) -> str:
    requested = (requested or "auto").lower()
    if requested == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if requested.startswith("cuda") and not torch.cuda.is_available():
        raise RuntimeError(
            "CUDA a été demandé mais aucune GPU CUDA n'est disponible."
        )
    return requested


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    maintidoc_device: str = "auto"
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:0.8b"
    text_collection: str = "maintidoc_text"
    image_collection: str = "maintidoc_images"
    top_k: int = 10
    auth_secret: str = Field(default="", validation_alias="MAINTIDOC_AUTH_SECRET")
    demo_password_hash: str = ""
    demo_users_json: str = ""
    demo_db_path: str = "data/demo/maintidoc.db"
    mcp_url: str = "http://localhost:8001/mcp"
    processed_dir: str = "data/processed"
    langgraph_db_path: str = "data/checkpoints.sqlite"
    reranker_model: str = "BAAI/bge-reranker-v2-m3"
    reranker_enabled: bool = True
    reranker_threshold: float = 0.0
    citation_similarity_threshold: float = 0.35
    max_upload_bytes: int = 50_000_000
    rate_limit_requests: int = 60
    rate_limit_window_seconds: float = 60.0
    audit_log_path: str = "data/audit.jsonl"


settings = Settings()
