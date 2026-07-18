"""Pass B - structured LLM extraction via the OpenAI Responses API.

Only handles fields that genuinely require interpretation beyond keyword
matching (the two sex-disaggregated fields, plus a second opinion on the
hormone-context fields). Uses Structured Outputs with a strict JSON schema,
store=False, and a model selected via OPENAI_MODEL. Idempotent: results are
cached on disk keyed by sha256(source_text + prompt_version + model).

If OPENAI_API_KEY is not set, `llm_available()` returns False and callers
must fall back to the deterministic Pass A result untouched - there is no
silent mock LLM output in this codebase.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

PROMPT_VERSION = "1.0.0"
REPO_ROOT = Path(__file__).resolve().parents[4]
CACHE_DIR = REPO_ROOT / "data" / "snapshots" / "_llm_cache"

FIELDS_FOR_LLM = [
    "sex_disaggregated_outcomes",
    "sex_disaggregated_adverse_events",
    "menstrual_phase_reported",
    "contraceptive_use_reported",
    "menopause_reported",
    "pregnancy_reported",
    "lactation_reported",
    "hormone_therapy_reported",
]

SYSTEM_PROMPT = (
    "You are a biomedical research-evidence extraction assistant. You read a clinical trial "
    "registry text and classify whether specific sex/hormone-context fields were reported. "
    "You NEVER diagnose, recommend treatment, or claim a medicine is safe or unsafe. "
    "For every field, choose exactly one status: PRESENT (explicitly and affirmatively reported), "
    "ABSENT (source explicitly states this does not apply / was excluded), "
    "NOT_REPORTED (you read the text and it is simply silent on this), "
    "UNCERTAIN (mentioned but ambiguous or contradictory - do not guess). "
    "Never output UNAVAILABLE yourself; that status is reserved for when no source text exists. "
    "If status is PRESENT or ABSENT, you MUST quote the exact supporting substring from the "
    "provided text verbatim in `quote` - do not paraphrase, do not invent text."
)


class LlmFieldResult(BaseModel):
    status: str = Field(description="One of PRESENT, ABSENT, NOT_REPORTED, UNCERTAIN")
    quote: Optional[str] = Field(default=None, description="Verbatim supporting quote, required if PRESENT or ABSENT")
    confidence: float = Field(ge=0.0, le=1.0)


class LlmExtractionResult(BaseModel):
    sex_disaggregated_outcomes: LlmFieldResult
    sex_disaggregated_adverse_events: LlmFieldResult
    menstrual_phase_reported: LlmFieldResult
    contraceptive_use_reported: LlmFieldResult
    menopause_reported: LlmFieldResult
    pregnancy_reported: LlmFieldResult
    lactation_reported: LlmFieldResult
    hormone_therapy_reported: LlmFieldResult


def llm_available() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY"))


def _model_name() -> str:
    return os.environ.get("OPENAI_MODEL", "gpt-4o-mini")


def _cache_key(source_text: str, model: str) -> str:
    raw = f"{PROMPT_VERSION}|{model}|{source_text}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def _cache_path(key: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{key}.json"


def extract_with_llm(study_id: str, source_text: str, source_url: str) -> Optional[LlmExtractionResult]:
    """Run Pass B. Returns None if no API key is configured (never fabricates output)."""
    if not llm_available():
        return None
    if not source_text.strip():
        return None

    model = _model_name()
    key = _cache_key(source_text, model)
    cache_file = _cache_path(key)
    if cache_file.exists():
        return LlmExtractionResult.model_validate_json(cache_file.read_text(encoding="utf-8"))

    from openai import OpenAI

    client = OpenAI()
    response = client.responses.parse(
        model=model,
        input=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Study ID: {study_id}\nSource URL: {source_url}\n\nText:\n{source_text[:12000]}"},
        ],
        text_format=LlmExtractionResult,
        store=False,
    )
    result = response.output_parsed
    if result is not None:
        cache_file.write_text(result.model_dump_json(), encoding="utf-8")
    return result
