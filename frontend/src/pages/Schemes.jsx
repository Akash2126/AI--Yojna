import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { Search, Filter, Loader2, AlertCircle, X } from "lucide-react";
import { getAllSchemes } from "../utils/api";
import SchemeCard from "../components/SchemeCard";

const CATEGORIES = ["all", "agriculture", "education", "health", "entrepreneurship", "housing", "welfare", "pension", "livelihood", "employment", "skill development", "savings"];

export default function Schemes() {
  const [schemes, setSchemes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [searchParams] = useSearchParams();
  const [activeCategory, setActiveCategory] = useState(searchParams.get("category") || "all");

  useEffect(() => {
    loadSchemes();
  }, []);

  const loadSchemes = async () => {
    try {
      const data = await getAllSchemes();
      setSchemes(data.schemes || []);
    } catch (err) {
      setError("Failed to load schemes. Make sure the backend is running on port 8000.");
    } finally {
      setLoading(false);
    }
  };

  const filtered = schemes.filter((s) => {
    const matchesCat = activeCategory === "all" || s.category?.toLowerCase() === activeCategory;
    const matchesSearch =
      !search ||
      s.scheme_name?.toLowerCase().includes(search.toLowerCase()) ||
      s.description?.toLowerCase().includes(search.toLowerCase()) ||
      s.benefits?.toLowerCase().includes(search.toLowerCase()) ||
      (s.tags || []).some((t) => t.toLowerCase().includes(search.toLowerCase()));
    return matchesCat && matchesSearch;
  });

  return (
    <div className="min-h-screen pt-24 pb-16 px-6">
      <div className="max-w-5xl mx-auto">
        {/* Header */}
        <div className="mb-10">
          <h1 className="font-display text-4xl md:text-5xl font-extrabold text-white mb-3 tracking-tight">
            All Government <span className="gradient-text">Schemes</span>
          </h1>
          <p className="text-slate-400 text-lg">
            Browse {schemes.length} government schemes from central and state governments.
          </p>
        </div>

        {/* Search & Filter */}
        <div className="glass-card p-5 mb-8">
          {/* Search */}
          <div className="relative mb-4">
            <Search size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              placeholder="Search schemes by name, benefit, or keyword..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="input-field pl-10 pr-10"
            />
            {search && (
              <button
                onClick={() => setSearch("")}
                className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300"
              >
                <X size={14} />
              </button>
            )}
          </div>

          {/* Category filter */}
          <div className="flex gap-2 flex-wrap">
            {CATEGORIES.map((cat) => {
              const count = cat === "all" ? schemes.length : schemes.filter((s) => s.category?.toLowerCase() === cat).length;
              if (count === 0 && cat !== "all") return null;
              return (
                <button
                  key={cat}
                  onClick={() => setActiveCategory(cat)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all duration-200 capitalize ${
                    activeCategory === cat
                      ? "bg-ink-600/25 border-ink-500/50 text-ink-300 border"
                      : "bg-white/[0.03] border border-white/[0.07] text-slate-500 hover:text-slate-300"
                  }`}
                >
                  {cat} ({count})
                </button>
              );
            })}
          </div>
        </div>

        {/* Results count */}
        <div className="flex items-center justify-between mb-5">
          <p className="text-sm text-slate-500">
            {loading ? "Loading..." : `Showing ${filtered.length} of ${schemes.length} schemes`}
            {search && <span className="ml-1 text-ink-400">for "{search}"</span>}
          </p>
          {(search || activeCategory !== "all") && (
            <button
              onClick={() => { setSearch(""); setActiveCategory("all"); }}
              className="text-xs text-slate-500 hover:text-slate-300 flex items-center gap-1 transition-colors"
            >
              <X size={12} />
              Clear filters
            </button>
          )}
        </div>

        {/* Content */}
        {loading ? (
          <div className="space-y-4">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="glass-card p-6 h-32 shimmer" />
            ))}
          </div>
        ) : error ? (
          <div className="glass-card p-8 text-center">
            <AlertCircle size={32} className="text-red-400 mx-auto mb-3" />
            <p className="text-slate-400 mb-2">{error}</p>
            <button
              onClick={loadSchemes}
              className="text-sm text-ink-400 hover:text-ink-300 transition-colors"
            >
              Try again
            </button>
          </div>
        ) : filtered.length === 0 ? (
          <div className="glass-card p-12 text-center">
            <div className="text-5xl mb-4">🔍</div>
            <h3 className="font-display text-xl font-semibold text-white mb-2">No schemes found</h3>
            <p className="text-slate-500 text-sm">Try a different search term or category filter.</p>
          </div>
        ) : (
          <div className="space-y-4 stagger-children">
            {filtered.map((scheme) => (
              <SchemeCard key={scheme.id} scheme={scheme} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
