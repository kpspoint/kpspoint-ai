"use client";

import { useEffect, useRef, useState } from "react";
import Image from "next/image";
import {
  MessageSquare,
  Image as ImageIcon,
  Video,
  Music,
  LayoutDashboard,
  Menu,
  X,
  Palette,
  LogOut,
  Mic,
  Camera,
  Send,
  Paperclip,
  FileText,
  Sparkles,
  Plus,
  Loader2,
  Trash2,
  Volume2,
  Pause,
  Play,
  Square,
  Copy,
  Check,
  Coins,
  Wallet,
  CreditCard,
  QrCode,
  ChevronDown,
  ExternalLink,
  Download,
} from "lucide-react";
import { supabase } from "@/lib/supabase";

const API_URL = "https://api.kpspoint.com";

// Blocked fake / disposable email domains
const BLOCKED_EMAIL_DOMAINS = [
  "mailinator.com",
  "tempmail.com",
  "guerrillamail.com",
  "10minutemail.com",
  "trashmail.com",
  "dispostable.com",
  "yopmail.com",
  "getnada.com",
];

type ThemeMode =
  | "aurora"
  | "dark"
  | "light"
  | "midnight-luxe"
  | "emerald-noir"
  | "rose-gold";

type GeminiChatSelection = "default" | "gemini-3.8-flash" | "gemini-4-neon";

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

type SpeechPlayback = {
  messageKey: string;
  paused: boolean;
};

type Conversation = {
  id: string;
  title: string;
  summary?: string;
  created_at: string;
  updated_at: string;
};

const tools = [
  { name: "AI Chat", icon: MessageSquare },
  { name: "Image Studio", icon: ImageIcon },
  { name: "Video Studio", icon: Video },
  { name: "Music Studio", icon: Music },
  { name: "Models & Rates", icon: Wallet },
];

type ModelRate = {
  category: "Image" | "Video" | "Audio" | "Music" | "AI";
  name: string;
  modelId: string;
  rate: string;
};

const modelRateCatalog: ModelRate[] = [
  { category: "Image", name: "Nano Banana 3", modelId: "nano-banana-3", rate: "1K ₹3.80 • 2K ₹5.70 • 4K ₹8.55 • 8K ₹17.10 / image" },
  { category: "Image", name: "Nano Banana Pro", modelId: "nano-banana-pro", rate: "1K ₹12.83 • 2K ₹12.83 • 4K ₹17.10 / image" },
  { category: "AI", name: "Gemini 3.5 Flash-Lite", modelId: "gemini-3.5-flash-lite", rate: "Input ₹0.10 / 1K tokens • output ₹0.60 / 1K tokens" },
  { category: "AI", name: "Gemini 3.8 Flash", modelId: "gemini-3.8-flash", rate: "Input ₹0.50 / 1K tokens • output ₹1.50 / 1K tokens" },
  { category: "AI", name: "Gemini 4 Neon", modelId: "gemini-4-neon", rate: "Input ₹5 / 1K tokens • output ₹5 / 1K tokens" },
];

const geminiChatOptions: { id: GeminiChatSelection; label: string }[] = [
  { id: "default", label: "Default model (unchanged)" },
  { id: "gemini-3.8-flash", label: "Gemini 3.8 Flash" },
  { id: "gemini-4-neon", label: "Gemini 4 Neon" },
];

const musicToolOptions = [
  { id: "ai-music-api/generate", label: "KIE — Generate Music", available: true },
  { id: "ai-music-api/remove-fx", label: "KIE — Remove FX", available: true },
  { id: "ai-music-api/speech", label: "KIE — Speech", available: true },
];

const supportedLanguages = [
  "English", "Malayalam", "Tamil", "Hindi", "Arabic", "Urdu", "Kannada", "Telugu",
];

