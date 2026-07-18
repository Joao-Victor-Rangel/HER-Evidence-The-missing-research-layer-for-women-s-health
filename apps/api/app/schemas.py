"""API request/response envelopes, kept separate from the core domain model
(app/models.py) so the wire contract can evolve independently."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models import ScoreResult, StudyEvidence


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    error: str
    detail: str
    request_id: Optional[str] = None


class StudyWithScore(BaseModel):
    model_config = ConfigDict(extra="forbid")
    study: StudyEvidence
    score: ScoreResult


class SearchResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    results: list[StudyWithScore]
    total: int
    limit: int
    offset: int
    query: dict


class DimensionAggregate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dimension: str
    label: str
    avg_points: float
    max_points: float
    avg_completeness_pct: float
    present_count: int
    not_reported_count: int
    unavailable_count: int
    study_count: int


class EntitySummaryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    entity_type: str
    entity_name: str
    study_count: int
    avg_score: Optional[float]
    insufficient_coverage_count: int
    dimensions: list[DimensionAggregate]
    study_ids: list[str]
    disclaimer: str = "Evidence completeness — not medical advice."


class GapCell(BaseModel):
    model_config = ConfigDict(extra="forbid")
    condition: str
    dimension: str
    label: str
    avg_completeness_pct: float
    study_count: int


class GapMapResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cells: list[GapCell]
    conditions: list[str]
    dimensions: list[str]
    disclaimer: str = "Evidence completeness — not medical advice. Low values indicate reporting gaps, not evidence of safety or absence of effect."


class ExtractRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    study_id: str
    use_llm: bool = False


class ExtractResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    study: StudyEvidence
    score: ScoreResult
    used_llm: bool
    llm_available: bool
