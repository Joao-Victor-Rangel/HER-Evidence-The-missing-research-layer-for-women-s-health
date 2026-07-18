"""Pass C - verification and merge of Pass A (deterministic) + Pass B (LLM) output.

Rules:
- Every LLM PRESENT/ABSENT claim's quote must be found verbatim (case-insensitive)
  in the supplied source text, or the claim is downgraded to UNCERTAIN and flagged.
- Where Pass A and Pass B disagree on status, the conflict is preserved in
  conflict_flags rather than silently picking a winner.
- UNAVAILABLE from Pass A is left untouched unless Pass B had actual source text
  to look at (i.e. we never invent availability).
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.enums import EvidenceStatus, ExtractorPass
from app.extraction.llm import PROMPT_VERSION, FIELDS_FOR_LLM, LlmExtractionResult
from app.models import EvidenceField, EvidenceSpan, StudyEvidence

VERIFIER_VERSION = "verifier-1.0.0"


def _verify_and_merge_field(
    field_name: str,
    deterministic_field: EvidenceField,
    llm_field,
    source_text: str,
    source_url: str,
    source_id: str,
    now: str,
) -> tuple[EvidenceField, list[str]]:
    conflicts: list[str] = []
    llm_status = EvidenceStatus(llm_field.status) if llm_field.status in EvidenceStatus.__members__ else EvidenceStatus.UNCERTAIN

    if llm_status in (EvidenceStatus.PRESENT, EvidenceStatus.ABSENT):
        quote = (llm_field.quote or "").strip()
        if not quote or quote.lower() not in source_text.lower():
            conflicts.append(f"{field_name}: LLM claimed {llm_status.value} but quote could not be verified against source text; downgraded to UNCERTAIN")
            return EvidenceField(
                status=EvidenceStatus.UNCERTAIN, confidence=min(0.4, llm_field.confidence),
                evidence_spans=[], notes="LLM-asserted quote failed span verification against source text.",
            ), conflicts

        span = EvidenceSpan(
            field=field_name, quote=quote[:380], source_url=source_url, source_id=source_id,
            section="LLM-reviewed registry text", start_offset=None, end_offset=None, retrieved_at=now,
        )
        merged = EvidenceField(status=llm_status, normalized_value=quote[:120], confidence=llm_field.confidence, evidence_spans=[span])
    elif llm_status == EvidenceStatus.UNCERTAIN:
        merged = EvidenceField(status=EvidenceStatus.UNCERTAIN, confidence=llm_field.confidence, evidence_spans=[], notes="LLM flagged ambiguous or conflicting evidence; needs human review.")
    else:
        merged = EvidenceField(status=EvidenceStatus.NOT_REPORTED, confidence=llm_field.confidence, evidence_spans=[], notes="LLM reviewed source text and found no mention.")

    if deterministic_field.status not in (EvidenceStatus.UNAVAILABLE,) and deterministic_field.status != merged.status:
        conflicts.append(f"{field_name}: deterministic pass said {deterministic_field.status.value}, LLM-verified pass said {merged.status.value}")

    return merged, conflicts


def verify_and_merge(study: StudyEvidence, llm_result: LlmExtractionResult, source_text: str) -> StudyEvidence:
    now = datetime.now(timezone.utc).isoformat()
    updates: dict = {}
    all_conflicts: list[str] = list(study.conflict_flags)

    for field_name in FIELDS_FOR_LLM:
        deterministic_field = getattr(study, field_name)
        llm_field = getattr(llm_result, field_name)
        merged, conflicts = _verify_and_merge_field(field_name, deterministic_field, llm_field, source_text, study.source_url, study.study_id, now)
        updates[field_name] = merged
        all_conflicts.extend(conflicts)

    confidences = [f.confidence for f in updates.values()]
    extraction_confidence = round(sum(confidences) / len(confidences), 3) if confidences else study.extraction_confidence

    return study.model_copy(update={
        **updates,
        "conflict_flags": all_conflicts,
        "extraction_confidence": extraction_confidence,
        "extractor_pass": ExtractorPass.LLM_VERIFIED,
        "extractor_version": f"{VERIFIER_VERSION}+{PROMPT_VERSION}",
    })
