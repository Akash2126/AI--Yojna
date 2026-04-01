import { Link } from "react-router-dom";
import { ArrowRight, Shield, Zap, Search, Users, CheckCircle, Star, BarChart3 } from "lucide-react";

const stats = [
  { value: "25+", label: "Government Schemes", icon: "📋" },
  { value: "AI", label: "Powered Analysis", icon: "🤖" },
  { value: "100%", label: "Free to Use", icon: "✅" },
  { value: "Real-time", label: "Eligibility Check", icon: "⚡" },
];

const features = [
  {
    icon: <Zap size={20} />,
    title: "Instant Eligibility Check",
    desc: "Enter your profile once and get a complete list of schemes you qualify for — no manual search needed.",
    color: "text-amber-400 bg-amber-900/20",
  },
  {
    icon: <Shield size={20} />,
    title: "No Hallucination",
    desc: "Our rule-based eligibility engine uses official scheme data, so results are accurate and verifiable.",
    color: "text-emerald-400 bg-emerald-900/20",
  },
  {
    icon: <Search size={20} />,
    title: "AI-Powered Advisor",
    desc: "Ask natural language questions. Our Gemini-powered advisor gives personalized guidance.",
    color: "text-ink-400 bg-ink-900/20",
  },
  {
    icon: <Users size={20} />,
    title: "Vector Semantic Search",
    desc: "FAISS-powered search finds the most relevant schemes even when you don't know the exact name.",
    color: "text-purple-400 bg-purple-900/20",
  },
];

const schemeCategories = [
  { name: "Agriculture", emoji: "🌾", count: 4, color: "border-emerald-800/40 hover:border-emerald-600/60" },
  { name: "Education", emoji: "📚", count: 5, color: "border-blue-800/40 hover:border-blue-600/60" },
  { name: "Health", emoji: "🏥", count: 2, color: "border-red-800/40 hover:border-red-600/60" },
  { name: "Entrepreneurship", emoji: "💼", count: 4, color: "border-amber-800/40 hover:border-amber-600/60" },
  { name: "Housing", emoji: "🏠", count: 1, color: "border-purple-800/40 hover:border-purple-600/60" },
  { name: "Skill Dev", emoji: "🎓", count: 2, color: "border-sky-800/40 hover:border-sky-600/60" },
];