export default function Home() {
  const [user, setUser] = useState<any>(null);
  const [accountOpen, setAccountOpen] = useState(false);
  const [activeTool, setActiveTool] = useState("AI Chat");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [theme, setTheme] = useState<ThemeMode>("aurora");
  const [language, setLanguage] = useState("English");
  const [geminiChatSelection, setGeminiChatSelection] = useState<GeminiChatSelection>("default");
  const [credits, setCredits] = useState<number | null>(null);

  const [prompt, setPrompt] = useState("");
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatLoading, setChatLoading] = useState(false);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(null);

  // Secure Login with Anti-Fake & Device Binding
  const [showLoginModal, setShowLoginModal] = useState(false);
  const [loginEmail, setLoginEmail] = useState("");
  const [loginOtp, setLoginOtp] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [loginLoading, setLoginLoading] = useState(false);
  const [loginError, setLoginError] = useState("");

  const chatInputRef = useRef<HTMLInputElement>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);

  const translations: Record<string, Record<string, string>> = {
    Malayalam: {
      chat: "AI ചാറ്റ്",
      image: "ഇമേജ് സ്റ്റുഡിയോ",
      video: "വീഡിയോ സ്റ്റുഡിയോ",
      music: "മ്യൂസിക് സ്റ്റുഡിയോ",
      modelsRates: "മോഡലുകളും നിരക്കുകളും",
      history: "ചാറ്റ് ചരിത്രം",
      newChat: "പുതിയ ചാറ്റ്",
      dashboard: "ഡാഷ്ബോർഡ്",
      logout: "ലോഗ് ഔട്ട്",
      welcome: "KPS POINT AI-ലേക്ക് സ്വാഗതം",
      ask: "എന്താണ് ചോദിക്കേണ്ടത്?",
      placeholder: "നിങ്ങളുടെ ചോദ്യം ഇവിടെ എഴുതുക...",
      thinking: "AI ചിന്തിക്കുന്നു...",
      send: "സന്ദേശം അയക്കുക",
    },
    English: {
      chat: "AI Chat",
      image: "Image Studio",
      video: "Video Studio",
      music: "Music Studio",
      modelsRates: "Models & Rates",
      history: "Chat History",
      newChat: "New Chat",
      dashboard: "Dashboard",
      logout: "Logout",
      welcome: "Welcome to KPS POINT AI",
      ask: "What would you like to ask?",
      placeholder: "Type your question here...",
      thinking: "AI is thinking...",
      send: "Send message",
    },
  };

  const t = translations[language] || translations.English;

  // Complete UI Theme Mapping for all modes to fix TypeScript build error
  const themeStyles: Record<ThemeMode, {
    shell: string;
    sidebar: string;
    header: string;
    surface: string;
    card: string;
    muted: string;
    input: string;
    dock: string;
    accentBtn: string;
    activeNav: string;
    userBubble: string;
    accentText: string;
    accentTint: string;
    glow: string;
    glowAlt: string;
  }> = {
    aurora: {
      shell: "bg-[#04060d] text-slate-100",
      sidebar: "border-cyan-500/20 bg-[#070b18]/98 shadow-2xl",
      header: "border-cyan-500/20 bg-[#060a16]/95 backdrop-blur-xl",
      surface: "border-white/15 bg-[#0f172a]/90",
      card: "border-white/15 bg-[#0d1527]/95 shadow-2xl",
      muted: "text-slate-400",
      input: "border-white/15 bg-[#0f172a] text-white",
      dock: "border-cyan-400/30 bg-[#0a1020]/95",
      accentBtn: "from-cyan-500 to-indigo-600 text-white shadow-lg",
      activeNav: "border-cyan-400/40 bg-cyan-500/20 text-cyan-200",
      userBubble: "bg-cyan-600 text-white",
      accentText: "text-cyan-400",
      accentTint: "bg-cyan-500/15",
      glow: "bg-cyan-500/15",
      glowAlt: "bg-indigo-500/15",
    },
    dark: {
      shell: "bg-[#05070c] text-white",
      sidebar: "border-white/10 bg-[#0a0e17]",
      header: "border-white/10 bg-[#05070c]/95",
      surface: "border-white/15 bg-[#101622]",
      card: "border-white/15 bg-[#101622]",
      muted: "text-slate-400",
      input: "border-white/15 bg-[#101622] text-white",
      dock: "border-white/15 bg-[#101622]",
      accentBtn: "from-blue-600 to-indigo-600 text-white shadow-lg",
      activeNav: "border-white/20 bg-white/10 text-white",
      userBubble: "bg-blue-600 text-white",
      accentText: "text-blue-400",
      accentTint: "bg-blue-500/15",
      glow: "bg-blue-500/15",
      glowAlt: "bg-indigo-500/15",
    },
    light: {
      shell: "bg-[#f1f5f9] text-slate-900",
      sidebar: "border-slate-300 bg-white",
      header: "border-slate-300 bg-white/95",
      surface: "border-slate-300 bg-white text-slate-900",
      card: "border-slate-300 bg-white shadow-xl text-slate-900",
      muted: "text-slate-600",
      input: "border-slate-300 bg-white text-slate-900",
      dock: "border-slate-300 bg-white",
      accentBtn: "from-blue-600 to-indigo-600 text-white shadow-md",
      activeNav: "border-blue-300 bg-blue-100 text-blue-800 font-semibold",
      userBubble: "bg-blue-600 text-white shadow-md",
      accentText: "text-blue-700",
      accentTint: "bg-blue-500/10",
      glow: "bg-blue-500/10",
      glowAlt: "bg-indigo-500/10",
    },
    "midnight-luxe": {
      shell: "bg-[#070706] text-[#f6f0e5]",
      sidebar: "border-amber-200/10 bg-[#0d0c0a]/95",
      header: "border-amber-200/10 bg-[#0a0908]/92",
      surface: "border-amber-100/10 bg-[#15120e]/90",
      card: "border-amber-100/10 bg-[#100f0c]/95",
      muted: "text-stone-400",
      input: "border-amber-100/10 bg-[#15120e] text-[#f6f0e5]",
      dock: "border-amber-200/15 bg-[#100e0b]/95",
      accentBtn: "from-amber-400 to-yellow-700 text-white",
      activeNav: "border-amber-200/20 bg-amber-400/10 text-amber-100",
      userBubble: "bg-amber-600 text-white",
      accentText: "text-amber-300",
      accentTint: "bg-amber-400/10",
      glow: "bg-amber-400/10",
      glowAlt: "bg-orange-500/10",
    },
    "emerald-noir": {
      shell: "bg-[#050d0b] text-[#e6f4ee]",
      sidebar: "border-emerald-200/10 bg-[#07130f]/95",
      header: "border-emerald-200/10 bg-[#07110e]/95",
      surface: "border-emerald-100/10 bg-[#102019]/90",
      card: "border-emerald-100/10 bg-[#0c1913]/95",
      muted: "text-emerald-100/60",
      input: "border-emerald-100/10 bg-[#102019] text-[#e6f4ee]",
      dock: "border-emerald-200/15 bg-[#0c1913]/95",
      accentBtn: "from-emerald-500 to-teal-700 text-white",
      activeNav: "border-emerald-200/20 bg-emerald-400/10 text-emerald-100",
      userBubble: "bg-emerald-600 text-white",
      accentText: "text-emerald-300",
      accentTint: "bg-emerald-400/10",
      glow: "bg-emerald-500/10",
      glowAlt: "bg-teal-500/10",
    },
    "rose-gold": {
      shell: "bg-[#10090d] text-[#fff0f2]",
      sidebar: "border-rose-200/10 bg-[#190d13]/95",
      header: "border-rose-200/10 bg-[#140a10]/95",
      surface: "border-rose-100/10 bg-[#24131b]/90",
      card: "border-rose-100/10 bg-[#1b0f15]/95",
      muted: "text-rose-100/60",
      input: "border-rose-100/10 bg-[#24131b] text-[#fff0f2]",
      dock: "border-rose-200/15 bg-[#1b0f15]/95",
      accentBtn: "from-rose-500 to-pink-700 text-white",
      activeNav: "border-rose-200/20 bg-rose-400/10 text-rose-100",
      userBubble: "bg-rose-600 text-white",
      accentText: "text-rose-300",
      accentTint: "bg-rose-400/10",
      glow: "bg-rose-500/10",
      glowAlt: "bg-pink-500/10",
    },
  };

  const ui = themeStyles[theme] || themeStyles.aurora;

  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      setUser(session?.user ?? null);
    });
  }, []);

  const sendLoginOtp = async () => {
    const cleanEmail = loginEmail.trim().toLowerCase();
    const domain = cleanEmail.split("@")[1];

    if (!cleanEmail || !domain) {
      setLoginError("ദയവായി ശരിയായ ഇമെയിൽ നൽകുക.");
      return;
    }

    if (BLOCKED_EMAIL_DOMAINS.includes(domain)) {
      setLoginError("താൽക്കാലികമായോ വ്യാജമായോ ഉള്ള ഇമെയിലുകൾ അനുവദനീയമല്ല.");
      return;
    }

    const deviceKey = "kpspoint_device_registered_email";
    const registeredEmailOnDevice = localStorage.getItem(deviceKey);
    if (registeredEmailOnDevice && registeredEmailOnDevice !== cleanEmail) {
      setLoginError("ഈ ഡിവൈസിൽ മറ്റൊരു അക്കൗണ്ട് രജിസ്റ്റർ ചെയ്തിട്ടുണ്ട്. ഒരു ഡിവൈസിൽ ഒരു അക്കൗണ്ട് മാത്രം.");
      return;
    }

    setLoginLoading(true);
    setLoginError("");

    try {
      const { error: otpError } = await supabase.auth.signInWithOtp({
        email: cleanEmail,
        options: { shouldCreateUser: true },
      });
      if (otpError) throw otpError;

      localStorage.setItem(deviceKey, cleanEmail);
      setLoginEmail(cleanEmail);
      setOtpSent(true);
    } catch (err: any) {
      setLoginError(err?.message || "OTP അയക്കാൻ കഴിഞ്ഞില്ല.");
    } finally {
      setLoginLoading(false);
    }
  };

  const verifyLoginOtp = async () => {
    const token = loginOtp.trim();
    if (!token) {
      setLoginError("OTP നൽകുക.");
      return;
    }

    setLoginLoading(true);
    setLoginError("");

    try {
      const { error: verifyError } = await supabase.auth.verifyOtp({
        email: loginEmail.trim().toLowerCase(),
        token,
        type: "email",
      });
      if (verifyError) throw verifyError;
      setShowLoginModal(false);
      setOtpSent(false);
    } catch (err: any) {
      setLoginError(err?.message || "OTP പരിശോധന പരാജയപ്പെട്ടു.");
    } finally {
      setLoginLoading(false);
    }
  };

  const openLoginModal = () => {
    setLoginError("");
    setShowLoginModal(true);
  };

  const startNewChat = () => {
    setCurrentConversationId(null);
    setChatMessages([]);
    setPrompt("");
    setActiveTool("AI Chat");
    setSidebarOpen(false);
  };

  const handleSendChat = async () => {
    if (!prompt.trim() || chatLoading) return;
    if (!user?.email) {
      openLoginModal();
      return;
    }

    const currentPrompt = prompt.trim();
    setChatLoading(true);
    setChatMessages((prev) => [...prev, { role: "user", content: currentPrompt }]);
    setPrompt("");

    try {
      const { data: { session } } = await supabase.auth.getSession();
      if (!session?.access_token) {
        openLoginModal();
        return;
      }

      const formData = new FormData();
      formData.append("prompt", currentPrompt);
      formData.append("email", user.email);
      formData.append("language", language);

      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: { Authorization: `Bearer ${session.access_token}` },
        body: formData,
      });

      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "AI request failed.");

      setChatMessages((prev) => [...prev, { role: "assistant", content: data.reply }]);
      if (typeof data.remaining_credits === "number") setCredits(data.remaining_credits);
    } catch (err: any) {
      setChatMessages((prev) => [...prev, { role: "assistant", content: "ക്ഷമിക്കൂ, അഭ്യർത്ഥന പൂർത്തിയാക്കാൻ കഴിഞ്ഞില്ല." }]);
    } finally {
      setChatLoading(false);
    }
  };

  return (
    <main className={`h-[100dvh] w-screen overflow-hidden font-sans antialiased ${ui.shell}`}>
      <div className="flex h-full w-full overflow-hidden">
        {sidebarOpen && (
          <button
            onClick={() => setSidebarOpen(false)}
            className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden"
          />
        )}

        {/* SIDEBAR - Larger Logo & Premium Look */}
        <aside className={`fixed inset-y-0 left-0 z-50 flex w-[285px] flex-col border-r transition-transform duration-300 lg:static lg:translate-x-0 ${ui.sidebar} ${sidebarOpen ? "translate-x-0" : "-translate-x-full"}`}>
          <div className="flex h-36 flex-shrink-0 items-center justify-between border-b border-white/15 px-6">
            <Image
              src="/kpspoint-logo.png"
              alt="KPS POINT AI"
              width={290}
              height={130}
              priority
              className="h-auto max-h-32 w-auto object-contain scale-110 transition-transform hover:scale-115"
            />
            <button onClick={() => setSidebarOpen(false)} className={`rounded-xl p-2.5 lg:hidden ${ui.muted}`}>
              <X size={22} />
            </button>
          </div>

          <div className="flex-shrink-0 px-5 pt-6">
            <button
              onClick={() => { setActiveTool("AI Chat"); setSidebarOpen(false); }}
              className={`mb-3 flex w-full items-center gap-3.5 rounded-2xl border px-4 py-3.5 text-base font-semibold transition ${ui.activeNav}`}
            >
              <LayoutDashboard size={20} />
              {t.dashboard}
            </button>

            <nav className="space-y-1.5">
              {tools.map((tool) => {
                const Icon = tool.icon;
                const selected = activeTool === tool.name;
                return (
                  <button
                    key={tool.name}
                    onClick={() => { setActiveTool(tool.name); setSidebarOpen(false); }}
                    className={`flex w-full items-center gap-3.5 rounded-2xl border px-4 py-3.5 text-sm font-medium transition ${
                      selected ? ui.activeNav : `border-transparent ${ui.muted} hover:bg-white/5 hover:text-white`
                    }`}
                  >
                    <Icon size={20} />
                    {tool.name}
                  </button>
                );
              })}
            </nav>
          </div>

          <div className="flex-shrink-0 border-t border-white/15 p-5">
            {user ? (
              <div className="flex items-center justify-between">
                <span className="max-w-[180px] truncate text-xs font-medium" title={user.email}>{user.email}</span>
                <button onClick={() => supabase.auth.signOut()} className="rounded-xl p-2 text-slate-400 hover:text-red-400" title="Logout">
                  <LogOut size={18} />
                </button>
              </div>
            ) : (
              <button onClick={openLoginModal} className={`w-full rounded-2xl border py-3 text-xs font-bold ${ui.surface}`}>
                Login with Email OTP
              </button>
            )}
          </div>
        </aside>

        {/* MAIN AREA */}
        <div className="flex h-full flex-1 flex-col overflow-hidden">
          <header className={`flex h-20 flex-shrink-0 items-center justify-between border-b px-6 backdrop-blur-2xl shadow-xl ${ui.header}`}>
            <h1 className="text-xl font-extrabold tracking-tight sm:text-2xl">{activeTool}</h1>
            <div className="flex items-center gap-3">
              <select
                value={theme}
                onChange={(e) => setTheme(e.target.value as ThemeMode)}
                className={`rounded-xl border px-3 py-2 text-xs font-semibold outline-none ${ui.surface}`}
              >
                <option value="aurora">Aurora Premium</option>
                <option value="dark">Obsidian Dark</option>
                <option value="light">Light Mode</option>
                <option value="midnight-luxe">Midnight Luxe</option>
                <option value="emerald-noir">Emerald Noir</option>
                <option value="rose-gold">Rose Gold</option>
              </select>
              {user && credits !== null && (
                <div className={`flex items-center gap-2 rounded-full border px-4 py-2 text-xs font-bold ${ui.surface}`}>
                  <Coins size={16} className="text-amber-400" />
                  <span>{credits} Credits</span>
                </div>
              )}
            </div>
          </header>

          <div className="relative flex flex-1 flex-col justify-between overflow-y-auto p-6">
            <div className="relative mx-auto w-full max-w-4xl space-y-6">
              {activeTool === "AI Chat" && (
                <div className="space-y-6">
                  {chatMessages.length === 0 && (
                    <div className="py-16 text-center">
                      <div className={`mx-auto mb-6 flex h-32 w-32 items-center justify-center rounded-3xl border shadow-2xl ${ui.card}`}>
                        <Image src="/kpspoint-logo.png" alt="Logo" width={100} height={100} className="h-28 w-28 object-contain" />
                      </div>
                      <h2 className="text-3xl font-extrabold tracking-tight sm:text-4xl">{t.welcome}</h2>
                      <p className={`mt-2 text-base ${ui.muted}`}>{t.ask}</p>
                      {!user && (
                        <button onClick={openLoginModal} className={`mt-6 rounded-2xl bg-gradient-to-r px-6 py-3.5 text-sm font-bold text-white ${ui.accentBtn}`}>
                          Login to Start Chatting
                        </button>
                      )}
                    </div>
                  )}

                  {chatMessages.map((msg, index) => (
                    <div key={index} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                      <div className={`max-w-[85%] rounded-3xl border p-5 text-base leading-relaxed shadow-xl ${msg.role === "user" ? ui.userBubble : ui.card}`}>
                        <p className="whitespace-pre-wrap break-words">{msg.content}</p>
                      </div>
                    </div>
                  ))}

                  {chatLoading && (
                    <div className={`flex items-center gap-3 rounded-2xl border px-5 py-4 text-sm ${ui.card} ${ui.muted}`}>
                      <Loader2 size={20} className="animate-spin text-cyan-400" />
                      {t.thinking}
                    </div>
                  )}
                  <div ref={chatEndRef} />
                </div>
              )}

              {activeTool === "Models & Rates" && (
                <div className={`rounded-3xl border p-8 shadow-2xl ${ui.card}`}>
                  <h2 className="text-2xl font-extrabold mb-4">AI Models & Rates Catalog</h2>
                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    {modelRateCatalog.map((item, idx) => (
                      <div key={idx} className={`rounded-2xl border p-5 ${ui.surface}`}>
                        <span className="text-xs font-bold text-cyan-400 uppercase">{item.category}</span>
                        <h3 className="text-lg font-bold mt-1">{item.name}</h3>
                        <p className={`text-sm mt-2 ${ui.muted}`}>{item.rate}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {activeTool === "AI Chat" && (
              <div className="relative mx-auto w-full max-w-4xl pt-4">
                <div className={`flex items-center gap-3 rounded-3xl border p-3 shadow-2xl backdrop-blur-2xl ${ui.dock}`}>
                  <input
                    ref={chatInputRef}
                    type="text"
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && handleSendChat()}
                    placeholder={t.placeholder}
                    disabled={chatLoading}
                    className="min-w-0 flex-1 bg-transparent px-4 py-3 text-base outline-none placeholder:text-slate-400"
                  />
                  <button
                    onClick={handleSendChat}
                    disabled={chatLoading || !prompt.trim()}
                    className={`rounded-2xl bg-gradient-to-r p-3.5 text-white transition disabled:opacity-40 ${ui.accentBtn}`}
                  >
                    {chatLoading ? <Loader2 size={20} className="animate-spin" /> : <Send size={20} />}
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* LOGIN MODAL */}
      {showLoginModal && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/80 p-4 backdrop-blur-md">
          <div className="w-full max-w-md rounded-3xl border border-white/20 bg-[#0c1220] p-8 text-white shadow-2xl">
            <h2 className="mb-2 text-2xl font-extrabold">Secure Email Login</h2>
            <p className={`mb-6 text-xs ${ui.muted}`}>Temporary/fake emails and multiple accounts per device are restricted.</p>

            {!otpSent ? (
              <>
                <input
                  type="email"
                  value={loginEmail}
                  onChange={(e) => setLoginEmail(e.target.value)}
                  placeholder="Enter your email address"
                  className="w-full rounded-2xl border border-white/15 bg-[#060a16] px-4 py-3.5 text-sm outline-none focus:border-cyan-400"
                />
                <button
                  onClick={sendLoginOtp}
                  disabled={loginLoading}
                  className={`mt-5 w-full rounded-2xl bg-gradient-to-r py-3.5 text-sm font-bold text-white ${ui.accentBtn}`}
                >
                  {loginLoading ? "Sending OTP..." : "Send Verification OTP"}
                </button>
              </>
            ) : (
              <>
                <input
                  type="text"
                  value={loginOtp}
                  onChange={(e) => setLoginOtp(e.target.value)}
                  placeholder="Enter 6-digit OTP"
                  className="w-full rounded-2xl border border-white/15 bg-[#060a16] px-4 py-3.5 text-sm tracking-widest outline-none focus:border-cyan-400"
                />
                <button
                  onChange={(e) => setLoginOtp(e.target.value)}
                  onClick={verifyLoginOtp}
                  disabled={loginLoading}
                  className={`mt-5 w-full rounded-2xl bg-gradient-to-r py-3.5 text-sm font-bold text-white ${ui.accentBtn}`}
                >
                  {loginLoading ? "Verifying..." : "Verify & Login"}
                </button>
              </>
            )}

            {loginError && <p className="mt-4 text-xs font-semibold text-red-400">{loginError}</p>}

            <button onClick={() => setShowLoginModal(false)} className="mt-5 w-full py-2 text-xs font-medium text-slate-400 hover:text-white">
              Cancel
            </button>
          </div>
        </div>
      )}
    </main>
  );
}
