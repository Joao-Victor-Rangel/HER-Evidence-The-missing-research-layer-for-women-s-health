import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
BENCHMARK_PATH = REPO_ROOT / "data" / "benchmark" / "benchmark.jsonl"
METRICS_PATH = REPO_ROOT / "data" / "benchmark" / "metrics.json"


def test_benchmark_has_50_records_and_overlap_subset():
    records = [json.loads(l) for l in BENCHMARK_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(records) == 50
    overlap = [r for r in records if r["overlap_record"]]
    assert 15 <= len(overlap) <= 20
    ids = [r["study_id"] for r in records]
    assert len(ids) == len(set(ids))


def test_benchmark_metrics_are_machine_readable_and_not_fabricated():
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    assert metrics["record_count"] == 50
    assert metrics["is_sample_data"] is True
    baseline = next(r for r in metrics["runs"] if r["run"] == "baseline_deterministic")
    assert baseline["status"] == "complete"
    assert 0.0 <= baseline["macro_f1"] <= 1.0
    llm_runs = [r for r in metrics["runs"] if r["run"] != "baseline_deterministic"]
    for run in llm_runs:
        assert run["status"] == "pending"
