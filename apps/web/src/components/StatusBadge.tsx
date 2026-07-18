import type { EvidenceStatus } from "../types/evidence";

const STYLES: Record<EvidenceStatus, string> = {
  PRESENT: "bg-emerald-100 text-emerald-800 border-emerald-300",
  ABSENT: "bg-slate-100 text-slate-700 border-slate-300",
  NOT_REPORTED: "bg-amber-100 text-amber-800 border-amber-300",
  UNAVAILABLE: "bg-rose-100 text-rose-800 border-rose-300",
  UNCERTAIN: "bg-violet-100 text-violet-800 border-violet-300",
};

const LABELS: Record<EvidenceStatus, string> = {
  PRESENT: "Reported",
  ABSENT: "Explicitly absent",
  NOT_REPORTED: "Not reported",
  UNAVAILABLE: "Source unavailable",
  UNCERTAIN: "Uncertain",
};

export function StatusBadge({ status }: { status: EvidenceStatus }) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium ${STYLES[status]}`}
      title={status}
    >
      {LABELS[status]}
    </span>
  );
}
