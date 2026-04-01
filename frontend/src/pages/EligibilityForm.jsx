import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Loader2, ChevronRight, AlertCircle, User, MapPin, Briefcase, IndianRupee, Users } from "lucide-react";
import { checkEligibility } from "../utils/api";

const INDIAN_STATES = [
  "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
  "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
  "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram",
  "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
  "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
  "Andaman and Nicobar Islands", "Chandigarh", "Delhi", "Jammu & Kashmir",
  "Ladakh", "Lakshadweep", "Puducherry"
];

const OCCUPATIONS = [
  { value: "student", label: "Student", emoji: "📚", desc: "School/College student" },
  { value: "farmer", label: "Farmer", emoji: "🌾", desc: "Agricultural worker" },
  { value: "entrepreneur", label: "Entrepreneur", emoji: "💼", desc: "Business owner/self-employed" },
  { value: "others", label: "Others", emoji: "👤", desc: "Employed/other professions" },
];

const CATEGORIES = [
  { value: "", label: "General", emoji: "🔵" },
  { value: "SC", label: "SC (Scheduled Caste)", emoji: "🟠" },
  { value: "ST", label: "ST (Scheduled Tribe)", emoji: "🟢" },
  { value: "OBC", label: "OBC (Other Backward Class)", emoji: "🟡" },
];

const INCOME_RANGES = [
  { label: "Below ₹1 Lakh", value: 100000 },
  { label: "₹1–2 Lakh", value: 200000 },
  { label: "₹2–5 Lakh", value: 500000 },
  { label: "₹5–10 Lakh", value: 1000000 },
  { label: "Above ₹10 Lakh", value: 5000000 },
];

function FormSection({ title, icon, children }) {
  return (
    <div className="glass-card p-6 md:p-8">
      <div className="flex items-center gap-3 mb-6">
        <div className="w-9 h-9 rounded-xl bg-ink-600/20 border border-ink-500/30 flex items-center justify-center text-ink-400">
          {icon}
        </div>
        <h2 className="font-display font-semibold text-white text-lg">{title}</h2>
      </div>
      {children}
    </div>
  );
}

