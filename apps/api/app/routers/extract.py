"""Development-only extraction trigger endpoint.

Gated behind APP_ENV: only enabled when APP_ENV is unset or 'development'.
Re-extracts a single study from its cached raw ClinicalTrials.gov record,
optionally invoking Pass B/C when OPENAI_API_KEY is configured.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException

from app.extraction.deterministic import extract_deterministic
from app.extraction.llm import extract_with_llm, llm_available
from app.extraction.verifier import verify_and_merge
from app.schemas import ExtractRequest, ExtractResponse
from app.scoring import score_study

router = APIRouter(prefix="/api", tags=["extract"])

REPO_ROOT = Path(__file__).resolve().parents[4]
RAW_PATH = REPO_ROOT / "data" / "snapshots" / "raw_studies.jsonl"


def _dev_only() -> None:
    if os.environ.get("APP_ENV", "development") == "production":
        raise HTTPException(status_code=403, detail="Extraction endpoint is disabled in production")


def _find_raw(study_id: str) -> Optional[dict]:
    if not RAW_PATH.exists():
        return None
    with RAW_PATH.open(encoding="utf-8") as f:
        for line in f:
            raw = json.loads(line)
            if raw.get("protocolSection", {}).get("identificationModule", {}).get("nctId") == study_id:
                return raw
    return None


def _source_text(raw: dict) -> str:
    desc = raw.get("protocolSection", {}).get("descriptionModule", {}) or {}
    elig = raw.get("protocolSection", {}).get("eligibilityModule", {}) or {}
    parts = [desc.get("briefSummary", ""), desc.get("detailedDescription", ""), elig.get("eligibilityCriteria", "")]
    return "\n\n".join(p for p in parts if p)


@router.post("/extract", response_model=ExtractResponse)
def extract(req: ExtractRequest):
    _dev_only()
    raw = _find_raw(req.study_id)
    if raw is None:
        raise HTTPException(status_code=404, detail=f"No cached raw record for study_id={req.study_id!r}; run scripts/ingest_trials.py")

    study = extract_deterministic(raw)
    used_llm = False

    if req.use_llm and llm_available():
        text = _source_text(raw)
        llm_result = extract_with_llm(study.study_id, text, study.source_url)
        if llm_result is not None:
            study = verify_and_merge(study, llm_result, text)
            used_llm = True

    return ExtractResponse(study=study, score=score_study(study), used_llm=used_llm, llm_available=llm_available())
