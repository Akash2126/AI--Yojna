import { useState, useEffect } from "react";
import { Link, useLocation } from "react-router-dom";
import { Menu, X, Sparkles, Search, ChevronRight } from "lucide-react";

const navLinks = [
  { path: "/", label: "Home" },
  { path: "/check", label: "Check Eligibility" },
  { path: "/schemes", label: "All Schemes" },
  { path: "/advisor", label: "AI Advisor" },
];

export default function Navbar() {
  const [isOpen, setIsOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const location = useLocation();

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  useEffect(() => {
    setIsOpen(false);
  }, [location]);

  return (
    <nav
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
        scrolled
          ? "bg-[#0a0f1e]/90 backdrop-blur-xl border-b border-white/[0.06] py-3"
          : "bg-transparent py-5"
      }`}
    >
      <div className="max-w-6xl mx-auto px-6">
        <div className="flex items-center justify-between">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2.5 group">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-ink-500 to-ink-700 flex items-center justify-center shadow-glow group-hover:shadow-glow-saffron transition-all duration-300">
              <Sparkles size={14} className="text-white" />
            </div>
            <div>
              <span className="font-display text-lg font-bold text-white leading-none">
                Yojana<span className="text-ink-400">AI</span>
              </span>
            </div>
          </Link>

          {/* Desktop Nav */}
          <div className="hidden md:flex items-center gap-1">
            {navLinks.map((link) => (
              <Link
                key={link.path}
                to={link.path}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${
                  location.pathname === link.path
                    ? "bg-ink-600/20 text-ink-400 border border-ink-500/30"
                    : "text-slate-400 hover:text-white hover:bg-white/[0.05]"
                }`}
              >
                {link.label}
              </Link>
            ))}
          </div>

          {/* CTA Button */}
          <div className="hidden md:flex items-center gap-3">
            <Link
              to="/check"
              className="flex items-center gap-2 px-4 py-2 rounded-lg bg-ink-600 hover:bg-ink-500 text-white text-sm font-semibold transition-all duration-200 shadow-glow hover:scale-[1.02]"
            >
              Check Now
              <ChevronRight size={14} />
            </Link>
          </div>

          {/* Mobile menu button */}
          <button
            onClick={() => setIsOpen(!isOpen)}
            className="md:hidden p-2 rounded-lg hover:bg-white/[0.06] transition-colors"
            aria-label="Toggle menu"
          >
            {isOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>

        {/* Mobile menu */}
        <div
          className={`md:hidden transition-all duration-300 overflow-hidden ${
            isOpen ? "max-h-80 opacity-100 mt-4" : "max-h-0 opacity-0"
          }`}
        >
          <div className="bg-[#0d1426]/90 backdrop-blur rounded-2xl border border-white/[0.08] p-3 space-y-1">
            {navLinks.map((link) => (
              <Link
                key={link.path}
                to={link.path}
                className={`block px-4 py-3 rounded-xl text-sm font-medium transition-all duration-200 ${
                  location.pathname === link.path
                    ? "bg-ink-600/20 text-ink-400"
                    : "text-slate-400 hover:text-white hover:bg-white/[0.06]"
                }`}
              >
                {link.label}
              </Link>
            ))}
            <div className="pt-2 border-t border-white/[0.06]">
              <Link
                to="/check"
                className="flex items-center justify-center gap-2 w-full py-3 rounded-xl bg-ink-600 text-white text-sm font-semibold"
              >
                <Sparkles size={14} />
                Check My Eligibility
              </Link>
            </div>
          </div>
        </div>
      </div>
    </nav>
  );
}