export default function EligibilityForm() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    name: "",
    age: "",
    income: "",
    state: "",
    occupation: "",
    category: "",
    gender: "",
  });

  const handleChange = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    if (error) setError("");
  };

  const validate = () => {
    if (!form.name.trim()) return "Please enter your name.";
    if (!form.age || form.age < 1 || form.age > 120) return "Please enter a valid age (1–120).";
    if (!form.income && form.income !== 0) return "Please select your income range.";
    if (!form.state) return "Please select your state.";
    if (!form.occupation) return "Please select your occupation.";
    return null;
  };

  const handleSubmit = async () => {
    const validationError = validate();
    if (validationError) {
      setError(validationError);
      return;
    }

    setLoading(true);
    setError("");

    try {
      const payload = {
        name: form.name.trim(),
        age: parseInt(form.age),
        income: parseFloat(form.income),
        state: form.state,
        occupation: form.occupation,
        category: form.category || null,
        gender: form.gender || null,
      };

      const result = await checkEligibility(payload);
      navigate("/results", { state: { result, profile: payload } });
    } catch (err) {
      setError(err.message || "Failed to check eligibility. Make sure the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen pt-24 pb-16 px-6">
      <div className="max-w-2xl mx-auto">
        {/* Header */}
        <div className="text-center mb-10">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-ink-900/40 border border-ink-700/40 text-ink-300 text-xs font-medium mb-4">
            ⚡ Takes less than 60 seconds
          </div>
          <h1 className="font-display text-4xl md:text-5xl font-extrabold text-white mb-3 tracking-tight">
            Your Eligibility
            <br />
            <span className="gradient-text">Profile</span>
          </h1>
          <p className="text-slate-400 text-base max-w-sm mx-auto">
            Fill in your details to discover which government schemes you qualify for.
          </p>
        </div>

        <div className="space-y-4">
          {/* Personal Info */}
          <FormSection title="Personal Information" icon={<User size={16} />}>
            <div className="grid sm:grid-cols-2 gap-5">
              <div>
                <label className="label-text">Full Name *</label>
                <input
                  type="text"
                  value={form.name}
                  onChange={(e) => handleChange("name", e.target.value)}
                  placeholder="e.g. Ramesh Kumar"
                  className="input-field"
                />
              </div>
              <div>
                <label className="label-text">Age *</label>
                <input
                  type="number"
                  value={form.age}
                  onChange={(e) => handleChange("age", e.target.value)}
                  placeholder="e.g. 28"
                  min={1}
                  max={120}
                  className="input-field"
                />
              </div>
            </div>

            {/* Gender */}
            <div className="mt-5">
              <label className="label-text">Gender</label>
              <div className="flex gap-3 flex-wrap">
                {["Male", "Female", "Other"].map((g) => (
                  <button
                    key={g}
                    type="button"
                    onClick={() => handleChange("gender", g)}
                    className={`px-5 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 ${
                      form.gender === g
                        ? "bg-ink-600/30 border-ink-500/60 text-ink-300 border"
                        : "bg-white/[0.03] border border-white/[0.08] text-slate-500 hover:border-white/[0.15] hover:text-slate-300"
                    }`}
                  >
                    {g}
                  </button>
                ))}
              </div>
            </div>
          </FormSection>

          {/* Income */}
          <FormSection title="Annual Income" icon={<IndianRupee size={16} />}>
            <label className="label-text">Select Income Range *</label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {INCOME_RANGES.map((range) => (
                <button
                  key={range.value}
                  type="button"
                  onClick={() => handleChange("income", range.value)}
                  className={`flex items-center justify-between p-3.5 rounded-xl text-sm font-medium text-left transition-all duration-200 ${
                    parseFloat(form.income) === range.value
                      ? "bg-ink-600/25 border-ink-500/50 text-white border"
                      : "bg-white/[0.03] border border-white/[0.07] text-slate-400 hover:border-white/[0.15] hover:text-slate-200"
                  }`}
                >
                  {range.label}
                  {parseFloat(form.income) === range.value && (
                    <div className="w-2 h-2 rounded-full bg-ink-400" />
                  )}
                </button>
              ))}
            </div>
          </FormSection>

          {/* Location */}
          <FormSection title="Location" icon={<MapPin size={16} />}>
            <label className="label-text">State of Residence *</label>
            <select
              value={form.state}
              onChange={(e) => handleChange("state", e.target.value)}
              className="w-full px-4 py-3 bg-slate-800 text-gray-200 border border-slate-600 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="">Select your state</option>
              {INDIAN_STATES.map((state) => (
                <option key={state} value={state}>
                  {state}
                </option>
              ))}
            </select>
          </FormSection>

          {/* Occupation */}
          <FormSection title="Occupation" icon={<Briefcase size={16} />}>
            <label className="label-text">What best describes you? *</label>
            <div className="grid grid-cols-2 gap-3">
              {OCCUPATIONS.map((occ) => (
                <button
                  key={occ.value}
                  type="button"
                  onClick={() => handleChange("occupation", occ.value)}
                  className={`p-4 rounded-xl text-left transition-all duration-200 ${
                    form.occupation === occ.value
                      ? "bg-ink-600/25 border-ink-500/50 border"
                      : "bg-white/[0.03] border border-white/[0.07] hover:border-white/[0.15]"
                  }`}
                >
                  <div className="text-2xl mb-1.5">{occ.emoji}</div>
                  <div className={`text-sm font-semibold ${form.occupation === occ.value ? "text-ink-300" : "text-slate-300"}`}>
                    {occ.label}
                  </div>
                  <div className="text-[11px] text-slate-600 mt-0.5">{occ.desc}</div>
                </button>
              ))}
            </div>
          </FormSection>

          {/* Category */}
          <FormSection title="Social Category" icon={<Users size={16} />}>
            <label className="label-text">Category (optional)</label>
            <div className="grid grid-cols-2 gap-3">
              {CATEGORIES.map((cat) => (
                <button
                  key={cat.value}
                  type="button"
                  onClick={() => handleChange("category", cat.value)}
                  className={`flex items-center gap-2.5 p-3.5 rounded-xl text-sm font-medium text-left transition-all duration-200 ${
                    form.category === cat.value
                      ? "bg-ink-600/25 border-ink-500/50 text-white border"
                      : "bg-white/[0.03] border border-white/[0.07] text-slate-400 hover:border-white/[0.15] hover:text-slate-200"
                  }`}
                >
                  <span>{cat.emoji}</span>
                  <span>{cat.label}</span>
                </button>
              ))}
            </div>
          </FormSection>
        </div>

        {/* Error */}
        {error && (
          <div className="mt-5 flex items-start gap-3 p-4 rounded-xl bg-red-900/20 border border-red-800/40">
            <AlertCircle size={16} className="text-red-400 mt-0.5 flex-shrink-0" />
            <p className="text-sm text-red-300">{error}</p>
          </div>
        )}

        {/* Submit */}
        <div className="mt-6">
          <button
            onClick={handleSubmit}
            disabled={loading}
            className="w-full flex items-center justify-center gap-3 py-4 rounded-2xl bg-gradient-to-r from-ink-600 to-ink-500 hover:from-ink-500 hover:to-ink-400 text-white font-bold text-base transition-all duration-200 shadow-glow hover:scale-[1.01] disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:scale-100"
          >
            {loading ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                Checking eligibility...
              </>
            ) : (
              <>
                Check My Eligibility
                <ChevronRight size={18} />
              </>
            )}
          </button>
          <p className="text-center text-xs text-slate-600 mt-3">
            Your data is processed locally. We don't store personal information.
          </p>
        </div>
      </div>
    </div>
  );
}

