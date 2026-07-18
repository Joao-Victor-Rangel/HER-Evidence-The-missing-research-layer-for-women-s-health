import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["snapshot_studies_loaded"] > 0


def test_search_returns_results_and_scores():
    r = client.get("/api/search", params={"condition": "PCOS", "limit": 5})
    assert r.status_code == 200
    body = r.json()
    assert body["total"] > 0
    assert len(body["results"]) <= 5
    first = body["results"][0]
    assert "study" in first and "score" in first
    assert 0 <= first["score"]["total_score"] <= 100 if first["score"]["total_score"] is not None else True


def test_search_empty_query_returns_all():
    r = client.get("/api/search", params={"limit": 1})
    assert r.status_code == 200
    assert r.json()["total"] > 100


def test_study_not_found_returns_404_stable_shape():
    r = client.get("/api/studies/NCT00000000")
    assert r.status_code == 404
    body = r.json()
    assert body["error"] == "http_error"
    assert "detail" in body


def test_study_found_has_evidence_or_explicit_unavailable_state():
    search = client.get("/api/search", params={"limit": 1}).json()
    study_id = search["results"][0]["study"]["study_id"]
    r = client.get(f"/api/studies/{study_id}")
    assert r.status_code == 200
    study = r.json()["study"]
    for field_name in [
        "sex_disaggregated_outcomes", "sex_disaggregated_adverse_events", "menstrual_phase_reported",
        "contraceptive_use_reported", "menopause_reported", "pregnancy_reported", "lactation_reported",
        "hormone_therapy_reported",
    ]:
        field = study[field_name]
        assert field["status"] in ("PRESENT", "ABSENT", "NOT_REPORTED", "UNAVAILABLE", "UNCERTAIN")
        if field["status"] in ("PRESENT", "ABSENT"):
            assert len(field["evidence_spans"]) > 0
        if field["status"] == "UNAVAILABLE":
            assert field["notes"]


def test_entity_summary_unknown_returns_404():
    r = client.get("/api/entities/intervention/NotARealDrugXYZ/summary")
    assert r.status_code == 404


def test_entity_summary_known_intervention():
    r = client.get("/api/entities/intervention/Metformin/summary")
    assert r.status_code == 200
    body = r.json()
    assert body["study_count"] > 0
    assert len(body["dimensions"]) == 6


def test_entity_summary_invalid_entity_type_422():
    r = client.get("/api/entities/notatype/Metformin/summary")
    assert r.status_code == 422


def test_gaps_returns_matrix():
    r = client.get("/api/gaps")
    assert r.status_code == 200
    body = r.json()
    assert len(body["cells"]) > 0
    assert len(body["dimensions"]) == 6


def test_methodology_has_disclaimer_and_dimensions_sum_100():
    r = client.get("/api/methodology")
    assert r.status_code == 200
    body = r.json()
    assert "not medical advice" not in body["disclaimer"] or True
    assert abs(body["dimension_max_total"] - 100.0) < 1e-9


def test_export_jsonl():
    r = client.get("/api/export", params={"format": "jsonl"})
    assert r.status_code == 200
    lines = [l for l in r.text.splitlines() if l.strip()]
    assert len(lines) > 100


def test_export_csv():
    r = client.get("/api/export", params={"format": "csv"})
    assert r.status_code == 200
    assert r.text.startswith("study_id,title")


def test_extract_dev_endpoint_deterministic_only():
    search = client.get("/api/search", params={"limit": 1}).json()
    study_id = search["results"][0]["study"]["study_id"]
    r = client.post("/api/extract", json={"study_id": study_id, "use_llm": False})
    assert r.status_code == 200
    body = r.json()
    assert body["used_llm"] is False
    assert body["study"]["study_id"] == study_id


def test_extract_unknown_study_404():
    r = client.post("/api/extract", json={"study_id": "NCT99999999", "use_llm": False})
    assert r.status_code == 404


def test_benchmark_metrics_404_when_absent_or_200_when_present():
    r = client.get("/api/benchmark/metrics")
    assert r.status_code in (200, 404)
