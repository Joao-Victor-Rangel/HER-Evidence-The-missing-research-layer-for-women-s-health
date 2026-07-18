import { useState } from "react";
import type { EvidenceField } from "../types/evidence";
import { StatusBadge } from "./StatusBadge";

export function EvidenceDrawer({ title, field }: { title: string; field: EvidenceField }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="border border-slate-200 rounded-lg bg-white">
      <button
        onClick={() => setOpen((o) => !o)}
        className="w-full flex items-center justify-between gap-3 px-4 py-3 text-left"
      >
        <div className="flex items-center gap-3">
          <span className="text-sm font-medium text-slate-800">{title}</span>
          <StatusBadge status={field.status} />
        </div>
        <span className="text-xs text-slate-400">{open ? "Hide evidence ▲" : "View evidence ▼"}</span>
      </button>
      {open && (
        <div className="px-4 pb-4 border-t border-slate-100 pt-3 space-y-3">
          <p className="text-xs text-slate-500">
            Confidence: <span className="font-medium text-slate-700">{Math.round(field.confidence * 100)}%</span>
          </p>
          {field.notes && <p className="text-sm text-slate-600 italic">{field.notes}</p>}
          {field.evidence_spans.length === 0 && field.status !== "UNAVAILABLE" && (
            <p className="text-sm text-slate-500">No evidence span recorded for this field.</p>
          )}
          {field.evidence_spans.map((span, i) => (
            <div key={i} className="bg-slate-50 border border-slate-200 rounded-md p-3 text-sm">
              <p className="text-slate-700 italic">&ldquo;{span.quote}&rdquo;</p>
              <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500">
                <span>Section: {span.section}</span>
                <a href={span.source_url} target="_blank" rel="noreferrer" className="text-sky-600 hover:underline">
                  Source: {span.source_id}
                </a>
                <span>Retrieved: {new Date(span.retrieved_at).toLocaleDateString()}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
