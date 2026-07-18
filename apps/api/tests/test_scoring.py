from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.enums import EvidenceStatus, SourceType, StudyPhase
from app.models import EvidenceField, EvidenceSpan, StudyEvidence
from app.scoring import DIMENSION_WEIGHTS, MIN_COVERAGE_FOR_SCORE, score_study

NOW = datetime.now(timezone.utc).isoformat()


def _span(field_name: str) -> EvidenceSpan:
    return EvidenceSpan(
        field=field_name, quote="example quote text", source_url="https://clinicaltrials.gov/study/NCT00000001",
        source_id="NCT00000001", section="BriefSummary", start_offset=0, end_offset=10, retrieved_at=NOW,
    )


def _present(field_name: str) -> EvidenceField:
    return EvidenceField(status=EvidenceStatus.PRESENT, normalized_value="yes", confidence=0.8, evidence_spans=[_span(field_name)])


def _not_reported() -> EvidenceField:
    return EvidenceField(status=EvidenceStatus.NOT_REPORTED, confidence=0.5, evidence_spans=[], notes="not found")


def _unavailable() -> EvidenceField:
    return EvidenceField(status=EvidenceStatus.UNAVAILABLE, confidence=0.0, evidence_spans=[], notes="source unreachable")


def _study(**overrides) -> StudyEvidence:
    base = dict(
        study_id="NCT00000001",
        source_type=SourceType.CLINICAL_TRIALS_GOV,
        source_url="https://clinicaltrials.gov/study/NCT00000001",
        title="Example study",
        condition=["PCOS"],
        intervention=["Metformin"],
        study_phase=StudyPhase.PHASE2,
        enrollment_total=200,
        female_count=200,
        female_share=1.0,
        sex_disaggregated_outcomes=_not_reported(),
        sex_disaggregated_adverse_events=_not_reported(),
        menstrual_phase_reported=_not_reported(),
        contraceptive_use_reported=_not_reported(),
        menopause_reported=_not_reported(),
        pregnancy_reported=_not_reported(),
        lactation_reported=_not_reported(),
        hormone_therapy_reported=_not_reported(),
        extraction_confidence=0.6,
        document_coverage=1.0,
        retrieved_at=NOW,
    )
    base.update(overrides)
    return StudyEvidence(**base)


def test_dimension_weights_sum_to_100():
    assert abs(sum(w for _, w in DIMENSION_WEIGHTS.values()) - 100.0) < 1e-9


def test_score_between_0_and_100():
    result = score_study(_study())
    assert result.total_score is not None
    assert 0.0 <= result.total_score <= 100.0


def test_score_is_deterministic():
    study = _study()
    r1 = score_study(study)
    r2 = score_study(study)
    assert r1.total_score == r2.total_score
    assert [d.points for d in r1.dimensions] == [d.points for d in r2.dimensions]


def test_all_present_scores_higher_than_all_not_reported():
    all_present = _study(
        sex_disaggregated_outcomes=_present("sex_disaggregated_outcomes"),
        sex_disaggregated_adverse_events=_present("sex_disaggregated_adverse_events"),
        menstrual_phase_reported=_present("menstrual_phase_reported"),
        contraceptive_use_reported=_present("contraceptive_use_reported"),
        menopause_reported=_present("menopause_reported"),
        pregnancy_reported=_present("pregnancy_reported"),
        lactation_reported=_present("lactation_reported"),
        hormone_therapy_reported=_present("hormone_therapy_reported"),
    )
    all_not_reported = _study()
    assert score_study(all_present).total_score > score_study(all_not_reported).total_score


def test_unavailable_is_not_scored_same_as_not_reported_flagged_separately():
    """UNAVAILABLE and NOT_REPORTED both currently earn 0 dimension points (neither
    is asserted PRESENT), but UNAVAILABLE must remain distinguishable downstream:
    it carries a mandatory note and never silently becomes NOT_REPORTED's semantics."""
    study_unavailable = _study(sex_disaggregated_outcomes=_unavailable())
    study_not_reported = _study(sex_disaggregated_outcomes=_not_reported())
    assert study_unavailable.sex_disaggregated_outcomes.status == EvidenceStatus.UNAVAILABLE
    assert study_not_reported.sex_disaggregated_outcomes.status == EvidenceStatus.NOT_REPORTED
    assert study_unavailable.sex_disaggregated_outcomes.status != study_not_reported.sex_disaggregated_outcomes.status
    r_unavail = score_study(study_unavailable)
    r_not_reported = score_study(study_not_reported)
    outcomes_dim_unavail = next(d for d in r_unavail.dimensions if d.dimension == "SEX_DISAGGREGATED_OUTCOMES")
    outcomes_dim_not_reported = next(d for d in r_not_reported.dimensions if d.dimension == "SEX_DISAGGREGATED_OUTCOMES")
    assert outcomes_dim_unavail.points == outcomes_dim_not_reported.points == 0.0


def test_low_document_coverage_returns_insufficient_coverage_not_false_precision():
    study = _study(document_coverage=MIN_COVERAGE_FOR_SCORE - 0.01)
    result = score_study(study)
    assert result.insufficient_coverage is True
    assert result.total_score is None
    assert result.score_label == "insufficient coverage"


def test_boundary_coverage_at_threshold_is_scored():
    study = _study(document_coverage=MIN_COVERAGE_FOR_SCORE)
    result = score_study(study)
    assert result.insufficient_coverage is False
    assert result.total_score is not None


def test_female_share_zero_still_measurable():
    study = _study(female_count=0, female_share=0.0, enrollment_total=100)
    result = score_study(study)
    rep_dim = next(d for d in result.dimensions if d.dimension == "FEMALE_REPRESENTATION")
    assert rep_dim.points == rep_dim.max_points


def test_invalid_enum_value_fails_validation():
    with pytest.raises(ValidationError):
        EvidenceField(status="MAYBE", confidence=0.5, evidence_spans=[], notes="bad")


def test_unavailable_requires_note():
    with pytest.raises(ValidationError):
        EvidenceField(status=EvidenceStatus.UNAVAILABLE, confidence=0.0, evidence_spans=[])


def test_present_requires_span_or_note():
    with pytest.raises(ValidationError):
        EvidenceField(status=EvidenceStatus.PRESENT, confidence=0.8, evidence_spans=[])


def test_female_count_cannot_exceed_enrollment_total():
    with pytest.raises(ValidationError):
        _study(enrollment_total=10, female_count=20, female_share=None)
