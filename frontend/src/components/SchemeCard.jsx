import { ExternalLink, CheckCircle, FileText, ChevronDown, ChevronUp, Tag, BookOpen, Loader2 } from "lucide-react";
import { useState } from "react";
import { getApplicationGuide } from "../utils/api";

const categoryColors = {
  agriculture: "text-emerald-400 bg-emerald-900/20 border-emerald-800/40",
  education: "text-blue-400 bg-blue-900/20 border-blue-800/40",
  health: "text-red-400 bg-red-900/20 border-red-800/40",
  entrepreneurship: "text-amber-400 bg-amber-900/20 border-amber-800/40",
  housing: "text-purple-400 bg-purple-900/20 border-purple-800/40",
  welfare: "text-pink-400 bg-pink-900/20 border-pink-800/40",
  pension: "text-cyan-400 bg-cyan-900/20 border-cyan-800/40",
  livelihood: "text-teal-400 bg-teal-900/20 border-teal-800/40",
  employment: "text-orange-400 bg-orange-900/20 border-orange-800/40",
  labour: "text-yellow-400 bg-yellow-900/20 border-yellow-800/40",
  savings: "text-violet-400 bg-violet-900/20 border-violet-800/40",
  "skill development": "text-sky-400 bg-sky-900/20 border-sky-800/40",
};

const categoryIcons = {
  agriculture: "🌾",
  education: "📚",
  health: "🏥",
  entrepreneurship: "💼",
  housing: "🏠",
  welfare: "🤝",
  pension: "🎯",
  livelihood: "🌱",
  employment: "⚒️",
  labour: "👷",
  savings: "💰",
  "skill development": "🎓",
};

