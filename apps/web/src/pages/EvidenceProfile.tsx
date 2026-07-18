import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiRequestError, getStudy, type StudyWithScore } from "../lib/api";
import { ScoreGauge } from "../components/ScoreGauge";
import { EvidenceDrawer } from "../components/EvidenceDrawer";
import { Disclaimer } from "../components/Disclaimer";

const HORMONE_FIELDS: [string, string][] = [
  ["menstrual_phase_reported", "Menstrual phase"],
  ["contraceptive_use_reported", "Contraceptive use"],
  ["menopause_reported", "Menopause status"],
  ["pregnancy_reported", "Pregnancy"],
  ["lactation_reported", "Lactation"],
  ["hormone_therapy_reported", "Hormone therapy"],
];

const OUTCOME_FIELDS: [string, string][] = [
  ["sex_disaggregated_outcomes", "Sex-disaggregated outcomes"],
  ["sex_disaggregated_adverse_events", "Sex-disaggregated adverse events"],
];

export function EvidenceProfile() {
  const { studyId } = useParams<{ studyId: string }>();
  const [data, setData] = useState<StudyWithScore | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!studyId) return;
    setLoading(true);
    setError(null);
    getStudy(studyId)
      .then(setData)
      .catch((err) => {
        if (err instanceof ApiRequestError && err.status === 404) setError("This study was not found in the current snapshot.");
        else setError(err.message ?? "Failed to load study");
      })
      .finally(() => setLoading(false));
  }, [studyId]);

  if (loading) return <p className="text-sm text-slate-500">Loading evidence profile…</p>;
  if (error) return <p className="text-sm text-rose-600">{error}</p>;
  if (!data) return null;

  const { study, score } = data;

  return (
    <div className="space-y-8">
      <Link to="/explore" className="text-sm text-slate-500 hover:text-rose-600">← Back to explore</Link>

      <div className="grid grid-cols-1 md:grid-cols-[auto_1fr] gap-8 items-start bg-white border border-slate-200 rounded-xl p-6">
        <ScoreGauge score={score.total_score} insufficientCoverage={score.insufficient_coverage} label={score.score_label} />
        <div className="space-y-3">
          <h1 className="text-xl font-bold text-slate-900">{study.title}</h1>
          <div className="flex flex-wrap gap-2 text-xs text-slate-500">
            <span className="rounded-full bg-slate-100 px-2 py-0.5">{study.study_id}</span>
            <span className="rounded-full bg-slate-100 px-2 py-0.5">{study.study_phase.replace("_", "/")}</span>
            {study.condition.map((c) => (
              <span key={c} className="rounded-full bg-rose-50 text-rose-700 px-2 py-0.5">{c}</span>
            ))}
          </div>
          <p className="text-sm text-slate-600">Intervention(s): {study.intervention.join(", ") || "not specified"}</p>
          <div className="flex gap-6 text-sm text-slate-600">
            <span>Enrollment: {study.enrollment_total ?? "unknown"}</span>
            <span>Female share: {study.female_share !== null ? `${Math.round(study.female_share * 100)}%` : "not measurable from registry data"}</span>
          </div>
          <div className="flex gap-6 text-sm">
            <span>Document coverage: <strong>{Math.round(study.document_coverage * 100)}%</strong></span>
            <span>Extraction confidence: <strong>{Math.round(study.extraction_confidence * 100)}%</strong></span>
          </div>
          <a href={study.source_url} target="_blank" rel="noreferrer" className="text-sm text-sky-600 hover:underline">
            View on ClinicalTrials.gov ↗
          </a>
          <Disclaimer />
        </div>
      </div>

      <section className="space-y-3">
        <h2 className="text-lg font-semibold text-slate-900">Dimension breakdown</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {score.dimensions.map((d) => (
            <div key={d.dimension} className="rounded-lg border border-slate-200 bg-white p-4">
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium text-slate-800">{d.label}</span>
                <span className="text-sm text-slate-500">{d.points.toFixed(1)} / {d.max_points}</span>
              </div>
              <div className="mt-2 h-2 rounded-full bg-slate-100 overflow-hidden">
                <div
                  className="h-full bg-rose-500"
                  style={{ width: `${Math.min(100, (d.points / d.max_points) * 100)}%` }}
                />
              </div>
              <p className="mt-2 text-xs text-slate-500">{d.explanation}</p>
            </div>
          ))}
        </div>
      </section>

      {study.conflict_flags.length > 0 && (
        <section className="rounded-lg border border-amber-300 bg-amber-50 p-4">
          <h3 className="text-sm font-semibold text-amber-800">Conflicts preserved (not silently resolved)</h3>
          <ul className="mt-2 list-disc list-inside text-sm text-amber-700 space-y-1">
            {study.conflict_flags.map((c, i) => <li key={i}>{c}</li>)}
          </ul>
        </section>
      )}

      <section className="space-y-3">
        <h2 className="text-lg font-semibold text-slate-900">Sex-disaggregated results</h2>
        <div className="space-y-2">
          {OUTCOME_FIELDS.map(([key, label]) => (
            <EvidenceDrawer key={key} title={label} field={(study as any)[key]} />
          ))}
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-lg font-semibold text-slate-900">Hormonal context</h2>
        <div className="space-y-2">
          {HORMONE_FIELDS.map(([key, label]) => (
            <EvidenceDrawer key={key} title={label} field={(study as any)[key]} />
          ))}
        </div>
      </section>
    </div>
  );
}
