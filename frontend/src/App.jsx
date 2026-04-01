import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import Navbar from "./components/Navbar";
import Home from "./pages/Home";
import EligibilityForm from "./pages/EligibilityForm";
import Results from "./pages/Results";
import Schemes from "./pages/Schemes";
import Advisor from "./pages/Advisor";

export default function App() {
  return (
    <Router>
      <div className="min-h-screen bg-[#0a0f1e] text-slate-200 font-body relative">
        {/* Background decorative elements */}
        <div className="fixed inset-0 pointer-events-none overflow-hidden z-0">
          <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[800px] h-[500px] bg-ink-600/10 rounded-full blur-[120px]" />
          <div className="absolute bottom-1/3 left-0 w-[400px] h-[400px] bg-saffron-500/5 rounded-full blur-[100px]" />
          <div className="absolute top-1/2 right-0 w-[300px] h-[300px] bg-emerald-500/5 rounded-full blur-[80px]" />
        </div>

        <Navbar />
        <main className="relative z-10">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/check" element={<EligibilityForm />} />
            <Route path="/results" element={<Results />} />
            <Route path="/schemes" element={<Schemes />} />
            <Route path="/advisor" element={<Advisor />} />
          </Routes>
        </main>

        {/* Footer */}
        <footer className="relative z-10 border-t border-white/[0.06] mt-20 py-8 px-6">
          <div className="max-w-6xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <div className="w-6 h-6 rounded-lg bg-ink-500/20 border border-ink-500/30 flex items-center justify-center">
                <span className="text-xs font-bold text-ink-400">Y</span>
              </div>
              <span className="text-sm font-display font-semibold text-slate-400">
                Yojana<span className="text-ink-400">AI</span>
              </span>
            </div>
            <p className="text-xs text-slate-600 text-center">
              AI-powered guidance for Indian government schemes. Not an official government portal.
              Always verify eligibility at official websites.
            </p>
            <div className="flex gap-4 text-xs text-slate-600">
              <a href="https://www.india.gov.in" target="_blank" rel="noopener noreferrer" className="hover:text-slate-400 transition-colors">india.gov.in</a>
              <a href="https://pmkisan.gov.in" target="_blank" rel="noopener noreferrer" className="hover:text-slate-400 transition-colors">PM Kisan</a>
            </div>
          </div>
        </footer>
      </div>
    </Router>
  );
}
