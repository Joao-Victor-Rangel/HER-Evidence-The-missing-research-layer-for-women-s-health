"""Pass A - deterministic extraction from ClinicalTrials.gov structured fields.

Rule: never send a field to the LLM if it can be parsed reliably here. This
module handles everything derivable from structured registry data plus
explicit keyword rules for hormone-context terms found in freely retrievable
registry text (brief summary, detailed description, eligibility criteria).
It never touches results/publication text, so the two sex-disaggregated
fields are intentionally left UNAVAILABLE here - Pass B/C or a human review
step must check the actual results/publication sources for those.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Optional

from app.enums import EvidenceStatus, ExtractorPass, SourceType, StudyPhase
from app.models import EvidenceField, EvidenceSpan, StudyEvidence

EXTRACTOR_VERSION = "det-1.0.0"

_PHASE_MAP = {
    "NA": StudyPhase.NA,
    "EARLY_PHASE1": StudyPhase.EARLY_PHASE1,
    "PHASE1": StudyPhase.PHASE1,
    "PHASE2": StudyPhase.PHASE2,
    "PHASE3": StudyPhase.PHASE3,
    "PHASE4": StudyPhase.PHASE4,
}

_HORMONE_RULES: dict[str, list[re.Pattern]] = {
    "menstrual_phase_reported": [
        re.compile(r"menstrual (cycle|phase)", re.I),
        re.compile(r"\b(follicular|luteal) phase\b", re.I),
    ],
    "contraceptive_use_reported": [
        re.compile(r"oral contraceptiv", re.I),
        re.compile(r"hormonal contracepti", re.I),
        re.compile(r"\bIUD\b|intrauterine device", re.I),
    ],
    "menopause_reported": [
        re.compile(r"post-?menopaus", re.I),
        re.compile(r"peri-?menopaus", re.I),
        re.compile(r"\bmenopause\b", re.I),
    ],
    "pregnancy_reported": [
        re.compile(r"pregnan\w*", re.I),
        re.compile(r"gestation", re.I),
    ],
    "lactation_reported": [
        re.compile(r"lactat\w*", re.I),
        re.compile(r"breast-?feeding", re.I),
    ],
    "hormone_therapy_reported": [
        re.compile(r"hormone (replacement )?therapy", re.I),
        re.compile(r"\bHRT\b", re.I),
        re.compile(r"estrogen therapy", re.I),
    ],
}

def _get(d: dict[str, Any], *path: str, default=None):
    cur: Any = d
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def _corpus_sections(protocol: dict[str, Any]) -> dict[str, str]:
    desc = _get(protocol, "descriptionModule", default={}) or {}
    elig = _get(protocol, "eligibilityModule", default={}) or {}
    out: dict[str, str] = {}
    if desc.get("briefSummary"):
        out["BriefSummary"] = desc["briefSummary"]
    if desc.get("detailedDescription"):
        out["DetailedDescription"] = desc["detailedDescription"]
    if elig.get("eligibilityCriteria"):
        out["EligibilityCriteria"] = elig["eligibilityCriteria"]
    return out


def _make_span(field, text, match, source_url, source_id, section, now):
    start = max(0, match.start() - 60)
    end = min(len(text), match.end() + 60)
    quote = text[start:end].strip()
    if len(quote) > 380:
        quote = quote[:380]
    return EvidenceSpan(
        field=field,
        quote=quote,
        source_url=source_url,
        source_id=source_id,
        section=section,
        start_offset=start,
        end_offset=end,
        retrieved_at=now,
    )

def _hormone_field(field_name, sections, source_url, source_id, now):
    patterns = _HORMONE_RULES[field_name]
    for section_name, text in sections.items():
        for pat in patterns:
            m = pat.search(text)
            if m:
                span = _make_span(field_name, text, m, source_url, source_id, section_name, now)
                return EvidenceField(
                    status=EvidenceStatus.PRESENT,
                    normalized_value=m.group(0),
                    confidence=0.75,
                    evidence_spans=[span],
                    notes=None,
                )
    if sections:
        return EvidenceField(
            status=EvidenceStatus.NOT_REPORTED,
            normalized_value=None,
            confidence=0.55,
            evidence_spans=[],
            notes="Keyword search over brief summary, detailed description, and eligibility criteria found no mention.",
        )
    return EvidenceField(
        status=EvidenceStatus.UNAVAILABLE,
        normalized_value=None,
        confidence=0.0,
        evidence_spans=[],
        notes="No descriptive registry text (summary, description, eligibility) was retrievable for this study.",
    )


def _unavailable_results_field():
    return EvidenceField(
        status=EvidenceStatus.UNAVAILABLE,
        normalized_value=None,
        confidence=0.0,
        evidence_spans=[],
        notes="Results or publication text was not retrieved in this deterministic registry-only pass; requires checking results sections or linked publications.",
    )


def _study_phase(phases):
    if not phases:
        return StudyPhase.NA
    normalized = [p.upper() for p in phases]
    if len(normalized) == 1:
        return _PHASE_MAP.get(normalized[0], StudyPhase.UNKNOWN)
    if set(normalized) == {"PHASE1", "PHASE2"}:
        return StudyPhase.PHASE1_PHASE2
    if set(normalized) == {"PHASE2", "PHASE3"}:
        return StudyPhase.PHASE2_PHASE3
    return StudyPhase.UNKNOWN

def extract_deterministic(raw_study: dict[str, Any]) -> StudyEvidence:
    protocol = raw_study.get("protocolSection", {})
    ident = _get(protocol, "identificationModule", default={}) or {}
    design_mod = _get(protocol, "designModule", default={}) or {}
    elig_mod = _get(protocol, "eligibilityModule", default={}) or {}
    conditions_mod = _get(protocol, "conditionsModule", default={}) or {}
    arms_mod = _get(protocol, "armsInterventionsModule", default={}) or {}

    nct_id = ident.get("nctId", "UNKNOWN")
    source_url = f"https://clinicaltrials.gov/study/{nct_id}"
    now = datetime.now(timezone.utc).isoformat()

    interventions = [i.get("name", "") for i in arms_mod.get("interventions", []) if i.get("name")]
    conditions = conditions_mod.get("conditions", []) or []

    enrollment_total = _get(design_mod, "enrollmentInfo", "count")
    sex = (elig_mod.get("sex") or "ALL").upper()
    female_count: Optional[int] = None
    female_share: Optional[float] = None
    if sex == "FEMALE" and enrollment_total is not None:
        female_count = enrollment_total
        female_share = 1.0
    elif sex == "MALE" and enrollment_total is not None:
        female_count = 0
        female_share = 0.0

    sections = _corpus_sections(protocol)
    hormone_fields = {
        name: _hormone_field(name, sections, source_url, nct_id, now) for name in _HORMONE_RULES
    }

    sex_outcomes = _unavailable_results_field()
    sex_adverse = _unavailable_results_field()

    all_fields = [sex_outcomes, sex_adverse, *hormone_fields.values()]
    extraction_confidence = sum(f.confidence for f in all_fields) / len(all_fields)
    expected_sections = 3
    document_coverage = len(sections) / expected_sections

    return StudyEvidence(
        study_id=nct_id,
        source_type=SourceType.CLINICAL_TRIALS_GOV,
        source_url=source_url,
        title=ident.get("briefTitle") or ident.get("officialTitle") or nct_id,
        condition=conditions,
        intervention=interventions,
        study_phase=_study_phase(design_mod.get("phases", [])),
        enrollment_total=enrollment_total,
        female_count=female_count,
        female_share=female_share,
        sex_disaggregated_outcomes=sex_outcomes,
        sex_disaggregated_adverse_events=sex_adverse,
        menstrual_phase_reported=hormone_fields["menstrual_phase_reported"],
        contraceptive_use_reported=hormone_fields["contraceptive_use_reported"],
        menopause_reported=hormone_fields["menopause_reported"],
        pregnancy_reported=hormone_fields["pregnancy_reported"],
        lactation_reported=hormone_fields["lactation_reported"],
        hormone_therapy_reported=hormone_fields["hormone_therapy_reported"],
        extraction_confidence=round(extraction_confidence, 3),
        document_coverage=round(document_coverage, 3),
        conflict_flags=[],
        reviewed_by_human=False,
        retrieved_at=now,
        extractor_pass=ExtractorPass.DETERMINISTIC,
        extractor_version=EXTRACTOR_VERSION,
    )
