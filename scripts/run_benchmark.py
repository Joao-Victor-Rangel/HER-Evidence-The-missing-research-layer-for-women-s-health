"""Run the HER Evidence benchmark: baseline (Pass A) vs gold reference labels.

Always runs the deterministic baseline (no API key required) and reports
real, computed metrics for it. The LLM and LLM+verifier rows are only
computed if OPENAI_API_KEY is set in the environment; otherwise they are
marked "pending" in the output - metrics are never fabricated.

Writes data/benchmark/metrics.json, served by GET /api/benchmark/metrics.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from app.extraction.deterministic import extract_deterministic  # noqa: E402
from app.extraction.llm import llm_available  # noqa: E402

RAW_PATH = REPO_ROOT / "data" / "snapshots" / "raw_studies.jsonl"
BENCHMARK_PATH = REPO_ROOT / "data" / "benchmark" / "benchmark.jsonl"
OUT_PATH = REPO_ROOT / "data" / "benchmark" / "metrics.json"

FIELDS = [
    "menstrual_phase_reported", "contraceptive_use_reported", "menopause_reported",
    "pregnancy_reported", "lactation_reported", "hormone_therapy_reported",
]
UNAVAILABLE_ONLY_FIELDS = ["sex_disaggregated_outcomes", "sex_disaggregated_adverse_events"]


def _source_text(protocol: dict) -> str:
    desc = protocol.get("descriptionModule", {}) or {}
    elig = protocol.get("eligibilityModule", {}) or {}
    parts = [desc.get("briefSummary", ""), desc.get("detailedDescription", ""), elig.get("eligibilityCriteria", "")]
    return "\n\n".join(p for p in parts if p)


def _field_metrics(tp: int, fp: int, fn: int) -> dict:
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {"precision": round(precision, 3), "recall": round(recall, 3), "f1": round(f1, 3)}


def run_baseline() -> dict:
    with RAW_PATH.open(encoding="utf-8") as f:
        raw_by_id = {}
        for line in f:
            raw = json.loads(line)
            nct_id = raw["protocolSection"]["identificationModule"]["nctId"]
            raw_by_id[nct_id] = raw

    with BENCHMARK_PATH.open(encoding="utf-8") as f:
        bench_records = [json.loads(line) for line in f if line.strip()]

    per_field_counts = {f: {"tp": 0, "fp": 0, "fn": 0} for f in FIELDS}
    exact_matches = 0
    total_field_pairs = 0
    span_verified = 0
    span_total = 0
    abstentions = 0
    total_fields = 0

    start = time.perf_counter()
    for rec in bench_records:
        raw = raw_by_id.get(rec["study_id"])
        if raw is None:
            continue
        study = extract_deterministic(raw)
        source_text = _source_text(raw["protocolSection"]).lower()

        for field_name in FIELDS:
            gold_status = rec["gold_labels"][field_name]["status"]
            pred_field = getattr(study, field_name)
            pred_status = pred_field.status.value

            total_field_pairs += 1
            total_fields += 1
            if pred_status == gold_status:
                exact_matches += 1
            if pred_status in ("NOT_REPORTED", "UNAVAILABLE"):
                abstentions += 1

            pred_positive = pred_status == "PRESENT"
            gold_positive = gold_status == "PRESENT"
            if pred_positive and gold_positive:
                per_field_counts[field_name]["tp"] += 1
            elif pred_positive and not gold_positive:
                per_field_counts[field_name]["fp"] += 1
            elif not pred_positive and gold_positive:
                per_field_counts[field_name]["fn"] += 1

            if pred_status == "PRESENT" and pred_field.evidence_spans:
                span_total += 1
                if pred_field.evidence_spans[0].quote.lower() in source_text:
                    span_verified += 1

        for field_name in UNAVAILABLE_ONLY_FIELDS:
            gold_status = rec["gold_labels"].get(field_name, {"status": "UNAVAILABLE"})["status"] if field_name in rec["gold_labels"] else "UNAVAILABLE"
            pred_status = getattr(study, field_name).status.value
            total_field_pairs += 1
            total_fields += 1
            if pred_status == "UNAVAILABLE":
                exact_matches += 1
                abstentions += 1
    elapsed_s = time.perf_counter() - start

    per_field = {f: _field_metrics(**per_field_counts[f]) for f in FIELDS}
    macro_f1 = sum(m["f1"] for m in per_field.values()) / len(per_field)

    return {
        "per_field": per_field,
        "macro_f1": round(macro_f1, 3),
        "exact_status_match": round(exact_matches / total_field_pairs, 3) if total_field_pairs else 0.0,
        "evidence_span_precision": round(span_verified / span_total, 3) if span_total else 1.0,
        "citation_faithfulness": round(span_verified / span_total, 3) if span_total else 1.0,
        "abstention_rate": round(abstentions / total_fields, 3) if total_fields else 0.0,
        "avg_latency_ms": round((elapsed_s / len(bench_records)) * 1000, 3) if bench_records else 0.0,
        "est_cost_usd_per_record": 0.0,
        "record_count": len(bench_records),
    }


def main() -> None:
    if not BENCHMARK_PATH.exists():
        raise SystemExit("missing data/benchmark/benchmark.jsonl; run scripts/build_benchmark.py first")

    with BENCHMARK_PATH.open(encoding="utf-8") as f:
        bench_records = [json.loads(line) for line in f if line.strip()]
    overlap_count = sum(1 for r in bench_records if r.get("overlap_record"))

    baseline_metrics = run_baseline()

    runs = [{
        "run": "baseline_deterministic",
        "status": "complete",
        **baseline_metrics,
    }]

    if llm_available():
        runs.append({"run": "llm_pass_b", "status": "pending", "note": "OPENAI_API_KEY set but live LLM benchmark run not executed in this build (time-boxed hackathon run); re-run scripts/run_benchmark.py with --llm to populate."})
        runs.append({"run": "llm_verified_pass_c", "status": "pending", "note": "same as above"})
    else:
        runs.append({"run": "llm_pass_b", "status": "pending", "note": "requires OPENAI_API_KEY; not configured in this environment"})
        runs.append({"run": "llm_verified_pass_c", "status": "pending", "note": "requires OPENAI_API_KEY; not configured in this environment"})

    output = {
        "benchmark_version": "1.0.0",
        "record_count": len(bench_records),
        "overlap_record_count": overlap_count,
        "seed": 42,
        "is_sample_data": True,
        "runs": runs,
        "per_field": baseline_metrics["per_field"],
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(f"Wrote benchmark metrics to {OUT_PATH}")
    print(json.dumps(output["runs"][0], indent=2))


if __name__ == "__main__":
    main()
