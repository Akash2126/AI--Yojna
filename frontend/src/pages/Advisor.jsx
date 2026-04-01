import { useState, useRef, useEffect } from "react";
import { useLocation } from "react-router-dom";
import { Send, Loader2, Sparkles, Bot, User, Lightbulb, RefreshCw } from "lucide-react";
import { streamAdvisorRecommendations } from "../utils/api";

const SUGGESTED_QUERIES = [
  "Which schemes should I apply for first?",
  "What documents do I need to apply?",
  "Are there any schemes for skill development?",
  "How can I get financial help for my business?",
  "What health schemes am I eligible for?",
  "Are there any state-specific schemes for me?",
];

const DEFAULT_PROFILE = {
  name: "User",
  age: 25,
  income: 200000,
  state: "Delhi",
  occupation: "student",
  category: "General",
  gender: "Male",
};

function MessageBubble({ message }) {
  const isUser = message.role === "user";

  return (
    <div className={`flex gap-3 ${isUser ? "flex-row-reverse" : "flex-row"} animate-slide-in-right`}>
      <div className={`w-8 h-8 rounded-xl flex items-center justify-center flex-shrink-0 ${
        isUser
          ? "bg-ink-600/30 border border-ink-500/30"
          : "bg-gradient-to-br from-saffron-700/30 to-ink-700/30 border border-white/[0.08]"
      }`}>
        {isUser ? <User size={14} className="text-ink-400" /> : <Bot size={14} className="text-saffron-400" />}
      </div>

      <div className={`max-w-[78%] ${isUser ? "items-end" : "items-start"} flex flex-col gap-1`}>
        <div className={`px-4 py-3 rounded-2xl text-sm leading-relaxed ${
          isUser
            ? "bg-ink-600/30 border border-ink-500/30 text-slate-200 rounded-tr-sm"
            : "bg-white/[0.05] border border-white/[0.08] text-slate-300 rounded-tl-sm"
        }`}>
          {message.content}
        </div>
        {message.timestamp && (
          <span className="text-[10px] text-slate-700 px-1">
            {new Date(message.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
          </span>
        )}
      </div>
    </div>
  );
}

export default function Advisor() {
  const location = useLocation();
  const [profile, setProfile] = useState(location.state?.profile || DEFAULT_PROFILE);
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: `Hello! 👋 I'm your AI Government Scheme Advisor, powered by Google Gemini.\n\nI can help you understand which schemes you qualify for, what documents you need, and guide you through the application process.\n\nWhat would you like to know?`,
      timestamp: new Date().toISOString(),
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [showProfile, setShowProfile] = useState(false);
  const messagesEndRef = useRef(null);
  
  // Session ID for conversation memory - persists across messages in this chat
  const sessionId = useRef(crypto.randomUUID());

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async (text) => {
    const userMessage = text || input.trim();
    if (!userMessage || loading) return;

    setInput("");
    const userMsg = {
      role: "user",
      content: userMessage,
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);

    // Create empty AI message that will be updated incrementally
    const aiMsg = {
      role: "assistant",
      content: "",
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, aiMsg]);

    // Track schemes from streaming response (for potential future use)
    let streamingSchemes = [];

    // Use streaming API with session_id for conversation memory
    streamAdvisorRecommendations(
      profile,
      userMessage,
      sessionId.current,
      // onChunk callback
      (chunkData) => {
        if (chunkData.type === "schemes") {
          // Store schemes for reference (not displayed as they're in the AI response)
          streamingSchemes = chunkData.data;
        } else if (chunkData.type === "chunk") {
          // Update the AI message with the new chunk
          setMessages((prev) => {
            const updated = [...prev];
            const lastIndex = updated.length - 1;
            if (lastIndex >= 0 && updated[lastIndex].role === "assistant") {
              updated[lastIndex] = {
                ...updated[lastIndex],
                content: updated[lastIndex].content + chunkData.data,
              };
            }
            return updated;
          });
        }
      },
      // onDone callback - AI response already includes scheme info, no need to add more
      () => {
        setLoading(false);
        // The AI response already includes scheme names in a structured format,
        // so we don't need to append them again here
      },
      // onError callback
      (error) => {
        setLoading(false);
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: `⚠️ I couldn't connect to the backend. Please make sure the FastAPI server is running on port 8000.\n\nError: ${error.message}`,
            timestamp: new Date().toISOString(),
          },
        ]);
      }
    );
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const clearChat = () => {
    // Generate a new session ID when clearing chat to start fresh
    sessionId.current = crypto.randomUUID();
    setMessages([{
      role: "assistant",
      content: "Chat cleared! How can I help you today?",
      timestamp: new Date().toISOString(),
    }]);
  };

  return (
    <div className="min-h-screen pt-24 pb-6 px-6">
      <div className="max-w-4xl mx-auto h-[calc(100vh-120px)] flex gap-5">
        {/* Sidebar */}
        <div className="hidden lg:flex flex-col gap-4 w-64 flex-shrink-0">
          {/* Profile Card */}
          <div className="glass-card p-5">
            <div className="flex items-center gap-2 mb-4">
              <div className="w-8 h-8 rounded-xl bg-ink-600/20 flex items-center justify-center">
                <User size={14} className="text-ink-400" />
              </div>
              <span className="text-sm font-semibold text-white">Your Profile</span>
            </div>
            <div className="space-y-2">
              {[
                { label: "Name", value: profile.name },
                { label: "Age", value: `${profile.age} years` },
                { label: "Income", value: `₹${((profile.income || 0) / 100000).toFixed(1)}L/yr` },
                { label: "State", value: profile.state },
                { label: "Occupation", value: profile.occupation },
                { label: "Category", value: profile.category || "General" },
              ].map((item) => (
                <div key={item.label} className="flex justify-between text-xs">
                  <span className="text-slate-600">{item.label}</span>
                  <span className="text-slate-400 font-medium capitalize">{item.value}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Suggested Queries */}
          <div className="glass-card p-5 flex-1">
            <div className="flex items-center gap-2 mb-4">
              <Lightbulb size={14} className="text-amber-400" />
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wide">Suggested Questions</span>
            </div>
            <div className="space-y-2">
              {SUGGESTED_QUERIES.map((q) => (
                <button
                  key={q}
                  onClick={() => sendMessage(q)}
                  disabled={loading}
                  className="w-full text-left text-xs px-3 py-2.5 rounded-xl bg-white/[0.03] border border-white/[0.06] text-slate-500 hover:text-slate-200 hover:bg-white/[0.06] hover:border-white/[0.12] transition-all duration-200 leading-relaxed"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Chat Area */}
        <div className="flex-1 flex flex-col glass-card overflow-hidden">
          {/* Chat Header */}
          <div className="px-5 py-4 border-b border-white/[0.06] flex items-center justify-between flex-shrink-0">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-saffron-700/30 to-ink-700/30 border border-white/[0.08] flex items-center justify-center">
                <Bot size={16} className="text-saffron-400" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold text-white">Scheme Advisor</span>
                  <div className="flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-emerald-900/30 border border-emerald-800/40">
                    <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                    <span className="text-[10px] text-emerald-400">Online</span>
                  </div>
                </div>
                <p className="text-[11px] text-slate-600">Powered by Google Gemini + FAISS RAG</p>
              </div>
            </div>
            <button
              onClick={clearChat}
              className="p-2 rounded-lg hover:bg-white/[0.06] text-slate-600 hover:text-slate-400 transition-all"
              title="Clear chat"
            >
              <RefreshCw size={14} />
            </button>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto px-5 py-5 space-y-5">
            {messages.map((msg, i) => (
              <MessageBubble key={i} message={msg} />
            ))}

            {/* Loading indicator */}
            {loading && (
              <div className="flex gap-3">
                <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-saffron-700/30 to-ink-700/30 border border-white/[0.08] flex items-center justify-center">
                  <Bot size={14} className="text-saffron-400" />
                </div>
                <div className="px-4 py-3 rounded-2xl rounded-tl-sm bg-white/[0.05] border border-white/[0.08] flex items-center gap-2">
                  <div className="flex gap-1">
                    {[0, 1, 2].map((i) => (
                      <div
                        key={i}
                        className="w-1.5 h-1.5 rounded-full bg-slate-500 animate-bounce"
                        style={{ animationDelay: `${i * 0.15}s` }}
                      />
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Mobile suggested queries (shown when no messages) */}
            {messages.length === 1 && (
              <div className="lg:hidden grid grid-cols-2 gap-2 pt-4">
                {SUGGESTED_QUERIES.slice(0, 4).map((q) => (
                  <button
                    key={q}
                    onClick={() => sendMessage(q)}
                    className="text-left text-xs px-3 py-2.5 rounded-xl bg-white/[0.03] border border-white/[0.06] text-slate-500 hover:text-slate-200 hover:bg-white/[0.06] transition-all duration-200 leading-relaxed"
                  >
                    {q}
                  </button>
                ))}
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <div className="px-5 py-4 border-t border-white/[0.06] flex-shrink-0">
            <div className="flex gap-3 items-end">
              <div className="flex-1 relative">
                <textarea
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="Ask about schemes, eligibility, documents..."
                  rows={1}
                  className="input-field resize-none min-h-[44px] max-h-28 py-3 pr-12 leading-relaxed"
                  style={{ fieldSizing: "content" }}
                />
              </div>
              <button
                onClick={() => sendMessage()}
                disabled={!input.trim() || loading}
                className="w-11 h-11 rounded-xl bg-ink-600 hover:bg-ink-500 text-white flex items-center justify-center flex-shrink-0 transition-all duration-200 disabled:opacity-40 disabled:cursor-not-allowed hover:scale-105 disabled:hover:scale-100"
              >
                {loading ? (
                  <Loader2 size={16} className="animate-spin" />
                ) : (
                  <Send size={15} />
                )}
              </button>
            </div>
            <p className="text-[10px] text-slate-700 mt-2 text-center">
              Press Enter to send • AI responses for guidance only • Verify at official portals
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

