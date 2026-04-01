import { useLocation, useNavigate, Link } from "react-router-dom";
import { useEffect, useState } from "react";
import { CheckCircle, XCircle, ArrowLeft, Sparkles, Share2, Download, MessageCircle, Trophy, TrendingUp } from "lucide-react";
import SchemeCard from "../components/SchemeCard";

const categoryColors = {
  agriculture: "bg-emerald-500",
  education: "bg-blue-500",
  health: "bg-red-500",
  entrepreneurship: "bg-amber-500",
  housing: "bg-purple-500",
  welfare: "bg-pink-500",
  pension: "bg-cyan-500",
  default: "bg-slate-500",
};

function StatCard({ value, label, color = "text-ink-400", icon }) {
  return (
    <div className="glass-card p-5 text-center">
      <div className="text-2xl mb-1">{icon}</div>
      <div className={`font-display text-3xl font-bold ${color} mb-1 animate-count-up`}>{value}</div>
      <div className="text-xs text-slate-500">{label}</div>
    </div>
  );
}

export default function Results() {
  const location = useLocation();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState("eligible");
  const [filter, setFilter] = useState("all");

  const { result, profile } = location.state || {};

  useEffect(() => {
    if (!result) navigate("/check");
  }, [result, navigate]);

  if (!result) return null;

  const { eligible_schemes = [], ai_explanation = "", total_eligible = 0, profile_summary } = result;

  // Get unique categories from eligible schemes
  const categories = ["all", ...new Set(eligible_schemes.map((s) => s.category?.toLowerCase()))].filter(Boolean);

  const filteredSchemes =
    filter === "all"
      ? eligible_schemes
      : eligible_schemes.filter((s) => s.category?.toLowerCase() === filter);

  // Category breakdown for chart
  const catBreakdown = {};
  eligible_schemes.forEach((s) => {
    const cat = s.category || "other";
    catBreakdown[cat] = (catBreakdown[cat] || 0) + 1;
  });

  return (
    <div className="min-h-screen pt-24 pb-16 px-6">
      <div className="max-w-4xl mx-auto">
        {/* Back button */}
        <button
          onClick={() => navigate("/check")}
          className="inline-flex items-center gap-2 text-slate-500 hover:text-slate-300 text-sm mb-8 transition-colors"
        >
          <ArrowLeft size={14} />
          Edit Profile
        </button>

        {/* Results Header */}
        <div className="text-center mb-10">
          {total_eligible > 0 ? (
            <>
              <div className="text-5xl mb-4 animate-bounce">🎉</div>
              <h1 className="font-display text-4xl md:text-5xl font-extrabold text-white mb-2">
                You qualify for{" "}
                <span className="gradient-text">{total_eligible} scheme{total_eligible !== 1 ? "s" : ""}</span>
              </h1>
              <p className="text-slate-400 text-lg">
                Hi <strong className="text-slate-200">{result.user_name}</strong>, here are all the government schemes you're eligible for.
              </p>
            </>
          ) : (
            <>
              <div className="text-5xl mb-4">😕</div>
              <h1 className="font-display text-4xl font-extrabold text-white mb-2">
                No matches found
              </h1>
              <p className="text-slate-400">
                Your current profile doesn't match available scheme criteria. Try the AI Advisor for guidance.
              </p>
            </>
          )}
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8 stagger-children">
          <StatCard value={total_eligible} label="Eligible Schemes" color="text-emerald-400" icon="✅" />
          <StatCard value={profile_summary?.age} label="Your Age" color="text-ink-400" icon="👤" />
          <StatCard
            value={`₹${((profile_summary?.income || 0) / 100000).toFixed(1)}L`}
            label="Annual Income"
            color="text-saffron-400"
            icon="💰"
          />
          <StatCard value={Object.keys(catBreakdown).length} label="Categories" color="text-purple-400" icon="📂" />
        </div>

        {/* AI Explanation Card */}
        {ai_explanation && (
          <div className="mb-8 relative overflow-hidden rounded-2xl border border-ink-700/40 bg-gradient-to-br from-ink-900/50 to-ink-800/20 p-6">
            <div className="absolute top-0 right-0 w-32 h-32 bg-ink-500/5 rounded-full blur-2xl" />
            <div className="relative flex items-start gap-4">
              <div className="w-10 h-10 rounded-xl bg-ink-600/30 border border-ink-500/30 flex items-center justify-center flex-shrink-0">
                <Sparkles size={16} className="text-ink-400" />
              </div>
              <div>
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-xs font-semibold text-ink-400 uppercase tracking-wide">AI Explanation</span>
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-ink-800/50 border border-ink-700/40 text-ink-500">Gemini Powered</span>
                </div>
                <p className="text-slate-300 leading-relaxed text-sm">{ai_explanation}</p>
              </div>
            </div>
          </div>
        )}

        {/* Category Breakdown */}
        {Object.keys(catBreakdown).length > 0 && (
          <div className="glass-card p-6 mb-8">
            <div className="flex items-center gap-2 mb-4">
              <TrendingUp size={16} className="text-slate-500" />
              <span className="text-sm font-semibold text-slate-400">Category Breakdown</span>
            </div>
            <div className="space-y-3">
              {Object.entries(catBreakdown)
                .sort((a, b) => b[1] - a[1])
                .map(([cat, count]) => {
                  const pct = Math.round((count / total_eligible) * 100);
                  const barColor = categoryColors[cat.toLowerCase()] || categoryColors.default;
                  return (
                    <div key={cat} className="flex items-center gap-3">
                      <span className="text-xs text-slate-500 capitalize w-28 truncate">{cat}</span>
                      <div className="flex-1 h-1.5 bg-white/[0.05] rounded-full overflow-hidden">
                        <div
                          className={`h-full rounded-full ${barColor} transition-all duration-1000`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                      <span className="text-xs text-slate-500 w-6 text-right">{count}</span>
                    </div>
                  );
                })}
            </div>
          </div>
        )}

        {/* Filter tabs */}
        {categories.length > 1 && (
          <div className="flex gap-2 flex-wrap mb-6">
            {categories.map((cat) => (
              <button
                key={cat}
                onClick={() => setFilter(cat)}
                className={`px-4 py-1.5 rounded-lg text-xs font-medium transition-all duration-200 capitalize ${
                  filter === cat
                    ? "bg-ink-600/25 border-ink-500/50 text-ink-300 border"
                    : "bg-white/[0.03] border border-white/[0.07] text-slate-500 hover:text-slate-300"
                }`}
              >
                {cat} {cat === "all" ? `(${total_eligible})` : `(${catBreakdown[cat] || 0})`}
              </button>
            ))}
          </div>
        )}

        {/* Schemes List */}
        {filteredSchemes.length > 0 ? (
          <div className="space-y-4 stagger-children">
          {filteredSchemes.map((scheme, i) => (
              <SchemeCard
                key={scheme.id}
                scheme={scheme}
                showEligibility={true}
                rank={filter === "all" ? i + 1 : undefined}
                userProfile={profile}
              />
            ))}
          </div>
        ) : (
          <div className="text-center py-12 glass-card">
            <div className="text-4xl mb-3">🔍</div>
            <p className="text-slate-500">No schemes in this category match your profile.</p>
          </div>
        )}

        {/* Action Buttons */}
        <div className="mt-10 grid sm:grid-cols-2 gap-4">
          <Link
            to="/advisor"
            state={{ profile }}
            className="flex items-center justify-center gap-2 p-4 rounded-2xl bg-gradient-to-r from-saffron-700/40 to-saffron-600/20 border border-saffron-700/40 text-saffron-300 font-semibold text-sm hover:border-saffron-600/60 transition-all duration-200 hover:-translate-y-0.5"
          >
            <MessageCircle size={16} />
            Ask AI Advisor for Guidance
          </Link>
          <button
            onClick={() => navigate("/check")}
            className="flex items-center justify-center gap-2 p-4 rounded-2xl bg-white/[0.04] border border-white/[0.08] text-slate-300 font-semibold text-sm hover:bg-white/[0.07] transition-all duration-200 hover:-translate-y-0.5"
          >
            <ArrowLeft size={16} />
            Check Different Profile
          </button>
        </div>

        {/* Disclaimer */}
        <div className="mt-8 p-4 rounded-xl bg-yellow-900/10 border border-yellow-800/20">
          <p className="text-xs text-yellow-700 text-center">
            ⚠️ Results are for informational purposes only. Always verify eligibility on official government portals before applying.
          </p>
        </div>
      </div>
    </div>
  );
}
