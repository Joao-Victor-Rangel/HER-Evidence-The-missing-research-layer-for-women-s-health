"""Build the HER Evidence benchmark set.

Samples a frozen-seed subset of studies from the raw ClinicalTrials.gov
snapshot, runs the reference (gold-proxy) rule extractor over each, and
writes data/benchmark/benchmark.jsonl in the documented JSONL annotation
format (see docs/data-card.md and data/benchmark/annotation_guideline.md).

Reproducible: same seed -> same sample -> same gold labels, every run.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from app.extraction.reference_rules import reference_extract_fields  # noqa: E402

RAW_PATH = REPO_ROOT / "data" / "snapshots" / "raw_studies.jsonl"
OUT_PATH = REPO_ROOT / "data" / "benchmark" / "benchmark.jsonl"
SEED = 42
TARGET_RECORDS = 50
OVERLAP_RECORDS = 18


def main() -> None:
    with RAW_PATH.open(encoding="utf-8") as f:
        all_raw = [json.loads(line) for line in f if line.strip()]

    rng = random.Random(SEED)
    sample = all_raw[:]
    rng.shuffle(sample)
    sample = sample[:TARGET_RECORDS]

    overlap_ids = {
        s["protocolSection"]["identificationModule"]["nctId"] for s in sample[:OVERLAP_RECORDS]
    }

    records = []
    for raw in sample:
        protocol = raw["protocolSection"]
        nct_id = protocol["identificationModule"]["nctId"]
        gold_fields = reference_extract_fields(protocol)
        records.append({
            "study_id": nct_id,
            "split": "benchmark",
            "overlap_record": nct_id in overlap_ids,
            "gold_labels": {name: {"status": f.status.value, "quote": (f.evidence_spans[0].quote if f.evidence_spans else None)} for name, f in gold_fields.items()},
        })

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")

    print(f"Wrote {len(records)} benchmark records ({len(overlap_ids)} double-annotation overlap) to {OUT_PATH}")


if __name__ == "__main__":
    main()
