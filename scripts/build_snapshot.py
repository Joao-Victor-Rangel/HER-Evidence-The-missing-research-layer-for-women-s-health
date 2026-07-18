"""Build the deterministic, checked-in HER Evidence snapshot.

Reads data/snapshots/raw_studies.jsonl (produced by ingest_trials.py),
runs Pass A deterministic extraction on every record, validates each
resulting StudyEvidence against the strict Pydantic schema, and writes:

  - data/snapshots/snapshot_v1.jsonl  (one StudyEvidence JSON object per line)
  - data/snapshots/snapshot_v1.meta.json (run metadata: counts, versions, timestamp)

This snapshot is what the app runs against offline / without any API key.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from app.extraction.deterministic import EXTRACTOR_VERSION, extract_deterministic  # noqa: E402
from app.models import SCORE_VERSION  # noqa: E402

RAW_PATH = REPO_ROOT / "data" / "snapshots" / "raw_studies.jsonl"
OUT_JSONL = REPO_ROOT / "data" / "snapshots" / "snapshot_v1.jsonl"
OUT_META = REPO_ROOT / "data" / "snapshots" / "snapshot_v1.meta.json"


def main() -> None:
    if not RAW_PATH.exists():
        raise SystemExit(f"missing {RAW_PATH}; run scripts/ingest_trials.py first")

    records = []
    errors = []
    with RAW_PATH.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            raw = json.loads(line)
            try:
                evidence = extract_deterministic(raw)
            except Exception as exc:  # noqa: BLE001 - want to keep going and report
                errors.append({"line": line_no, "error": str(exc)})
                continue
            records.append(evidence)

    OUT_JSONL.parent.mkdir(parents=True, exist_ok=True)
    with OUT_JSONL.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(r.model_dump_json() + "\n")

    meta = {
        "built_at": datetime.now(timezone.utc).isoformat(),
        "record_count": len(records),
        "error_count": len(errors),
        "errors": errors[:20],
        "extractor_version": EXTRACTOR_VERSION,
        "score_version": SCORE_VERSION,
        "source": "ClinicalTrials.gov API v2",
    }
    OUT_META.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    print(f"Built snapshot: {len(records)} studies, {len(errors)} errors")
    print(f"  -> {OUT_JSONL}")
    print(f"  -> {OUT_META}")


if __name__ == "__main__":
    main()
