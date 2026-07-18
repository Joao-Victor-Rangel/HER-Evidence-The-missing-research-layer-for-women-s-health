"""Strict enums for HER Evidence.

All enums are closed vocabularies. Unknown values must fail Pydantic
validation rather than silently becoming free-text strings.
"""
from __future__ import annotations

from enum import Enum


class EvidenceStatus(str, Enum):
    """The five states every extracted field must be classified into.

    UNAVAILABLE (we could not check because the source was inaccessible) is
    never the same as NOT_REPORTED (we checked and the source is silent).
    Conflating the two silently converts "we don't know" into "no evidence",
    which is a scientific-integrity bug, not a UI nuance.
    """

    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    NOT_REPORTED = "NOT_REPORTED"
    UNAVAILABLE = "UNAVAILABLE"
    UNCERTAIN = "UNCERTAIN"


class SourceType(str, Enum):
    CLINICAL_TRIALS_GOV = "CLINICAL_TRIALS_GOV"
    PUBMED = "PUBMED"
    OPENFDA = "OPENFDA"
    OTHER = "OTHER"


class StudyPhase(str, Enum):
    NA = "NA"
    EARLY_PHASE1 = "EARLY_PHASE1"
    PHASE1 = "PHASE1"
    PHASE1_PHASE2 = "PHASE1_PHASE2"
    PHASE2 = "PHASE2"
    PHASE2_PHASE3 = "PHASE2_PHASE3"
    PHASE3 = "PHASE3"
    PHASE4 = "PHASE4"
    UNKNOWN = "UNKNOWN"


class ExtractorPass(str, Enum):
    DETERMINISTIC = "DETERMINISTIC"
    LLM = "LLM"
    LLM_VERIFIED = "LLM_VERIFIED"


class ConflictSeverity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class Dimension(str, Enum):
    """Score-engine dimensions. Keys must match scoring.DIMENSION_WEIGHTS."""

    FEMALE_REPRESENTATION = "FEMALE_REPRESENTATION"
    SEX_DISAGGREGATED_OUTCOMES = "SEX_DISAGGREGATED_OUTCOMES"
    SEX_DISAGGREGATED_ADVERSE_EVENTS = "SEX_DISAGGREGATED_ADVERSE_EVENTS"
    HORMONAL_CONTEXT = "HORMONAL_CONTEXT"
    PREGNANCY_LACTATION_MENOPAUSE_CONTEXT = "PREGNANCY_LACTATION_MENOPAUSE_CONTEXT"
    TRACEABILITY_AND_RECENCY = "TRACEABILITY_AND_RECENCY"
