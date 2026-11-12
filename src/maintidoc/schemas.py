from typing import Any, Literal
from pydantic import BaseModel, Field

Modality = Literal["text", "table", "image"]

class ExtractedRecord(BaseModel):
    document_id: str
    document_sha256: str
    document_version: str
    source_path: str
    element_id: str
    modality: Modality
    page: int
    content: str = ""
    asset_path: str | None = None
    figure_id: str | None = None
    acl_roles: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

class DocumentManifest(BaseModel):
    document_id: str
    document_sha256: str
    document_version: str
    source_path: str
    page_count: int
    status: Literal["processed", "unchanged", "error"]
    records_file: str | None = None
    artifacts: list[dict[str, Any]] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
