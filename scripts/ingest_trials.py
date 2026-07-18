"""Fetch raw ClinicalTrials.gov v2 studies for the HER Evidence demo domains
and write them to data/snapshots/raw_studies.jsonl (one raw JSON study per line).

Usage:
    python scripts/ingest_trials.py

Idempotent: relies on the on-disk response cache in
data/snapshots/_cache/, so re-running does not re-hit the network unless the
cache is cleared.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from app.ingestion.clinicaltrials import ClinicalTrialsClient  # noqa: E402

# Demo domains: (condition, [interventions]) - see PLAN.md / docs/data-card.md
DOMAINS: list[tuple[str, list[str]]] = [
    ("Type 2 Diabetes", ["Metformin", "Semaglutide", "Atorvastatin", "Losartan"]),
    ("Polycystic Ovary Syndrome", ["Metformin", "Spironolactone", "Letrozole", "Combined Oral Contraceptive"]),
    ("Menopause", ["Estrogen", "Venlafaxine", "Paroxetine"]),
]

OUT_PATH = REPO_ROOT / "data" / "snapshots" / "raw_studies.jsonl"
PER_QUERY_PAGE_SIZE = 15
PER_QUERY_MAX_PAGES = 2


def main() -> None:
    client = ClinicalTrialsClient(use_cache=True)
    seen_ids: set[str] = set()
    all_studies: list[dict] = []

    for condition, interventions in DOMAINS:
        for intervention in interventions:
            print(f"Fetching: condition={condition!r} intervention={intervention!r}")
            studies = client.search(
                condition=condition,
                intervention=intervention,
                page_size=PER_QUERY_PAGE_SIZE,
                max_pages=PER_QUERY_MAX_PAGES,
            )
            new = 0
            for s in studies:
                nct_id = s.get("protocolSection", {}).get("identificationModule", {}).get("nctId")
                if not nct_id or nct_id in seen_ids:
                    continue
                seen_ids.add(nct_id)
                s["_her_evidence_domain"] = {"condition": condition, "intervention_query": intervention}
                all_studies.append(s)
                new += 1
            print(f"  -> {len(studies)} returned, {new} new (total unique so far: {len(all_studies)})")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as f:
        for s in all_studies:
            f.write(json.dumps(s) + "\n")
    print(f"Wrote {len(all_studies)} unique studies to {OUT_PATH}")


if __name__ == "__main__":
    main()
