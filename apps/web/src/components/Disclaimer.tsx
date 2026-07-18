export function Disclaimer({ text }: { text?: string }) {
  return (
    <p className="text-xs text-slate-500 border-l-2 border-slate-300 pl-2">
      <span className="font-semibold text-slate-600">Evidence completeness — not medical advice.</span>{" "}
      {text ?? "This score reflects how much sex-specific and hormone-context evidence has been reported, not whether a medicine is safe or effective."}
    </p>
  );
}
