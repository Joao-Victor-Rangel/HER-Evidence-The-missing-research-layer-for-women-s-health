import { useEffect, useState } from "react";
import { getGaps, type GapMapResponse } from "../lib/api";
import { Disclaimer } from "../components/Disclaimer";

function cellColor(pct: number): string {
  if (pct >= 70) return "bg-emerald-500";
  if (pct >= 40) return "bg-amber-400";
  if (pct > 0) return "bg-rose-300";
  return "bg-rose-500";
}

export function GapMap() {
  const [data, setData] = useState<GapMapResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    getGaps()
      .then(setData)
      .catch((err) => setError(err.message ?? "Failed to load gap map"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="text-sm text-slate-500">Loading gap map…</p>;
  if (error) return <p className="text-sm text-rose-600">{error}</p>;
  if (!data) return null;

  const cellFor = (condition: string, dimension: string) =>
    data.cells.find((c) => c.condition === condition && c.dimension === dimension);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Research Gap Map</h1>
        <p className="text-sm text-slate-600 mt-1">
          Average evidence-completeness percentage per dimension, by condition, across all studies in the current snapshot.
        </p>
      </div>
      <Disclaimer text={data.disclaimer} />

      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
        <table className="min-w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200">
              <th className="text-left px-4 py-3 font-medium text-slate-600">Condition</th>
              {data.dimensions.map((dim) => {
                const label = data.cells.find((c) => c.dimension === dim)?.label ?? dim;
                return <th key={dim} className="text-center px-3 py-3 font-medium text-slate-600 min-w-[130px]">{label}</th>;
              })}
            </tr>
          </thead>
          <tbody>
            {data.conditions.map((cond) => (
              <tr key={cond} className="border-b border-slate-100 last:border-0">
                <td className="px-4 py-3 font-medium text-slate-800">{cond}</td>
                {data.dimensions.map((dim) => {
                  const cell = cellFor(cond, dim);
                  return (
                    <td key={dim} className="px-3 py-3 text-center">
                      {cell ? (
                        <div className="flex flex-col items-center gap-1">
                          <div className={`h-8 w-16 rounded-md flex items-center justify-center text-xs font-semibold text-white ${cellColor(cell.avg_completeness_pct)}`}>
                            {cell.avg_completeness_pct.toFixed(0)}%
                          </div>
                          <span className="text-[10px] text-slate-400">n={cell.study_count}</span>
                        </div>
                      ) : (
                        <span className="text-slate-300">—</span>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="flex items-center gap-4 text-xs text-slate-500">
        <span className="flex items-center gap-1"><span className="h-3 w-3 rounded-sm bg-emerald-500 inline-block" /> ≥70% reported</span>
        <span className="flex items-center gap-1"><span className="h-3 w-3 rounded-sm bg-amber-400 inline-block" /> 40–69% reported</span>
        <span className="flex items-center gap-1"><span className="h-3 w-3 rounded-sm bg-rose-300 inline-block" /> 1–39% reported</span>
        <span className="flex items-center gap-1"><span className="h-3 w-3 rounded-sm bg-rose-500 inline-block" /> 0% reported</span>
      </div>
    </div>
  );
}
