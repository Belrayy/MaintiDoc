from dataclasses import asdict, dataclass
from typing import Optional


@dataclass
class RetrievalResult:
    source_id: str
    page: int
    modality: str
    rank: int
    raw_score: float
    content: Optional[str] = None
    asset_path: Optional[str] = None
    document_id: Optional[str] = None
    document_version: Optional[str] = None
    figure_id: Optional[str] = None
    fusion_score: Optional[float] = None

    def to_dict(self) -> dict:
        return asdict(self)