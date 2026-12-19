"use client";
import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import Image from "next/image";

import {
  MessageSquare,
  Image as ImageIcon,
  Video,
  Music,
  LayoutDashboard,
  Settings,
  Menu,
  X,
  Sparkles,
  Coins,
  History,
  HelpCircle,
  Crown,
  ArrowUpRight,
  WandSparkles,
  LogOut,
  Zap,
  ShieldCheck,
  Mic,
  Volume2,
  Square,
  Camera,
  Bell,
  Send,
} from "lucide-react";

import { supabase } from "@/lib/supabase";

const API_URL = "https://api.kpspoint.com";

const tools = [
  {
    name: "AI Chat",
    icon: MessageSquare,
    description: "Chat with AI and explore ideas.",
  },
  {
    name: "Image Studio",
    icon: ImageIcon,
    description: "Create beautiful AI images.",
  },
  {
    name: "Video Studio",
    icon: Video,
    description: "Bring your ideas to life.",
  },
  {
    name: "Music Studio",
    icon: Music,
    description: "Explore AI music creation.",
  },
];

export default function Home() {
  const [user, setUser] = useState<any>(null);
  const [checkingSession, setCheckingSession] = useState(true);

  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [otpSent, setOtpSent] = useState(false);

  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const [activeTool, setActiveTool] = useState("AI Chat");
  const [prompt, setPrompt] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // CONVERSATIONS & CHAT
  const [conversations, setConversations] = useState<any[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);

  // IMAGE GENERATION
  const [generatedImage, setGeneratedImage] = useState("");
  const [creating, setCreating] = useState(false);

  // AI CHAT
  const [chatReply, setChatReply] = useState("");
  const [chatLoading, setChatLoading] = useState(false);

  // LANGUAGE
  const [language, setLanguage] = useState("English");

  // TRANSLATIONS
  const translations: Record<string, Record<string, string>> = {
    Malayalam: {
      chat: "AI ചാറ്റ്",
      image: "ഇമേജ് സ്റ്റുഡിയോ",
      video: "വീഡിയോ സ്റ്റുഡിയോ",
      music: "മ്യൂസിക് സ്റ്റുഡിയോ",
      create: "സൃഷ്ടിക്കുക",
      placeholder: "നിങ്ങളുടെ ചോദ്യം ഇവിടെ എഴുതുക...",
      history: "ചാറ്റ് ചരിത്രം",
      newChat: "പുതിയ ചാറ്റ്",
      dashboard: "ഡാഷ്ബോർഡ്",
      workspace: "വർക്ക്സ്പേസ്",
      aiTools: "AI ടൂളുകൾ",
      settings: "ക്രമീകരണങ്ങൾ",
      help: "സഹായം",
      logout: "ലോഗ് ഔട്ട്",
      credits: "ക്രെഡിറ്റുകൾ",
      welcome: "KPS POINT AI-ലേക്ക് സ്വാഗതം",
      ask: "എന്താണ് ചോദിക്കേണ്ടത്?",
      send: "സന്ദേശം അയക്കുക",
      generating: "ചിത്രം തയ്യാറാക്കുന്നു...",
      thinking: "AI ചിന്തിക്കുന്നു...",
      noChats: "മുൻ ചാറ്റുകൾ ഒന്നുമില്ല.",
    },
    English: {
      chat: "AI Chat",
      image: "Image Studio",
      video: "Video Studio",
      music: "Music Studio",
      create: "Create",
      placeholder: "Type your question here...",
      history: "Chat History",
      newChat: "New Chat",
      dashboard: "Dashboard",
      workspace: "Workspace",
      aiTools: "AI Tools",
      settings: "Settings",
      help: "Help Center",
      logout: "Logout",
      credits: "Credits",
      welcome: "Welcome to KPS POINT AI",
      ask: "What would you like to ask?",
      send: "Send Message",
      generating: "Generating Image...",
      thinking: "AI is thinking...",
      noChats: "No previous chats yet.",
    },
    Hindi: {
      chat: "AI चैट",
      image: "इमेज स्टूडियो",
      video: "वीडियो स्टूडियो",
      music: "म्यूजिक स्टूडियो",
      create: "बनाएं",
      placeholder: "अपना सवाल यहां लिखें...",
      history: "चैट इतिहास",
      newChat: "नई चैट",
      dashboard: "डैशबोर्ड",
      workspace: "वर्कस्पेस",
      aiTools: "AI टूल्स",
      settings: "सेटिंग्स",
      help: "सहायता",
      logout: "लॉग आउट",
      credits: "क्रेडिट",
      welcome: "KPS POINT AI में आपका स्वागत है",
      ask: "आप क्या पूछना चाहेंगे?",
      send: "संदेश भेजें",
      generating: "छवि बनाई जा रही है...",
      thinking: "AI सोच रहा है...",
      noChats: "अभी तक कोई पिछली चैट नहीं है।",
    },
  };

  const t = translations[language] || translations["English"];

  const getToolLabel = (name: string) => {
    switch (name) {
      case "AI Chat": return t.chat;
      case "Image Studio": return t.image;
      case "Video Studio": return t.video;
      case "Music Studio": return t.music;
      default: return name;
    }
  };

  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      setUser(session?.user ?? null);
      setCheckingSession(false);
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      setUser(session?.user ?? null);
      setCheckingSession(false);
    });

    return () => subscription.unsubscribe();
  }, []);

  const startNewChat = () => {
    setConversationId(null);
    setChatReply("");
  };

  const openConversation = (id: string) => {
    setConversationId(id);
  };

  return (
    <main className="h-screen w-screen overflow-hidden bg-[#080b12] text-white">
      <div className="flex h-full w-full overflow-hidden">
        {sidebarOpen && (
          <button
            aria-label="Close menu"
            onClick={() => setSidebarOpen(false)}
            className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden"
          />
        )}

        {/* Sidebar */}
        <aside
          className={`fixed inset-y-0 left-0 z-50 flex w-[270px] flex-col border-r border-white/[0.07] bg-[#0d131d] transition-transform duration-300 lg:static lg:translate-x-0 ${
            sidebarOpen ? "translate-x-0" : "-translate-x-full"
          }`}
        >
          <div className="flex h-20 items-center justify-between border-b border-white/[0.07] px-5 flex-shrink-0">
            <Image src="/kpspoint-logo.png" alt="KPS POINT" width={150} height={80} className="h-auto max-h-14 w-auto object-contain" />
            <button onClick={() => setSidebarOpen(false)} className="rounded-lg p-2 text-slate-400 hover:bg-white/5 lg:hidden">
              <X size={20} />
            </button>
          </div>

          <div className="px-4 pt-5 flex-shrink-0">
            <button
              onClick={() => {
                setActiveTool("AI Chat");
                setSidebarOpen(false);
              }}
              className="mb-2 flex w-full items-center gap-3 rounded-xl bg-blue-500/10 px-3 py-3 text-sm text-blue-300"
            >
              <LayoutDashboard size={18} /> {t.dashboard}
            </button>

            <nav className="space-y-1 mt-2">
              {tools.map((tool) => {
                const Icon = tool.icon;
                const selected = activeTool === tool.name;
                return (
                  <button
                    key={tool.name}
                    onClick={() => {
                      setActiveTool(tool.name);
                      setSidebarOpen(false);
                    }}
                    className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm transition ${
                      selected ? "bg-white/[0.07] text-white" : "text-slate-400 hover:text-white"
                    }`}
                  >
                    <Icon size={18} className={selected ? "text-blue-400" : "text-slate-500"} />
                    {getToolLabel(tool.name)}
                  </button>
                );
              })}
            </nav>
          </div>

          {/* History Section */}
          <div className="px-4 pt-4 flex-1 overflow-y-auto">
            <div className="mb-3 flex items-center justify-between">
              <p className="px-3 text-[10px] font-semibold uppercase tracking-[2px] text-slate-500">{t.history}</p>
              <button type="button" onClick={startNewChat} className="rounded-lg bg-blue-500/10 px-3 py-1.5 text-xs text-blue-300">
                + {t.newChat}
              </button>
            </div>
            <div className="space-y-1">
              {conversations.length === 0 ? (
                <p className="px-3 text-xs text-slate-500">{t.noChats}</p>
              ) : (
                conversations.map((conv) => (
                  <button
                    key={conv.id}
                    onClick={() => openConversation(conv.id)}
                    className={`flex w-full items-center gap-2 rounded-lg px-3 py-2.5 text-left text-xs ${
                      conversationId === conv.id ? "bg-blue-500/10 text-blue-300" : "text-slate-400"
                    }`}
                  >
                    <MessageSquare size={15} />
                    <span className="truncate">{conv.title || "Chat"}</span>
                  </button>
                ))
              )}
            </div>
          </div>

          {/* Sidebar Footer (User info & Settings) */}
          <div className="p-4 border-t border-white/[0.07] flex-shrink-0 bg-[#0a0f18]">
            {user ? (
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs text-slate-300 truncate max-w-[170px]" title={user.email}>
                    {user.email}
                  </span>
                  <button
                    onClick={() => supabase.auth.signOut()}
                    className="text-slate-400 hover:text-red-400 p-1 rounded"
                    title={t.logout}
                  >
                    <LogOut size={16} />
                  </button>
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-400 text-center">Not logged in</p>
            )}
          </div>
        </aside>

        {/* Main Content Area */}
        <div className="flex flex-1 flex-col h-full overflow-hidden">
          {/* Top Header */}
          <header className="flex h-20 items-center justify-between border-b border-white/[0.07] px-6 bg-[#080b12] flex-shrink-0">
            <div className="flex items-center gap-3">
              <button onClick={() => setSidebarOpen(true)} className="rounded-lg p-2 text-slate-400 hover:bg-white/5 lg:hidden">
                <Menu size={20} />
              </button>
              <h1 className="text-lg font-semibold text-white">{getToolLabel(activeTool)}</h1>
            </div>

            <div className="flex items-center gap-4">
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="bg-[#121824] text-xs text-white border border-white/10 rounded-lg px-3 py-2 outline-none"
              >
                <option value="English">English</option>
                <option value="Malayalam">മലയാളം</option>
                <option value="Hindi">हिन्दी</option>
              </select>
            </div>
          </header>

          {/* Active Tool View / Chat Area */}
          <div className="flex-1 overflow-y-auto p-6 relative flex flex-col justify-between">
            <div className="max-w-3xl mx-auto w-full">
              {activeTool === "AI Chat" && (
                <div className="space-y-4">
                  <div className="text-center py-10">
                    <h2 className="text-2xl font-bold mb-2">{t.welcome}</h2>
                    <p className="text-slate-400 text-sm">{t.ask}</p>
                  </div>
                  {chatReply && (
                    <div className="bg-[#121824] p-4 rounded-xl border border-white/10 text-sm">
                      <p>{chatReply}</p>
                    </div>
                  )}
                </div>
              )}

              {activeTool === "Image Studio" && (
                <div className="space-y-4 text-center py-10">
                  <h2 className="text-2xl font-bold mb-2">{t.image}</h2>
                  <p className="text-slate-400 text-sm">Generate stunning AI images instantly.</p>
                </div>
              )}
            </div>

            {/* Fixed Chat Input Bar at Bottom */}
            <div className="max-w-3xl mx-auto w-full pt-4 sticky bottom-0 bg-[#080b12] pb-2">
              <div className="flex items-center gap-2 bg-[#121824] border border-white/10 rounded-2xl p-2 shadow-lg">
                <input
                  type="text"
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder={t.placeholder}
                  className="flex-1 bg-transparent px-3 py-2 text-sm text-white outline-none placeholder:text-slate-500"
                />
                <button
                  onClick={() => {
                    if (!prompt.trim()) return;
                    setChatLoading(true);
                    setChatReply(`AI response for: "${prompt}"`);
                    setPrompt("");
                    setChatLoading(false);
                  }}
                  className="bg-blue-600 hover:bg-blue-500 text-white p-2.5 rounded-xl transition"
                >
                  <Send size={18} />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
