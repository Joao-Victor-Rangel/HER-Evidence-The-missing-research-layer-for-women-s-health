import { NavLink, Route, Routes } from "react-router-dom";
import { Landing } from "./pages/Landing";
import { Explore } from "./pages/Explore";
import { EvidenceProfile } from "./pages/EvidenceProfile";
import { GapMap } from "./pages/GapMap";
import { Benchmark } from "./pages/Benchmark";
import { Methodology } from "./pages/Methodology";

const NAV_LINKS = [
  { to: "/", label: "Home", end: true },
  { to: "/explore", label: "Explore" },
  { to: "/gaps", label: "Gap Map" },
  { to: "/benchmark", label: "Benchmark" },
  { to: "/methodology", label: "Methodology" },
];

function Header() {
  return (
    <header className="border-b border-slate-200 bg-white sticky top-0 z-10">
      <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between">
        <NavLink to="/" className="flex items-center gap-2 font-semibold text-slate-900">
          <span className="inline-flex h-7 w-7 items-center justify-center rounded-md bg-rose-600 text-white text-sm">HE</span>
          HER Evidence
        </NavLink>
        <nav className="flex gap-1 text-sm">
          {NAV_LINKS.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.end}
              className={({ isActive }) =>
                `px-3 py-1.5 rounded-md transition-colors ${
                  isActive ? "bg-rose-50 text-rose-700 font-medium" : "text-slate-600 hover:bg-slate-100"
                }`
              }
            >
              {link.label}
            </NavLink>
          ))}
        </nav>
      </div>
    </header>
  );
}

function Footer() {
  return (
    <footer className="border-t border-slate-200 mt-16 py-6 text-center text-xs text-slate-400">
      HER Evidence — SG Global AI Hackathon, Challenge 5. Research infrastructure only, not medical advice.
      No patient data. No diagnosis, dosing, or treatment recommendations are made anywhere in this app.
    </footer>
  );
}

export default function App() {
  return (
    <div className="min-h-screen flex flex-col">
      <Header />
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 py-8">
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/explore" element={<Explore />} />
          <Route path="/studies/:studyId" element={<EvidenceProfile />} />
          <Route path="/gaps" element={<GapMap />} />
          <Route path="/benchmark" element={<Benchmark />} />
          <Route path="/methodology" element={<Methodology />} />
        </Routes>
      </main>
      <Footer />
    </div>
  );
}
