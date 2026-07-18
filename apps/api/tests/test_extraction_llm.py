import os

from app.extraction.deterministic import extract_deterministic
from app.extraction.llm import LlmExtractionResult, LlmFieldResult, llm_available, extract_with_llm
from app.extraction.verifier import verify_and_merge
from app.enums import EvidenceStatus

RAW_STUDY = {
    "protocolSection": {
        "identificationModule": {"nctId": "NCT09999999", "briefTitle": "Example hormone study"},
        "designModule": {"phases": ["PHASE2"], "enrollmentInfo": {"count": 50}},
        "eligibilityModule": {"sex": "FEMALE", "eligibilityCriteria": "Participants must not be pregnant or lactating."},
        "conditionsModule": {"conditions": ["Menopause"]},
        "armsInterventionsModule": {"interventions": [{"name": "Estrogen"}]},
        "descriptionModule": {
            "briefSummary": "This study evaluates hormone therapy in postmenopausal women.",
            "detailedDescription": "Participants using hormonal contraception were excluded from enrollment.",
        },
    }
}


def test_llm_unavailable_without_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert llm_available() is False
    assert extract_with_llm("NCT09999999", "some text", "https://example.com") is None


def test_verifier_downgrades_unverifiable_quote_to_uncertain():
    study = extract_deterministic(RAW_STUDY)
    source_text = "This study evaluates hormone therapy in postmenopausal women. Participants using hormonal contraception were excluded."

    llm_result = LlmExtractionResult(
        sex_disaggregated_outcomes=LlmFieldResult(status="PRESENT", quote="a quote that does not exist in the source text at all", confidence=0.9),
        sex_disaggregated_adverse_events=LlmFieldResult(status="NOT_REPORTED", quote=None, confidence=0.6),
        menstrual_phase_reported=LlmFieldResult(status="NOT_REPORTED", quote=None, confidence=0.6),
        contraceptive_use_reported=LlmFieldResult(status="PRESENT", quote="hormonal contraception were excluded", confidence=0.9),
        menopause_reported=LlmFieldResult(status="PRESENT", quote="postmenopausal women", confidence=0.9),
        pregnancy_reported=LlmFieldResult(status="NOT_REPORTED", quote=None, confidence=0.5),
        lactation_reported=LlmFieldResult(status="NOT_REPORTED", quote=None, confidence=0.5),
        hormone_therapy_reported=LlmFieldResult(status="PRESENT", quote="hormone therapy", confidence=0.9),
    )

    merged = verify_and_merge(study, llm_result, source_text)

    # Unverifiable quote must be downgraded, never trusted at face value.
    assert merged.sex_disaggregated_outcomes.status == EvidenceStatus.UNCERTAIN
    assert any("could not be verified" in c for c in merged.conflict_flags)

    # Verifiable quotes are accepted and carry a real evidence span.
    assert merged.contraceptive_use_reported.status == EvidenceStatus.PRESENT
    assert len(merged.contraceptive_use_reported.evidence_spans) == 1
    assert merged.menopause_reported.status == EvidenceStatus.PRESENT
    assert merged.hormone_therapy_reported.status == EvidenceStatus.PRESENT

    assert merged.extractor_pass.value == "LLM_VERIFIED"
