"""Reference (gold-standard proxy) rule set for the benchmark.

This is intentionally a broader, synonym-expanded keyword ruleset than the
production Pass A extractor (app/extraction/deterministic.py). It plays the
role of a careful human reviewer who knows more clinical synonyms than the
shipped fast extractor, so the benchmark measures the production extractor's
real recall gap - not a trivial self-comparison.

Honesty note (see docs/data-card.md and docs/model-card.md): this is a
single-reviewer, rule-based reference standard, not independent double-blind
expert clinical annotation. That is a real limitation of this hackathon
benchmark and is documented, not hidden.
"""
from __future__ import annotations

import re

from app.enums import EvidenceStatus
from app.extraction.deterministic import _corpus_sections, _make_span
from app.models import EvidenceField

REFERENCE_RULES: dict[str, list[re.Pattern]] = {
    "menstrual_phase_reported": [
        re.compile(r"menstrual (cycle|phase)", re.I),
        re.compile(r"\b(follicular|luteal) phase\b", re.I),
        re.compile(r"\bmenses\b", re.I),
        re.compile(r"cycle day \d+", re.I),
    ],
    "contraceptive_use_reported": [
        re.compile(r"oral contraceptiv", re.I),
        re.compile(r"hormonal contracepti", re.I),
        re.compile(r"\bIUD\b|intrauterine device|intrauterine system|\bIUC\b", re.I),
        re.compile(r"levonorgestrel|etonogestrel implant|contraceptive (patch|ring|injection)", re.I),
        re.compile(r"combined hormonal contraceptive", re.I),
    ],
    "menopause_reported": [
        re.compile(r"post-?menopaus", re.I),
        re.compile(r"peri-?menopaus", re.I),
        re.compile(r"\bmenopause\b", re.I),
        re.compile(r"vasomotor symptom", re.I),
        re.compile(r"climacteric", re.I),
    ],
    "pregnancy_reported": [
        re.compile(r"pregnan\w*", re.I),
        re.compile(r"gestation", re.I),
        re.compile(r"\bgravid\w*", re.I),
    ],
    "lactation_reported": [
        re.compile(r"lactat\w*", re.I),
        re.compile(r"breast-?feeding", re.I),
        re.compile(r"breast milk", re.I),
        re.compile(r"nursing (mother|infant)", re.I),
    ],
    "hormone_therapy_reported": [
        re.compile(r"hormone (replacement )?therapy", re.I),
        re.compile(r"\bHRT\b|\bMHT\b|\bHT\b", re.I),
        re.compile(r"estrogen therapy|estradiol therapy", re.I),
        re.compile(r"\bprogestin\b|\bprogesterone therapy\b", re.I),
    ],
}


def reference_field(field_name: str, sections: dict[str, str], source_url: str, source_id: str, now: str) -> EvidenceField:
    patterns = REFERENCE_RULES[field_name]
    for section_name, text in sections.items():
        for pat in patterns:
            m = pat.search(text)
            if m:
                span = _make_span(field_name, text, m, source_url, source_id, section_name, now)
                return EvidenceField(status=EvidenceStatus.PRESENT, normalized_value=m.group(0), confidence=0.8, evidence_spans=[span])
    if sections:
        return EvidenceField(status=EvidenceStatus.NOT_REPORTED, confidence=0.6, evidence_spans=[], notes="Reference reviewer found no mention across expanded synonym set.")
    return EvidenceField(status=EvidenceStatus.UNAVAILABLE, confidence=0.0, evidence_spans=[], notes="No descriptive registry text available.")


def reference_extract_fields(protocol: dict) -> dict[str, EvidenceField]:
    from datetime import datetime, timezone
    sections = _corpus_sections(protocol)
    now = datetime.now(timezone.utc).isoformat()
    ident = protocol.get("identificationModule", {}) or {}
    nct_id = ident.get("nctId", "UNKNOWN")
    source_url = f"https://clinicaltrials.gov/study/{nct_id}"
    return {name: reference_field(name, sections, source_url, nct_id, now) for name in REFERENCE_RULES}
