from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Query

from app.db import get_store
from app.enums import Dimension
from app.schemas import GapCell, GapMapResponse
from app.scoring import DIMENSION_WEIGHTS, score_study

router = APIRouter(prefix="/api", tags=["gaps"])


@router.get("/gaps", response_model=GapMapResponse)
def gaps(condition: Optional[str] = Query(default=None), dimension: Optional[str] = Query(default=None)):
    store = get_store()
    all_studies = store.all_studies()

    conditions = store.conditions()
    if condition:
        conditions = [c for c in conditions if condition.lower() in c.lower()]

    dims_to_use = list(Dimension)
    if dimension:
        dims_to_use = [d for d in dims_to_use if d.value == dimension.upper()]

    cells: list[GapCell] = []
    for cond in conditions:
        cond_studies = [s for s in all_studies if cond in s.condition]
        if not cond_studies:
            continue
        for dim in dims_to_use:
            label, max_points = DIMENSION_WEIGHTS[dim.value]
            pts = []
            for s in cond_studies:
                sc = score_study(s)
                d = next(x for x in sc.dimensions if x.dimension == dim.value)
                pts.append(d.points)
            avg_pct = round((sum(pts) / len(pts)) / max_points * 100, 1) if pts and max_points else 0.0
            cells.append(GapCell(
                condition=cond, dimension=dim.value, label=label,
                avg_completeness_pct=avg_pct, study_count=len(cond_studies),
            ))

    return GapMapResponse(
        cells=cells, conditions=conditions, dimensions=[d.value for d in dims_to_use],
    )