export default function Home() {
  return (
    <div className="min-h-screen pt-20">
      {/* Hero Section */}
      <section className="relative px-6 pt-16 pb-24 overflow-hidden">
        {/* Decorative grid */}
        <div className="absolute inset-0 pointer-events-none">
          <div
            className="absolute inset-0 opacity-[0.04]"
            style={{
              backgroundImage: "linear-gradient(rgba(76,110,245,0.5) 1px, transparent 1px), linear-gradient(90deg, rgba(76,110,245,0.5) 1px, transparent 1px)",
              backgroundSize: "60px 60px",
            }}
          />
        </div>

        <div className="max-w-5xl mx-auto text-center relative z-10">
          {/* Badge */}
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-ink-900/40 border border-ink-700/40 text-ink-300 text-sm font-medium mb-8 animate-fade-in">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            AI-Powered Government Scheme Advisor for India
          </div>

          <h1 className="font-display text-5xl md:text-7xl font-extrabold text-white leading-[1.05] tracking-tight mb-6 animate-fade-up">
            Find Every Scheme
            <br />
            <span className="gradient-text">You Deserve</span>
          </h1>

          <p className="text-lg md:text-xl text-slate-400 max-w-2xl mx-auto leading-relaxed mb-10 animate-fade-up" style={{ animationDelay: "0.1s" }}>
            Tell us who you are. Our AI instantly checks 25+ government schemes and shows exactly
            what you qualify for — with official apply links.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 animate-fade-up" style={{ animationDelay: "0.2s" }}>
            <Link
              to="/check"
              className="inline-flex items-center gap-3 px-8 py-4 rounded-2xl bg-gradient-to-r from-ink-600 to-ink-500 hover:from-ink-500 hover:to-ink-400 text-white font-semibold text-base transition-all duration-200 shadow-glow hover:scale-[1.02] w-full sm:w-auto justify-center"
            >
              <Zap size={18} />
              Check My Eligibility
              <ArrowRight size={16} className="ml-1" />
            </Link>
            <Link
              to="/schemes"
              className="inline-flex items-center gap-2 px-8 py-4 rounded-2xl bg-white/[0.05] hover:bg-white/[0.08] border border-white/[0.12] text-slate-200 font-semibold text-base transition-all duration-200 w-full sm:w-auto justify-center"
            >
              Browse Schemes
            </Link>
          </div>
        </div>
      </section>

      {/* Stats */}
      <section className="px-6 pb-16">
        <div className="max-w-5xl mx-auto grid grid-cols-2 md:grid-cols-4 gap-4 stagger-children">
          {stats.map((stat) => (
            <div key={stat.label} className="glass-card p-6 text-center">
              <div className="text-3xl mb-2">{stat.icon}</div>
              <div className="font-display text-2xl font-bold text-white mb-1">{stat.value}</div>
              <div className="text-xs text-slate-500">{stat.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section className="px-6 py-16 border-t border-white/[0.04]">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="section-title text-white mb-3">How It Works</h2>
            <p className="text-slate-500 max-w-md mx-auto">Three simple steps to discover all government benefits you qualify for.</p>
          </div>

          <div className="grid md:grid-cols-3 gap-6 stagger-children">
            {[
              { step: "01", title: "Enter Your Profile", desc: "Share basic details: age, income, state, occupation. No account needed.", icon: "📝" },
              { step: "02", title: "AI Checks Eligibility", desc: "Our rule engine cross-checks your profile against 25+ official scheme criteria instantly.", icon: "⚡" },
              { step: "03", title: "Get Your Results", desc: "See eligible schemes with benefits, required documents, and official apply links.", icon: "🎯" },
            ].map((item) => (
              <div key={item.step} className="glass-card p-6 relative overflow-hidden">
                <div className="absolute top-4 right-4 font-display text-5xl font-black text-white/[0.03]">
                  {item.step}
                </div>
                <div className="text-3xl mb-4">{item.icon}</div>
                <h3 className="font-display font-semibold text-white text-lg mb-2">{item.title}</h3>
                <p className="text-slate-500 text-sm leading-relaxed">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="px-6 py-16 border-t border-white/[0.04]">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="section-title text-white mb-3">Why Yojana<span className="gradient-text">AI</span></h2>
            <p className="text-slate-500 max-w-md mx-auto">Built with modern AI, structured data, and India's governance in mind.</p>
          </div>

          <div className="grid sm:grid-cols-2 gap-5 stagger-children">
            {features.map((f) => (
              <div key={f.title} className="glass-card p-6 flex gap-4">
                <div className={`w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 ${f.color}`}>
                  {f.icon}
                </div>
                <div>
                  <h3 className="font-display font-semibold text-white mb-1">{f.title}</h3>
                  <p className="text-sm text-slate-500 leading-relaxed">{f.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Categories */}
      <section className="px-6 py-16 border-t border-white/[0.04]">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-10">
            <h2 className="section-title text-white mb-3">Browse by Category</h2>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-3">
            {schemeCategories.map((cat) => (
              <Link
                key={cat.name}
                to={`/schemes?category=${cat.name.toLowerCase()}`}
                className={`glass-card p-4 text-center border transition-all duration-200 hover:-translate-y-1 ${cat.color}`}
              >
                <div className="text-2xl mb-2">{cat.emoji}</div>
                <div className="text-xs font-semibold text-white">{cat.name}</div>
                <div className="text-[10px] text-slate-600 mt-0.5">{cat.count} schemes</div>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Banner */}
      <section className="px-6 py-16">
        <div className="max-w-3xl mx-auto">
          <div className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-ink-900/60 to-ink-800/30 border border-ink-700/30 p-10 text-center">
            <div className="absolute inset-0 bg-gradient-to-br from-ink-600/10 to-transparent" />
            <div className="relative z-10">
              <div className="text-4xl mb-4">🇮🇳</div>
              <h2 className="font-display text-3xl font-bold text-white mb-3">
                Don't Miss Out on Benefits You Deserve
              </h2>
              <p className="text-slate-400 mb-8 max-w-md mx-auto">
                Crores of eligible citizens miss out on government schemes every year. Check yours in 60 seconds.
              </p>
              <Link
                to="/check"
                className="inline-flex items-center gap-2 px-8 py-4 rounded-2xl bg-white text-ink-900 font-bold text-base hover:bg-slate-100 transition-all duration-200 hover:scale-[1.02]"
              >
                Check Eligibility — It's Free
                <ArrowRight size={16} />
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
