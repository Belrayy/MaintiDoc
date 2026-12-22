from dataclasses import asdict, dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ExtractedRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str
    document_sha256: str
    document_version: str
    source_path: str
    element_id: str
    modality: str
    page: int = Field(ge=1)
    content: str = ""
    asset_path: str | None = None
    figure_id: str | None = None
    acl_roles: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str
    document_sha256: str
    document_version: str
    source_path: str
    page_count: int = Field(ge=0)
    status: str
    records_file: str
    artifacts: list[dict[str, str]]
    errors: list[str] = Field(default_factory=list)


class Citation(BaseModel):
    source_id: str
    document_id: str
    page: int = Field(ge=1)
    excerpt: str = ""


class AnswerResponse(BaseModel):
    status: Literal["answer", "clarification", "insufficient_evidence"]
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    clarification_question: str | None = None


class EvidencePacket(BaseModel):
    query: str
    evidence: list[dict[str, Any]]
    max_images: int = Field(default=2, ge=0)


@dataclass
class RetrievalResult:
    source_id: str
    page: int
    modality: str
    rank: int
    raw_score: float
    content: str | None = None
    asset_path: str | None = None
    document_id: str | None = None
    document_version: str | None = None
    figure_id: str | None = None
    fusion_score: float | None = None

    def to_dict(self) -> dict:
        return asdict(self)
