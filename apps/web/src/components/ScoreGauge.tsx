export function ScoreGauge({ score, insufficientCoverage, label }: { score: number | null; insufficientCoverage: boolean; label: string }) {
  const pct = score ?? 0;
  const color = insufficientCoverage
    ? "#94a3b8"
    : pct >= 70
    ? "#059669"
    : pct >= 40
    ? "#d97706"
    : "#dc2626";

  const circumference = 2 * Math.PI * 54;
  const offset = circumference * (1 - pct / 100);

  return (
    <div className="flex flex-col items-center gap-2">
      <div className="relative h-32 w-32">
        <svg viewBox="0 0 120 120" className="h-full w-full -rotate-90">
          <circle cx="60" cy="60" r="54" fill="none" stroke="#e2e8f0" strokeWidth="12" />
          {!insufficientCoverage && (
            <circle
              cx="60" cy="60" r="54" fill="none" stroke={color} strokeWidth="12" strokeLinecap="round"
              strokeDasharray={circumference} strokeDashoffset={offset}
            />
          )}
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          {insufficientCoverage ? (
            <span className="text-sm font-semibold text-slate-500 text-center px-2">Insufficient coverage</span>
          ) : (
            <>
              <span className="text-3xl font-bold" style={{ color }}>{Math.round(pct)}</span>
              <span className="text-xs text-slate-500">/ 100</span>
            </>
          )}
        </div>
      </div>
      <span className="text-sm font-medium text-slate-700 text-center">{label}</span>
    </div>
  );
}
