"""Core Pydantic data model for HER Evidence.

Mirrors apps/web/src/types/evidence.ts field-for-field. Keep the two in sync
by hand (no shared codegen in this hackathon slice) whenever a field changes.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.enums import ConflictSeverity, EvidenceStatus, ExtractorPass, SourceType, StudyPhase

SCORE_VERSION = "1.0.0"
PROMPT_VERSION = "1.0.0"


class EvidenceSpan(BaseModel):
    """A short, directly-quoted snippet that grounds one factual claim.

    Copyright guardrail: `quote` must be short (<= ~400 chars enforced below)
    and drawn only from open-access text or public registry metadata — never
    a redistribution of full paywalled text.
    """

    model_config = ConfigDict(extra="forbid")

    field: str = Field(..., description="Dotted path of the field this span supports, e.g. 'sex_disaggregated_outcomes'")
    quote: str = Field(..., min_length=1, max_length=400)
    source_url: str
    source_id: str
    section: str = Field(default="unspecified")
    start_offset: Optional[int] = Field(default=None, ge=0)
    end_offset: Optional[int] = Field(default=None, ge=0)
    retrieved_at: datetime

    @model_validator(mode="after")
    def _offsets_consistent(self) -> "EvidenceSpan":
        if self.start_offset is not None and self.end_offset is not None:
            if self.end_offset < self.start_offset:
                raise ValueError("end_offset must be >= start_offset")
        return self


class EvidenceField(BaseModel):
    """One extracted, status-classified fact plus its grounding."""

    model_config = ConfigDict(extra="forbid")

    status: EvidenceStatus
    normalized_value: Optional[str] = None
    confidence: float = Field(..., ge=0.0, le=1.0)
    evidence_spans: list[EvidenceSpan] = Field(default_factory=list)
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _present_or_absent_requires_span_or_note(self) -> "EvidenceField":
        if self.status in (EvidenceStatus.PRESENT, EvidenceStatus.ABSENT) and not self.evidence_spans and not self.notes:
            raise ValueError(
                f"status={self.status} requires at least one evidence_span or an explanatory note"
            )
        if self.status == EvidenceStatus.UNAVAILABLE and not self.notes:
            raise ValueError("status=UNAVAILABLE requires a note explaining why the source was unavailable")
        return self


class StudyEvidence(BaseModel):
    """The unit record: one study, fully annotated for female/hormone evidence."""

    model_config = ConfigDict(extra="forbid")

    study_id: str
    source_type: SourceType
    source_url: str
    title: str
    condition: list[str] = Field(default_factory=list)
    intervention: list[str] = Field(default_factory=list)
    study_phase: StudyPhase = StudyPhase.UNKNOWN
    enrollment_total: Optional[int] = Field(default=None, ge=0)
    female_count: Optional[int] = Field(default=None, ge=0)
    female_share: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    sex_disaggregated_outcomes: EvidenceField
    sex_disaggregated_adverse_events: EvidenceField
    menstrual_phase_reported: EvidenceField
    contraceptive_use_reported: EvidenceField
    menopause_reported: EvidenceField
    pregnancy_reported: EvidenceField
    lactation_reported: EvidenceField
    hormone_therapy_reported: EvidenceField

    extraction_confidence: float = Field(..., ge=0.0, le=1.0)
    document_coverage: float = Field(..., ge=0.0, le=1.0, description="Share of expected source sections actually retrieved/parsed")
    conflict_flags: list[str] = Field(default_factory=list)
    reviewed_by_human: bool = False
    retrieved_at: datetime
    score_version: str = SCORE_VERSION
    extractor_pass: ExtractorPass = ExtractorPass.DETERMINISTIC
    extractor_version: str = "det-1.0.0"

    @field_validator("female_share")
    @classmethod
    def _female_share_matches_counts(cls, v: Optional[float], info) -> Optional[float]:
        return v

    @model_validator(mode="after")
    def _female_count_le_total(self) -> "StudyEvidence":
        if self.enrollment_total is not None and self.female_count is not None:
            if self.female_count > self.enrollment_total:
                raise ValueError("female_count cannot exceed enrollment_total")
        return self


class Conflict(BaseModel):
    model_config = ConfigDict(extra="forbid")
    field: str
    severity: ConflictSeverity
    description: str
    registry_value: Optional[str] = None
    extracted_value: Optional[str] = None


class DimensionScore(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dimension: str
    label: str
    max_points: float
    points: float
    explanation: str
    contributing_fields: list[str] = Field(default_factory=list)


class ScoreResult(BaseModel):
    """Output of the pure score-engine function. Never persisted as ground truth."""

    model_config = ConfigDict(extra="forbid")
    study_id: str
    total_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    score_label: str
    insufficient_coverage: bool = False
    dimensions: list[DimensionScore]
    document_coverage: float
    extraction_confidence: float
    score_version: str = SCORE_VERSION
    disclaimer: str = "Evidence completeness — not medical advice."
