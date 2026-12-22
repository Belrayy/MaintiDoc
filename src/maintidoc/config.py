from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
import torch


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    maintidoc_device: str = "cuda" if torch.cuda.is_available() else "cpu"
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


settings = Settings()