export default function SchemeCard({ scheme, showEligibility = false, rank, userProfile }) {
  const [expanded, setExpanded] = useState(false);
  const [showGuide, setShowGuide] = useState(false);
  const [guideLoading, setGuideLoading] = useState(false);
  const [applicationGuide, setApplicationGuide] = useState(null);

  const cat = scheme.category?.toLowerCase() || "default";
  const colorClass = categoryColors[cat] || "text-slate-400 bg-slate-800/20 border-slate-700/40";
  const icon = categoryIcons[cat] || "📋";

  const handleGetApplicationGuide = async (e) => {
    e.stopPropagation();
    
    if (showGuide) {
      setShowGuide(false);
      return;
    }
    
    if (applicationGuide) {
      setShowGuide(true);
      return;
    }
    
    if (!userProfile) {
      alert("Please provide your profile information to get the application guide.");
      return;
    }
    
    setGuideLoading(true);
    try {
      const response = await getApplicationGuide(scheme.scheme_name, userProfile);
      setApplicationGuide(response.application_guide);
      setShowGuide(true);
    } catch (error) {
      console.error("Error fetching application guide:", error);
      alert("Failed to load application guide. Please try again.");
    } finally {
      setGuideLoading(false);
    }
  };

  return (
    <div className="glass-card p-6 group cursor-pointer" onClick={() => setExpanded(!expanded)}>
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-4 flex-1 min-w-0">
          {/* Icon & Rank */}
          <div className="relative flex-shrink-0">
            <div className="w-11 h-11 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center text-xl">
              {icon}
            </div>
            {rank && (
              <div className="absolute -top-1.5 -right-1.5 w-5 h-5 rounded-full bg-ink-600 border border-ink-500/50 flex items-center justify-center">
                <span className="text-[9px] font-bold text-white">{rank}</span>
              </div>
            )}
          </div>

          {/* Content */}
          <div className="flex-1 min-w-0">
            <div className="flex flex-wrap items-center gap-2 mb-1.5">
              <span className={`tag-badge border text-[10px] uppercase tracking-wide ${colorClass}`}>
                {scheme.category}
              </span>
              {scheme.state && scheme.state !== "all" && (
                <span className="tag-badge text-[10px] text-slate-500 bg-slate-800/30 border border-slate-700/30">
                  {scheme.state} only
                </span>
              )}
            </div>

            <h3 className="font-display font-semibold text-white text-base leading-snug mb-1.5 group-hover:text-ink-300 transition-colors">
              {scheme.scheme_name}
            </h3>

            {scheme.description && (
              <p className="text-sm text-slate-500 leading-relaxed line-clamp-2">
                {scheme.description}
              </p>
            )}
          </div>
        </div>

        {/* Expand arrow */}
        <button className="flex-shrink-0 p-1.5 rounded-lg hover:bg-white/[0.06] text-slate-500 hover:text-slate-300 transition-all">
          {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
        </button>
      </div>

      {/* Benefits Preview */}
      <div className="mt-4 pt-4 border-t border-white/[0.06]">
        <div className="flex items-start gap-2">
          <CheckCircle size={14} className="text-emerald-400 mt-0.5 flex-shrink-0" />
          <p className="text-sm text-slate-300 leading-relaxed line-clamp-2">
            <span className="text-slate-500 mr-1">Benefits:</span>
            {scheme.benefits}
          </p>
        </div>
      </div>

      {/* Eligibility Reasons (when shown from results page) */}
      {showEligibility && scheme.eligibility_reasons && (
        <div className="mt-3 pt-3 border-t border-white/[0.06]">
          <div className="flex items-center gap-1.5 mb-2">
            <CheckCircle size={12} className="text-emerald-400" />
            <span className="text-[10px] font-semibold text-emerald-400 uppercase tracking-wide">Why you qualify</span>
          </div>
          <div className="space-y-1">
            {scheme.eligibility_reasons.slice(0, 3).map((reason, i) => (
              <div key={i} className="flex items-start gap-2">
                <div className="w-1 h-1 rounded-full bg-ink-400 mt-1.5 flex-shrink-0" />
                <span className="text-xs text-slate-400 leading-relaxed">{reason}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Expanded Details */}
      {expanded && (
        <div className="mt-4 pt-4 border-t border-white/[0.06] space-y-4 animate-fade-in">
          {/* Age & Income */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <InfoChip label="Min Age" value={`${scheme.min_age} yrs`} />
            <InfoChip label="Max Age" value={`${scheme.max_age} yrs`} />
            <InfoChip
              label="Income Limit"
              value={scheme.income_limit >= 9999999 ? "No limit" : `₹${(scheme.income_limit / 100000).toFixed(1)}L`}
            />
            <InfoChip label="Occupations" value={(scheme.occupation || []).join(", ")} />
          </div>

          {/* Documents */}
          {scheme.required_documents?.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-2">
                <FileText size={13} className="text-slate-500" />
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
                  Required Documents
                </span>
              </div>
              <div className="flex flex-wrap gap-2">
                {scheme.required_documents.map((doc, i) => (
                  <span key={i} className="text-xs px-2.5 py-1 rounded-lg bg-white/[0.04] border border-white/[0.07] text-slate-400">
                    {doc}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Tags */}
          {scheme.tags?.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {scheme.tags.map((tag, i) => (
                <span key={i} className="flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-md bg-ink-900/20 border border-ink-800/30 text-ink-400">
                  <Tag size={8} />
                  {tag}
                </span>
              ))}
            </div>
          )}

          {/* Apply Button and Get Application Guide */}
          <div className="flex flex-col sm:flex-row gap-3 justify-end">
            <button
              onClick={handleGetApplicationGuide}
              disabled={guideLoading}
              className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-saffron-700/40 to-saffron-600/20 border border-saffron-700/40 text-saffron-300 text-sm font-semibold transition-all duration-200 hover:border-saffron-600/60 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {guideLoading ? (
                <>
                  <Loader2 size={13} className="animate-spin" />
                  Loading Guide...
                </>
              ) : (
                <>
                  <BookOpen size={13} />
                  {showGuide ? "Hide Guide" : "Get Application Guide"}
                </>
              )}
            </button>
            <a
              href={scheme.apply_link}
              target="_blank"
              rel="noopener noreferrer"
              onClick={(e) => e.stopPropagation()}
              className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-ink-600 to-ink-500 hover:from-ink-500 hover:to-ink-400 text-white text-sm font-semibold transition-all duration-200 shadow-glow hover:scale-[1.02]"
            >
              Apply Now
              <ExternalLink size={13} />
            </a>
          </div>
        </div>
      )}

      {/* Application Guide Section */}
      {showGuide && applicationGuide && (
        <div className="mt-4 pt-4 border-t border-saffron-700/30 animate-fade-in">
          <div className="p-4 rounded-xl bg-gradient-to-br from-saffron-900/20 to-amber-900/10 border border-saffron-700/30">
            <div className="flex items-center gap-2 mb-4">
              <BookOpen size={16} className="text-saffron-400" />
              <span className="text-sm font-semibold text-saffron-400">AI Application Guide</span>
            </div>
            
            {/* Why You Qualify */}
            <div className="mb-4">
              <div className="flex items-center gap-1.5 mb-2">
                <CheckCircle size={12} className="text-emerald-400" />
                <span className="text-xs font-semibold text-emerald-400 uppercase tracking-wide">Why you qualify</span>
              </div>
              <p className="text-sm text-slate-300 leading-relaxed">{applicationGuide.why_you_qualify}</p>
            </div>

            {/* Benefits */}
            <div className="mb-4">
              <div className="flex items-center gap-1.5 mb-2">
                <CheckCircle size={12} className="text-amber-400" />
                <span className="text-xs font-semibold text-amber-400 uppercase tracking-wide">Benefits</span>
              </div>
              <p className="text-sm text-slate-300 leading-relaxed">{applicationGuide.benefits}</p>
            </div>

            {/* Steps to Apply */}
            <div className="mb-4">
              <div className="flex items-center gap-1.5 mb-2">
                <span className="text-xs font-semibold text-blue-400 uppercase tracking-wide">Steps to Apply</span>
              </div>
              <ol className="space-y-2">
                {(applicationGuide.steps_to_apply || []).map((step, index) => (
                  <li key={index} className="flex items-start gap-2 text-sm text-slate-300">
                    <span className="flex-shrink-0 w-5 h-5 rounded-full bg-blue-500/20 border border-blue-500/30 flex items-center justify-center text-[10px] font-semibold text-blue-400">
                      {index + 1}
                    </span>
                    <span className="leading-relaxed">{step.replace(/^\d+\.\s*/, '')}</span>
                  </li>
                ))}
              </ol>
            </div>

            {/* Required Documents */}
            <div>
              <div className="flex items-center gap-1.5 mb-2">
                <FileText size={12} className="text-purple-400" />
                <span className="text-xs font-semibold text-purple-400 uppercase tracking-wide">Required Documents</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {(applicationGuide.required_documents || []).map((doc, index) => (
                  <span key={index} className="text-xs px-2.5 py-1 rounded-lg bg-purple-500/10 border border-purple-500/20 text-purple-300">
                    {doc}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function InfoChip({ label, value }) {
  return (
    <div className="px-3 py-2 rounded-lg bg-white/[0.03] border border-white/[0.06]">
      <p className="text-[9px] font-semibold text-slate-600 uppercase tracking-wide mb-0.5">{label}</p>
      <p className="text-xs font-medium text-slate-300 truncate">{value}</p>
    </div>
  );
}
