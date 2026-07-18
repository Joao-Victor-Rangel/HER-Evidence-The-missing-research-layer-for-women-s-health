import { useEffect, useState } from "react";
import { ApiRequestError, getBenchmarkMetrics } from "../lib/api";
import { Disclaimer } from "../components/Disclaimer";

interface RunMetrics {
  run: string;
  status: "complete" | "pending";
  macro_f1?: number;
  exact_status_match?: number;
  evidence_span_precision?: number;
  citation_faithfulness?: number;
  abstention_rate?: number;
  avg_latency_ms?: number;
  est_cost_usd_per_record?: number;
  note?: string;
}

interface BenchmarkData {
  benchmark_version: string;
  record_count: number;
  overlap_record_count: number;
  seed: number;
  runs: RunMetrics[];
  per_field?: Record<string, { precision: number; recall: number; f1: number }>;
  is_sample_data: boolean;
}

function MetricCell({ value, suffix = "" }: { value: number | undefined; suffix?: string }) {
  if (value === undefined) return <span className="text-slate-300">—</span>;
  return <span>{(value * (suffix === "%" ? 100 : 1)).toFixed(suffix === "%" ? 0 : 3)}{suffix}</span>;
}

export function Benchmark() {
  const [data, setData] = useState<BenchmarkData | null>(null);
  const [notRun, setNotRun] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getBenchmarkMetrics()
      .then((d) => setData(d as unknown as BenchmarkData))
      .catch((err) => {
        if (err instanceof ApiRequestError && err.status === 404) setNotRun(true);
        else setError(err.message ?? "Failed to load benchmark metrics");
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="text-sm text-slate-500">Loading benchmark…</p>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Benchmark</h1>
        <p className="text-sm text-slate-600 mt-1">
          Baseline (deterministic rules) vs. LLM extraction vs. LLM + verifier, evaluated against a manually
          reviewed benchmark set.
        </p>
      </div>

      {notRun && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-800">
          Benchmark has not been run in this environment yet. Run <code className="bg-white px-1 rounded">python scripts/run_benchmark.py</code> to
          produce real, machine-readable metrics. No numbers are fabricated here.
        </div>
      )}
      {error && <p className="text-sm text-rose-600">{error}</p>}

      {data && (
        <>
          <Disclaimer text="Benchmark metrics evaluate extraction quality against human-annotated labels — they are not a claim about medicine safety or efficacy." />
          {data.is_sample_data && (
            <p className="text-xs font-medium text-amber-700 bg-amber-50 border border-amber-200 rounded px-3 py-2 inline-block">
              Sample data — {data.record_count} records, {data.overlap_record_count} double-annotated (seed {data.seed}).
            </p>
          )}
          <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
            <table className="min-w-full text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-left text-slate-600">
                  <th className="px-4 py-3">Pipeline</th>
                  <th className="px-3 py-3">Macro-F1</th>
                  <th className="px-3 py-3">Exact status match</th>
                  <th className="px-3 py-3">Evidence-span precision</th>
                  <th className="px-3 py-3">Citation faithfulness</th>
                  <th className="px-3 py-3">Abstention rate</th>
                  <th className="px-3 py-3">Latency (ms)</th>
                  <th className="px-3 py-3">Est. cost / record</th>
                </tr>
              </thead>
              <tbody>
                {data.runs.map((run) => (
                  <tr key={run.run} className="border-b border-slate-100 last:border-0">
                    <td className="px-4 py-3 font-medium text-slate-800">{run.run}</td>
                    {run.status === "pending" ? (
                      <td colSpan={7} className="px-3 py-3 text-slate-400 italic">
                        Pending — {run.note ?? "not run in this environment (requires OPENAI_API_KEY)"}
                      </td>
                    ) : (
                      <>
                        <td className="px-3 py-3"><MetricCell value={run.macro_f1} /></td>
                        <td className="px-3 py-3"><MetricCell value={run.exact_status_match} suffix="%" /></td>
                        <td className="px-3 py-3"><MetricCell value={run.evidence_span_precision} suffix="%" /></td>
                        <td className="px-3 py-3"><MetricCell value={run.citation_faithfulness} suffix="%" /></td>
                        <td className="px-3 py-3"><MetricCell value={run.abstention_rate} suffix="%" /></td>
                        <td className="px-3 py-3">{run.avg_latency_ms?.toFixed(0) ?? "—"}</td>
                        <td className="px-3 py-3">{run.est_cost_usd_per_record !== undefined ? `$${run.est_cost_usd_per_record.toFixed(4)}` : "—"}</td>
                      </>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
