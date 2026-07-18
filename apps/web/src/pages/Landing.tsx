import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Disclaimer } from "../components/Disclaimer";

const DEMO_EXAMPLES = [
  { label: "Metformin — PCOS", href: "/explore?condition=Polycystic%20Ovary%20Syndrome&q=Metformin" },
  { label: "Estrogen — Menopause", href: "/explore?condition=Menopause&q=Estrogen" },
  { label: "Semaglutide — Type 2 Diabetes", href: "/explore?condition=Type%202%20Diabetes&q=Semaglutide" },
];

export function Landing() {
  const [q, setQ] = useState("");
  const navigate = useNavigate();

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    navigate(`/explore${q ? `?q=${encodeURIComponent(q)}` : ""}`);
  }

  return (
    <div className="flex flex-col items-center text-center gap-8 py-12">
      <div className="max-w-2xl space-y-4">
        <h1 className="text-4xl font-bold tracking-tight text-slate-900">
          Most medical evidence says <span className="text-rose-600">“human.”</span>
          <br />
          We ask whether it says <span className="text-rose-600">“woman.”</span>
        </h1>
        <p className="text-lg text-slate-600">
          HER Evidence scores how much sex-specific and hormone-context evidence exists for a medicine or
          condition, what was actually reported, and what remains unknown — sourced from ClinicalTrials.gov,
          with every claim traced back to a cited span.
        </p>
      </div>

      <form onSubmit={onSubmit} className="w-full max-w-xl flex gap-2">
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search a condition or medicine (e.g. PCOS, Metformin, Menopause)"
          className="flex-1 rounded-lg border border-slate-300 px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-rose-500"
        />
        <button type="submit" className="rounded-lg bg-rose-600 px-5 py-3 text-sm font-medium text-white hover:bg-rose-700">
          Search
        </button>
      </form>

      <div className="flex flex-wrap justify-center gap-2">
        {DEMO_EXAMPLES.map((ex) => (
          <a key={ex.label} href={ex.href} className="text-sm rounded-full border border-slate-300 px-3 py-1.5 text-slate-600 hover:border-rose-400 hover:text-rose-700">
            {ex.label}
          </a>
        ))}
      </div>

      <div className="max-w-xl">
        <Disclaimer text="This is an open research-infrastructure tool for identifying evidence gaps in clinical research. It does not diagnose, recommend treatment, or claim any medicine is safe or unsafe. We do not tell women what to take — we show researchers what they still do not know." />
      </div>
    </div>
  );
}
