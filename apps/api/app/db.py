"""SQLite-backed queryable store, loaded from the checked-in JSONL snapshot.

The snapshot file is the source of truth (git-tracked, reproducible); SQLite
is purely a query index rebuilt on every process start, not a second copy of
truth that can drift.
"""
from __future__ import annotations

import json
import logging
import sqlite3
from pathlib import Path
from typing import Optional

from app.models import StudyEvidence
from app.scoring import score_study

logger = logging.getLogger("her_evidence.db")

REPO_ROOT = Path(__file__).resolve().parents[3]
SNAPSHOT_PATH = REPO_ROOT / "data" / "snapshots" / "snapshot_v1.jsonl"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS studies (
    study_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    condition TEXT NOT NULL,
    intervention TEXT NOT NULL,
    phase TEXT NOT NULL,
    total_score REAL,
    insufficient_coverage INTEGER NOT NULL,
    document_coverage REAL NOT NULL,
    extraction_confidence REAL NOT NULL,
    retrieved_at TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_studies_condition ON studies(condition);
CREATE INDEX IF NOT EXISTS idx_studies_intervention ON studies(intervention);
"""


class Store:
    def __init__(self, snapshot_path: Path = SNAPSHOT_PATH) -> None:
        self.snapshot_path = snapshot_path
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(_SCHEMA)
        self.load_count = 0
        self.error_count = 0
        self._load()

    def _load(self) -> None:
        if not self.snapshot_path.exists():
            logger.warning("snapshot file not found; store will be empty", extra={"path": str(self.snapshot_path)})
            return
        rows = []
        with self.snapshot_path.open(encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    raw = json.loads(line)
                    study = StudyEvidence.model_validate(raw)
                    score = score_study(study)
                except Exception:
                    self.error_count += 1
                    logger.exception("failed to load snapshot record", extra={"line": line_no})
                    continue
                rows.append((
                    study.study_id,
                    study.title,
                    "|".join(study.condition),
                    "|".join(study.intervention),
                    study.study_phase.value,
                    score.total_score,
                    1 if score.insufficient_coverage else 0,
                    study.document_coverage,
                    study.extraction_confidence,
                    study.retrieved_at.isoformat() if hasattr(study.retrieved_at, "isoformat") else str(study.retrieved_at),
                    study.model_dump_json(),
                ))
        self.conn.executemany(
            "INSERT OR REPLACE INTO studies VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows
        )
        self.conn.commit()
        self.load_count = len(rows)
        logger.info("snapshot loaded", extra={"count": self.load_count, "errors": self.error_count})

    def get_study(self, study_id: str) -> Optional[StudyEvidence]:
        cur = self.conn.execute("SELECT payload FROM studies WHERE study_id = ?", (study_id,))
        row = cur.fetchone()
        if not row:
            return None
        return StudyEvidence.model_validate_json(row["payload"])

    def search(self, q: Optional[str] = None, condition: Optional[str] = None, status: Optional[str] = None, limit: int = 50, offset: int = 0) -> tuple[list[StudyEvidence], int]:
        clauses = []
        params: list = []
        if condition:
            clauses.append("condition LIKE ?")
            params.append(f"%{condition}%")
        if q:
            clauses.append("(title LIKE ? OR intervention LIKE ? OR condition LIKE ?)")
            params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        count_row = self.conn.execute(f"SELECT COUNT(*) as c FROM studies {where}", params).fetchone()
        total = count_row["c"]
        rows = self.conn.execute(
            f"SELECT payload FROM studies {where} ORDER BY study_id LIMIT ? OFFSET ?", [*params, limit, offset]
        ).fetchall()
        results = [StudyEvidence.model_validate_json(r["payload"]) for r in rows]
        return results, total

    def all_studies(self) -> list[StudyEvidence]:
        rows = self.conn.execute("SELECT payload FROM studies").fetchall()
        return [StudyEvidence.model_validate_json(r["payload"]) for r in rows]

    def conditions(self) -> list[str]:
        rows = self.conn.execute("SELECT DISTINCT condition FROM studies").fetchall()
        out: set[str] = set()
        for r in rows:
            out.update(c for c in r["condition"].split("|") if c)
        return sorted(out)

    def interventions(self) -> list[str]:
        rows = self.conn.execute("SELECT DISTINCT intervention FROM studies").fetchall()
        out: set[str] = set()
        for r in rows:
            out.update(i for i in r["intervention"].split("|") if i)
        return sorted(out)


_store: Optional[Store] = None


def get_store() -> Store:
    global _store
    if _store is None:
        _store = Store()
    return _store
