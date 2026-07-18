"""Female Evidence Completeness Score engine.

Pure, deterministic, versioned. This score measures how much sex-specific
and hormone-context evidence was reported for a study - it is a research
completeness metric only, never a safety, efficacy, diagnostic, treatment,
or prescribing signal.

Dimension maxima sum to exactly 100 (enforced by a unit test).
"""
from __future__ import annotations

from app.enums import EvidenceStatus
from app.models import DimensionScore, ScoreResult, StudyEvidence, SCORE_VERSION

DIMENSION_WEIGHTS: dict[str, tuple[str, float]] = {
    "FEMALE_REPRESENTATION": ("Female representation measurable", 20.0),
    "SEX_DISAGGREGATED_OUTCOMES": ("Sex-disaggregated outcomes", 25.0),
    "SEX_DISAGGREGATED_ADVERSE_EVENTS": ("Sex-disaggregated adverse events", 15.0),
    "HORMONAL_CONTEXT": ("Hormonal context", 20.0),
    "PREGNANCY_LACTATION_MENOPAUSE_CONTEXT": ("Pregnancy / lactation / menopause context", 10.0),
    "TRACEABILITY_AND_RECENCY": ("Traceability and recency", 10.0),
}

assert abs(sum(w for _, w in DIMENSION_WEIGHTS.values()) - 100.0) < 1e-9

MIN_COVERAGE_FOR_SCORE = 0.15
INSUFFICIENT_COVERAGE_LABEL = "insufficient coverage"


def _field_points(status: EvidenceStatus, present_pts: float, absent_pts: float, uncertain_pts: float) -> float:
    if status == EvidenceStatus.PRESENT:
        return present_pts
    if status == EvidenceStatus.ABSENT:
        return absent_pts
    if status == EvidenceStatus.UNCERTAIN:
        return uncertain_pts
    # NOT_REPORTED and UNAVAILABLE both score 0 on "was this reported" dimensions,
    # but they are never conflated: UNAVAILABLE keeps its own note/flag upstream
    # and is surfaced separately via document_coverage, not silently zeroed out
    # as if the question had been asked and answered "no".
    return 0.0


def _female_representation_score(study: StudyEvidence, max_points: float) -> DimensionScore:
    key = "FEMALE_REPRESENTATION"
    label, _ = DIMENSION_WEIGHTS[key]
    if study.female_share is not None:
        points = max_points
        explanation = f"Female share of enrollment is measurable ({study.female_share:.0%})."
    elif study.enrollment_total is not None:
        points = max_points * 0.15
        explanation = "Total enrollment is known but sex breakdown is not derivable from registry metadata."
    else:
        points = 0.0
        explanation = "Neither enrollment total nor female share could be determined."
    return DimensionScore(
        dimension=key, label=label, max_points=max_points, points=round(points, 2),
        explanation=explanation, contributing_fields=["enrollment_total", "female_count", "female_share"],
    )


def _binary_field_dimension(key: str, study: StudyEvidence, field_names: list[str], max_points: float) -> DimensionScore:
    label, _ = DIMENSION_WEIGHTS[key]
    per_field = max_points / len(field_names)
    total = 0.0
    reported = []
    for name in field_names:
        field = getattr(study, name)
        pts = _field_points(field.status, per_field, per_field * 0.3, per_field * 0.5)
        total += pts
        if field.status == EvidenceStatus.PRESENT:
            reported.append(name)
    if reported:
        explanation = f"Reported for: {', '.join(reported)}."
    else:
        explanation = "Not reported as present for any field in this dimension."
    return DimensionScore(
        dimension=key, label=label, max_points=max_points, points=round(total, 2),
        explanation=explanation, contributing_fields=field_names,
    )


def _traceability_score(study: StudyEvidence, max_points: float) -> DimensionScore:
    key = "TRACEABILITY_AND_RECENCY"
    label, _ = DIMENSION_WEIGHTS[key]
    coverage_component = max_points * 0.6 * study.document_coverage
    confidence_component = max_points * 0.4 * study.extraction_confidence
    points = coverage_component + confidence_component
    explanation = (
        f"Document coverage {study.document_coverage:.0%}, extraction confidence {study.extraction_confidence:.0%}."
    )
    return DimensionScore(
        dimension=key, label=label, max_points=max_points, points=round(points, 2),
        explanation=explanation, contributing_fields=["document_coverage", "extraction_confidence", "retrieved_at"],
    )


def score_study(study: StudyEvidence) -> ScoreResult:
    """Compute the Female Evidence Completeness Score for one study.

    Returns a ScoreResult with total_score=None and insufficient_coverage=True
    when document_coverage is too low to defend a precise 0-100 number, per
    the guardrail against false precision.
    """
    dims: list[DimensionScore] = []

    dims.append(_female_representation_score(study, DIMENSION_WEIGHTS["FEMALE_REPRESENTATION"][1]))
    dims.append(_binary_field_dimension(
        "SEX_DISAGGREGATED_OUTCOMES", study, ["sex_disaggregated_outcomes"],
        DIMENSION_WEIGHTS["SEX_DISAGGREGATED_OUTCOMES"][1],
    ))
    dims.append(_binary_field_dimension(
        "SEX_DISAGGREGATED_ADVERSE_EVENTS", study, ["sex_disaggregated_adverse_events"],
        DIMENSION_WEIGHTS["SEX_DISAGGREGATED_ADVERSE_EVENTS"][1],
    ))
    dims.append(_binary_field_dimension(
        "HORMONAL_CONTEXT", study,
        ["menstrual_phase_reported", "contraceptive_use_reported", "hormone_therapy_reported"],
        DIMENSION_WEIGHTS["HORMONAL_CONTEXT"][1],
    ))
    dims.append(_binary_field_dimension(
        "PREGNANCY_LACTATION_MENOPAUSE_CONTEXT", study,
        ["pregnancy_reported", "lactation_reported", "menopause_reported"],
        DIMENSION_WEIGHTS["PREGNANCY_LACTATION_MENOPAUSE_CONTEXT"][1],
    ))
    dims.append(_traceability_score(study, DIMENSION_WEIGHTS["TRACEABILITY_AND_RECENCY"][1]))

    raw_total = sum(d.points for d in dims)

    if study.document_coverage < MIN_COVERAGE_FOR_SCORE:
        return ScoreResult(
            study_id=study.study_id,
            total_score=None,
            score_label=INSUFFICIENT_COVERAGE_LABEL,
            insufficient_coverage=True,
            dimensions=dims,
            document_coverage=study.document_coverage,
            extraction_confidence=study.extraction_confidence,
            score_version=SCORE_VERSION,
        )

    total = max(0.0, min(100.0, round(raw_total, 2)))
    if total >= 70:
        label = "substantial evidence coverage"
    elif total >= 40:
        label = "partial evidence coverage"
    else:
        label = "minimal evidence coverage"

    return ScoreResult(
        study_id=study.study_id,
        total_score=total,
        score_label=label,
        insufficient_coverage=False,
        dimensions=dims,
        document_coverage=study.document_coverage,
        extraction_confidence=study.extraction_confidence,
        score_version=SCORE_VERSION,
    )
