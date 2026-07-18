import { useEffect, useState } from "react";
import { getMethodology, type Methodology as MethodologyData } from "../lib/api";

export function Methodology() {
  const [data, setData] = useState<MethodologyData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getMethodology().then(setData).catch((err) => setError(err.message ?? "Failed to load methodology"));
  }, []);

  if (error) return <p className="text-sm text-rose-600">{error}</p>;
  if (!data) return <p className="text-sm text-slate-500">Loading…</p>;

  return (
    <div className="max-w-3xl space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Methodology</h1>
        <p className="mt-2 text-slate-600">{data.mission}</p>
        <p className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-800">
          {data.disclaimer}
        </p>
      </div>

      <section>
        <h2 className="text-lg font-semibold text-slate-900 mb-3">Score formula (v{data.score_version})</h2>
        <div className="rounded-xl border border-slate-200 bg-white divide-y divide-slate-100">
          {data.dimensions.map((d) => (
            <div key={d.key} className="flex justify-between px-4 py-3 text-sm">
              <span className="text-slate-700">{d.label}</span>
              <span className="font-medium text-slate-900">{d.max_points} pts</span>
            </div>
          ))}
          <div className="flex justify-between px-4 py-3 text-sm font-semibold bg-slate-50">
            <span>Total</span>
            <span>{data.dimension_max_total} pts</span>
          </div>
        </div>
      </section>

      <section>
        <h2 className="text-lg font-semibold text-slate-900 mb-3">Evidence states</h2>
        <dl className="space-y-2">
          {Object.entries(data.evidence_states).map(([k, v]) => (
            <div key={k} className="text-sm">
              <dt className="font-medium text-slate-800">{k}</dt>
              <dd className="text-slate-600">{v}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section>
        <h2 className="text-lg font-semibold text-slate-900 mb-3">Extraction pipeline</h2>
        <ol className="list-decimal list-inside space-y-1 text-sm text-slate-700">
          {data.pipeline.map((p, i) => <li key={i}>{p}</li>)}
        </ol>
      </section>

      <section>
        <h2 className="text-lg font-semibold text-slate-900 mb-3">Sources</h2>
        <ul className="list-disc list-inside space-y-1 text-sm text-slate-700">
          {data.sources.map((s, i) => <li key={i}>{s}</li>)}
        </ul>
      </section>

      <section>
        <h2 className="text-lg font-semibold text-slate-900 mb-3">Limitations</h2>
        <ul className="list-disc list-inside space-y-1 text-sm text-slate-700">
          {data.limitations.map((l, i) => <li key={i}>{l}</li>)}
        </ul>
      </section>

      <section className="text-sm text-slate-500">
        <p>See also: <code className="bg-slate-100 px-1 rounded">docs/data-card.md</code>, <code className="bg-slate-100 px-1 rounded">docs/model-card.md</code>.</p>
      </section>
    </div>
  );
}
