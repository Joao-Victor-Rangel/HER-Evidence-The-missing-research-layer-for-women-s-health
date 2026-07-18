from __future__ import annotations

import csv
import io
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse

from app.db import get_store
from app.enums import Dimension
from app.schemas import EntitySummaryResponse, DimensionAggregate, SearchResponse, StudyWithScore
from app.scoring import DIMENSION_WEIGHTS, score_study

router = APIRouter(prefix="/api", tags=["studies"])


@router.get("/search", response_model=SearchResponse)
def search(
    q: Optional[str] = Query(default=None, description="Free-text search over title, condition, intervention"),
    condition: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None, description="Reserved for future recruitment-status filtering"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    store = get_store()
    results, total = store.search(q=q, condition=condition, limit=limit, offset=offset)
    payload = [StudyWithScore(study=s, score=score_study(s)) for s in results]
    return SearchResponse(
        results=payload, total=total, limit=limit, offset=offset,
        query={"q": q, "condition": condition, "status": status},
    )


@router.get("/studies/{study_id}", response_model=StudyWithScore)
def get_study(study_id: str):
    store = get_store()
    study = store.get_study(study_id)
    if study is None:
        raise HTTPException(status_code=404, detail=f"Study {study_id} not found in current snapshot")
    return StudyWithScore(study=study, score=score_study(study))


def _dimension_aggregate(dimension_key: str, studies_scored) -> DimensionAggregate:
    label, max_points = DIMENSION_WEIGHTS[dimension_key]
    points, present, not_reported, unavailable = [], 0, 0, 0
    for study, score in studies_scored:
        dim = next(d for d in score.dimensions if d.dimension == dimension_key)
        points.append(dim.points)
        field_names = dim.contributing_fields
        for fname in field_names:
            field = getattr(study, fname, None)
            if field is None or not hasattr(field, "status"):
                continue
            if field.status.value == "PRESENT":
                present += 1
            elif field.status.value == "NOT_REPORTED":
                not_reported += 1
            elif field.status.value == "UNAVAILABLE":
                unavailable += 1
    avg_points = sum(points) / len(points) if points else 0.0
    return DimensionAggregate(
        dimension=dimension_key, label=label, avg_points=round(avg_points, 2), max_points=max_points,
        avg_completeness_pct=round((avg_points / max_points) * 100, 1) if max_points else 0.0,
        present_count=present, not_reported_count=not_reported, unavailable_count=unavailable,
        study_count=len(studies_scored),
    )


@router.get("/entities/{entity_type}/{entity_name}/summary", response_model=EntitySummaryResponse)
def entity_summary(entity_type: str, entity_name: str):
    if entity_type not in ("condition", "intervention"):
        raise HTTPException(status_code=422, detail="entity_type must be 'condition' or 'intervention'")
    store = get_store()
    all_studies = store.all_studies()
    matched = [
        s for s in all_studies
        if entity_name.lower() in [x.lower() for x in (s.condition if entity_type == "condition" else s.intervention)]
    ]
    if not matched:
        raise HTTPException(status_code=404, detail=f"No studies found for {entity_type}={entity_name!r} in current snapshot")

    scored = [(s, score_study(s)) for s in matched]
    scores_present = [sc.total_score for _, sc in scored if sc.total_score is not None]
    avg_score = round(sum(scores_present) / len(scores_present), 1) if scores_present else None
    insufficient = sum(1 for _, sc in scored if sc.insufficient_coverage)

    dims = [_dimension_aggregate(d.value, scored) for d in Dimension]

    return EntitySummaryResponse(
        entity_type=entity_type, entity_name=entity_name, study_count=len(matched),
        avg_score=avg_score, insufficient_coverage_count=insufficient, dimensions=dims,
        study_ids=[s.study_id for s in matched],
    )


@router.get("/export")
def export(format: str = Query(default="jsonl", pattern="^(jsonl|csv)$")):
    store = get_store()
    studies = store.all_studies()
    if format == "jsonl":
        body = "\n".join(s.model_dump_json() for s in studies)
        return PlainTextResponse(content=body, media_type="application/x-ndjson")

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "study_id", "title", "condition", "intervention", "study_phase", "enrollment_total",
        "female_share", "total_score", "document_coverage", "extraction_confidence", "source_url",
    ])
    for s in studies:
        sc = score_study(s)
        writer.writerow([
            s.study_id, s.title, "|".join(s.condition), "|".join(s.intervention), s.study_phase.value,
            s.enrollment_total, s.female_share, sc.total_score, s.document_coverage, s.extraction_confidence,
            s.source_url,
        ])
    return PlainTextResponse(content=buf.getvalue(), media_type="text/csv")
