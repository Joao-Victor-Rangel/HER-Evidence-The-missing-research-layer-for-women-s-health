import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { search, type StudyWithScore } from "../lib/api";
import { Disclaimer } from "../components/Disclaimer";

const CONDITIONS = ["Type 2 Diabetes", "Polycystic Ovary Syndrome", "Menopause"];

function ScorePill({ score }: { score: StudyWithScore["score"] }) {
  if (score.insufficient_coverage || score.total_score === null) {
    return <span className="text-xs font-medium text-slate-400 bg-slate-100 rounded-full px-2 py-0.5">Insufficient coverage</span>;
  }
  const pct = score.total_score;
  const color = pct >= 70 ? "text-emerald-700 bg-emerald-50" : pct >= 40 ? "text-amber-700 bg-amber-50" : "text-rose-700 bg-rose-50";
  return <span className={`text-xs font-semibold rounded-full px-2 py-0.5 ${color}`}>{Math.round(pct)} / 100</span>;
}

export function Explore() {
  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const condition = params.get("condition") ?? "";
  const [inputQ, setInputQ] = useState(q);
  const [results, setResults] = useState<StudyWithScore[] | null>(null);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setInputQ(q);
  }, [q]);

  useEffect(() => {
    setLoading(true);
    setError(null);
    search({ q: q || undefined, condition: condition || undefined, limit: 24 })
      .then((res) => {
        setResults(res.results);
        setTotal(res.total);
      })
      .catch((err) => setError(err.message ?? "Failed to load studies"))
      .finally(() => setLoading(false));
  }, [q, condition]);

  function submitSearch(e: React.FormEvent) {
    e.preventDefault();
    const next = new URLSearchParams(params);
    if (inputQ) next.set("q", inputQ);
    else next.delete("q");
    setParams(next);
  }

  function toggleCondition(c: string) {
    const next = new URLSearchParams(params);
    if (condition === c) next.delete("condition");
    else next.set("condition", c);
    setParams(next);
  }

  return (
    <div className="space-y-6">
      <div className="space-y-3">
        <h1 className="text-2xl font-bold text-slate-900">Explore evidence</h1>
        <form onSubmit={submitSearch} className="flex gap-2 max-w-xl">
          <input
            value={inputQ}
            onChange={(e) => setInputQ(e.target.value)}
            placeholder="Search title, condition, or medicine"
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-rose-500"
          />
          <button className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700">Search</button>
        </form>
        <div className="flex flex-wrap gap-2">
          {CONDITIONS.map((c) => (
            <button
              key={c}
              onClick={() => toggleCondition(c)}
              className={`text-xs rounded-full border px-3 py-1.5 ${
                condition === c ? "border-rose-500 bg-rose-50 text-rose-700" : "border-slate-300 text-slate-600 hover:border-slate-400"
              }`}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      <Disclaimer />

      {loading && <p className="text-sm text-slate-500">Loading studies…</p>}
      {error && <p className="text-sm text-rose-600">Could not load results: {error}</p>}
      {!loading && !error && results && results.length === 0 && (
        <p className="text-sm text-slate-500">No studies matched. Try a different search or clear filters.</p>
      )}

      {!loading && !error && results && results.length > 0 && (
        <>
          <p className="text-sm text-slate-500">{total} studies found in current snapshot.</p>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {results.map(({ study, score }) => (
              <Link
                key={study.study_id}
                to={`/studies/${study.study_id}`}
                className="block rounded-xl border border-slate-200 bg-white p-4 hover:shadow-md hover:border-rose-200 transition-shadow"
              >
                <div className="flex items-start justify-between gap-2">
                  <h3 className="text-sm font-semibold text-slate-800 line-clamp-3">{study.title}</h3>
                  <ScorePill score={score} />
                </div>
                <p className="mt-2 text-xs text-slate-500">{study.condition.slice(0, 2).join(", ")}</p>
                <p className="text-xs text-slate-400">{study.intervention.slice(0, 3).join(", ")}</p>
                <p className="mt-2 text-[11px] text-slate-400">{study.study_id} · {study.study_phase.replace("_", "/")}</p>
              </Link>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
