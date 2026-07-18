"""ClinicalTrials.gov API v2 connector.

Public API, no key required. Implements pagination, timeout + exponential
backoff retry, a local on-disk response cache (so re-running ingestion does
not re-hit the network), and deterministic snapshot metadata.

Docs: https://clinicaltrials.gov/data-api/api
"""
from __future__ import annotations

import hashlib
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import httpx

logger = logging.getLogger("her_evidence.ingestion.clinicaltrials")

BASE_URL = "https://clinicaltrials.gov/api/v2/studies"
CACHE_DIR = Path(__file__).resolve().parents[4] / "data" / "snapshots" / "_cache"
FIELDS = [
    "NCTId",
    "BriefTitle",
    "OfficialTitle",
    "Condition",
    "InterventionName",
    "Phase",
    "EnrollmentCount",
    "EnrollmentType",
    "Sex",
    "MinimumAge",
    "MaximumAge",
    "StdAge",
    "OverallStatus",
    "StartDate",
    "CompletionDate",
    "LastUpdatePostDate",
    "BriefSummary",
    "DetailedDescription",
    "EligibilityCriteria",
    "ArmGroupLabel",
    "ArmGroupDescription",
]


class ClinicalTrialsClientError(RuntimeError):
    pass


def _cache_key(params: dict[str, Any]) -> str:
    raw = json.dumps(params, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _cache_path(params: dict[str, Any]) -> Path:
    return CACHE_DIR / f"{_cache_key(params)}.json"


class ClinicalTrialsClient:
    """Thin, retrying, cache-aware wrapper around the CT.gov v2 REST API."""

    def __init__(
        self,
        base_url: str = BASE_URL,
        timeout_s: float = 20.0,
        max_retries: int = 4,
        use_cache: bool = True,
    ) -> None:
        self.base_url = base_url
        self.timeout_s = timeout_s
        self.max_retries = max_retries
        self.use_cache = use_cache
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    def _get(self, params: dict[str, Any]) -> dict[str, Any]:
        cache_path = _cache_path(params)
        if self.use_cache and cache_path.exists():
            logger.info("cache hit", extra={"cache_key": cache_path.stem})
            return json.loads(cache_path.read_text(encoding="utf-8"))

        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries):
            try:
                resp = httpx.get(self.base_url, params=params, timeout=self.timeout_s)
                resp.raise_for_status()
                data = resp.json()
                if self.use_cache:
                    cache_path.write_text(json.dumps(data), encoding="utf-8")
                logger.info("cache miss / fetched", extra={"status": resp.status_code, "attempt": attempt})
                return data
            except (httpx.HTTPError, httpx.TimeoutException) as exc:
                last_error = exc
                sleep_s = min(2**attempt, 10)
                logger.warning("clinicaltrials.gov request failed, retrying", extra={"attempt": attempt, "sleep_s": sleep_s})
                time.sleep(sleep_s)
        raise ClinicalTrialsClientError(f"exhausted {self.max_retries} retries: {last_error}")

    def search(
        self,
        condition: str,
        intervention: Optional[str] = None,
        page_size: int = 50,
        max_pages: int = 4,
    ) -> list[dict[str, Any]]:
        """Return raw study records (protocolSection JSON) across pages."""
        studies: list[dict[str, Any]] = []
        page_token: Optional[str] = None
        query_cond = condition
        for _ in range(max_pages):
            params: dict[str, Any] = {
                "query.cond": query_cond,
                "pageSize": page_size,
                "fields": ",".join(FIELDS),
            }
            if intervention:
                params["query.intr"] = intervention
            if page_token:
                params["pageToken"] = page_token
            data = self._get(params)
            batch = data.get("studies", [])
            studies.extend(batch)
            page_token = data.get("nextPageToken")
            if not page_token or not batch:
                break
        return studies


def retrieval_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()
