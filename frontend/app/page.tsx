
"use client";

import { useEffect, useRef, useState } from "react";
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

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export default function Home() {
  const [user, setUser] = useState<any>(null);
  const [checkingSession, setCheckingSession] = useState(true);

  const [activeTool, setActiveTool] = useState("AI Chat");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [prompt, setPrompt] = useState("");
  const [language, setLanguage] = useState("English");

  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatLoading, setChatLoading] = useState(false);
  const [error, setError] = useState("");

  const [attachedFile, setAttachedFile] = useState<File | null>(null);
  const [isListening, setIsListening] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const cameraInputRef = useRef<HTMLInputElement>(null);
  const chatInputRef = useRef<HTMLInputElement>(null);

  const translations: Record<string, Record<string, string>> = {
    Malayalam: {
      chat: "AI ചാറ്റ്",
      image: "ഇമേജ് സ്റ്റുഡിയോ",
      video: "വീഡിയോ സ്റ്റുഡിയോ",
      music: "മ്യൂസിക് സ്റ്റുഡിയോ",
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
      placeholder: "നിങ്ങളുടെ ചോദ്യം ഇവിടെ എഴുതുക...",
      thinking: "AI ചിന്തിക്കുന്നു...",
      noChats: "മുൻ ചാറ്റുകൾ ഒന്നുമില്ല.",
      attach: "ഫയൽ ചേർക്കുക",
      camera: "ക്യാമറ",
      voice: "വോയ്സ് ഇൻപുട്ട്",
      send: "സന്ദേശം അയക്കുക",
    },
    English: {
      chat: "AI Chat",
      image: "Image Studio",
      video: "Video Studio",
      music: "Music Studio",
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
      placeholder: "Type your question here...",
      thinking: "AI is thinking...",
      noChats: "No previous chats yet.",
      attach: "Attach file",
      camera: "Camera",
      voice: "Voice input",
      send: "Send message",
    },
    Hindi: {
      chat: "AI चैट",
      image: "इमेज स्टूडियो",
      video: "वीडियो स्टूडियो",
      music: "म्यूजिक स्टूडियो",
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
      placeholder: "अपना सवाल यहां लिखें...",
      thinking: "AI सोच रहा है...",
      noChats: "अभी तक कोई पिछली चैट नहीं है।",
      attach: "फाइल जोड़ें",
      camera: "कैमरा",
      voice: "वॉयस इनपुट",
      send: "संदेश भेजें",
    },
  };

  const t = translations[language] || translations.English;

  const getToolLabel = (name: string) => {
    switch (name) {
      case "AI Chat":
        return t.chat;
      case "Image Studio":
        return t.image;
      case "Video Studio":
        return t.video;
      case "Music Studio":
        return t.music;
      default:
        return name;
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
    setChatMessages([]);
    setPrompt("");
    setAttachedFile(null);
    setError("");
    setActiveTool("AI Chat");
    setSidebarOpen(false);
  };

  const handleFileSelect = (file?: File) => {
    if (!file) return;

    const allowedTypes = [
      "image/jpeg",
      "image/png",
      "image/webp",
      "application/pdf",
    ];

    if (!allowedTypes.includes(file.type)) {
      setError("Please attach a JPG, PNG, WebP image or PDF file.");
      return;
    }

    if (file.size > 20 * 1024 * 1024) {
      setError("File size must be less than 20 MB.");
      return;
    }

    setError("");
    setAttachedFile(file);
  };

  const startVoiceInput = () => {
    const browserWindow = window as any;
    const SpeechRecognition =
      browserWindow.SpeechRecognition ||
      browserWindow.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setError(
        "Voice input is not supported in this browser. Please use Chrome."
      );
      return;
    }

    const recognition = new SpeechRecognition();

    recognition.lang =
      language === "Malayalam"
        ? "ml-IN"
        : language === "Hindi"
        ? "hi-IN"
        : "en-US";

    recognition.interimResults = false;
    recognition.continuous = false;

    recognition.onstart = () => {
      setIsListening(true);
      setError("");
    };

    recognition.onresult = (event: any) => {
      const transcript = event.results[0][0].transcript;
      setPrompt((previous) =>
        previous ? `${previous} ${transcript}` : transcript
      );
    };

    recognition.onerror = () => {
      setError("Voice input failed. Please try again.");
      setIsListening(false);
    };

    recognition.onend = () => {
      setIsListening(false);
    };

    recognition.start();
  };

  const handleSend = async () => {
    if ((!prompt.trim() && !attachedFile) || chatLoading) return;

    if (!user?.email) {
      setError("Please login to use AI Chat.");
      return;
    }

    const currentPrompt = prompt.trim();
    const currentFile = attachedFile;

    setError("");
    setChatLoading(true);

    setChatMessages((previous) => [
      ...previous,
      {
        role: "user",
        content:
          currentPrompt ||
          (currentFile ? `Attached file: ${currentFile.name}` : ""),
      },
    ]);

    setPrompt("");
    setAttachedFile(null);

    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session?.access_token) {
        throw new Error("Your session has expired. Please login again.");
      }

      const formData = new FormData();

      formData.append("prompt", currentPrompt);
      formData.append("email", user.email);
      formData.append("language", language);
      formData.append("model", "gemini-3.5-flash-lite");

      if (currentFile) {
        formData.append("file", currentFile);
      }

      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${session.access_token}`,
        },
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || data.message || "AI request failed."
        );
      }

      const reply =
        data.reply ||
        data.response ||
        data.answer ||
        data.message ||
        "AI response received.";

      setChatMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: String(reply),
        },
      ]);
    } catch (err: any) {
      setError(err.message || "Something went wrong.");

      setChatMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content:
            "Sorry, I could not complete your request. Please try again.",
        },
      ]);
    } finally {
      setChatLoading(false);
      chatInputRef.current?.focus();
    }
  };

  if (checkingSession) {
    return (
      <main className="flex h-screen items-center justify-center bg-[#080b12] text-white">
        <Loader2 className="animate-spin text-blue-400" size={32} />
      </main>
    );
  }

  return (
    <main className="h-screen w-screen overflow-hidden bg-[#080b12] text-white">
      <div className="flex h-full w-full overflow-hidden">

        {/* MOBILE SIDEBAR OVERLAY */}
        {sidebarOpen && (
          <button
            aria-label="Close menu"
            onClick={() => setSidebarOpen(false)}
            className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden"
          />
        )}

        {/* SIDEBAR - POSITION PRESERVED */}
        <aside
          className={`fixed inset-y-0 left-0 z-50 flex w-[270px] flex-col border-r border-white/[0.07] bg-[#0d131d] transition-transform duration-300 lg:static lg:translate-x-0 ${
            sidebarOpen ? "translate-x-0" : "-translate-x-full"
          }`}
        >
          {/* LOGO */}
          <div className="flex h-24 flex-shrink-0 items-center justify-between border-b border-white/[0.07] px-5">
            <Image
              src="/kpspoint-logo.png"
              alt="KPS POINT"
              width={190}
              height={100}
              priority
              className="h-auto max-h-[72px] w-auto max-w-[190px] object-contain"
            />

            <button
              onClick={() => setSidebarOpen(false)}
              className="rounded-lg p-2 text-slate-400 hover:bg-white/5 lg:hidden"
            >
              <X size={20} />
            </button>
          </div>

          {/* NAVIGATION */}
          <div className="flex-shrink-0 px-4 pt-5">
            <button
              onClick={() => {
                setActiveTool("AI Chat");
                setSidebarOpen(false);
              }}
              className="mb-2 flex w-full items-center gap-3 rounded-xl border border-blue-500/10 bg-gradient-to-r from-blue-500/15 to-indigo-500/5 px-3 py-3 text-sm text-blue-300 transition hover:bg-blue-500/20"
            >
              <LayoutDashboard size={18} />
              {t.dashboard}
            </button>

            <nav className="mt-2 space-y-1">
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
                      selected
                        ? "border border-white/[0.06] bg-white/[0.07] text-white shadow-sm"
                        : "text-slate-400 hover:bg-white/[0.04] hover:text-white"
                    }`}
                  >
                    <Icon
                      size={18}
                      className={
                        selected ? "text-blue-400" : "text-slate-500"
                      }
                    />
                    {getToolLabel(tool.name)}
                  </button>
                );
              })}
            </nav>
          </div>

          {/* CHAT HISTORY */}
          <div className="flex-1 overflow-y-auto px-4 pt-4">
            <div className="mb-3 flex items-center justify-between">
              <p className="px-3 text-[10px] font-semibold uppercase tracking-[2px] text-slate-500">
                {t.history}
              </p>

              <button
                type="button"
                onClick={startNewChat}
                className="flex items-center gap-1 rounded-lg bg-blue-500/10 px-3 py-1.5 text-xs text-blue-300 transition hover:bg-blue-500/20"
              >
                <Plus size={14} />
                {t.newChat}
              </button>
            </div>

            {chatMessages.length === 0 ? (
              <p className="px-3 text-xs text-slate-500">{t.noChats}</p>
            ) : (
              <button
                onClick={() => setActiveTool("AI Chat")}
                className="flex w-full items-center gap-2 rounded-lg bg-blue-500/10 px-3 py-2.5 text-left text-xs text-blue-300"
              >
                <MessageSquare size={15} />
                <span className="truncate">Current Chat</span>
              </button>
            )}
          </div>

          {/* SIDEBAR FOOTER */}
          <div className="flex-shrink-0 border-t border-white/[0.07] bg-[#0a0f18] p-4">
            {user ? (
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span
                    className="max-w-[170px] truncate text-xs text-slate-300"
                    title={user.email}
                  >
                    {user.email}
                  </span>

                  <button
                    onClick={() => supabase.auth.signOut()}
                    className="rounded p-1 text-slate-400 transition hover:text-red-400"
                    title={t.logout}
                  >
                    <LogOut size={16} />
                  </button>
                </div>
              </div>
            ) : (
              <p className="text-center text-xs text-slate-400">
                Not logged in
              </p>
            )}
          </div>
        </aside>

        {/* MAIN CONTENT */}
        <div className="flex h-full flex-1 flex-col overflow-hidden">

          {/* HEADER */}
          <header className="flex h-20 flex-shrink-0 items-center justify-between border-b border-white/[0.07] bg-[#080b12]/95 px-6 backdrop-blur-xl">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setSidebarOpen(true)}
                className="rounded-lg p-2 text-slate-400 transition hover:bg-white/5 lg:hidden"
              >
                <Menu size={20} />
              </button>

              <div>
                <h1 className="text-lg font-semibold text-white">
                  {getToolLabel(activeTool)}
                </h1>
                <p className="hidden text-[11px] text-slate-500 sm:block">
                  KPS POINT AI Studio
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div className="hidden items-center gap-1.5 rounded-full border border-blue-500/10 bg-blue-500/[0.07] px-3 py-1.5 sm:flex">
                <Sparkles size={13} className="text-blue-400" />
                <span className="text-[11px] text-blue-300">AI Workspace</span>
              </div>

              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="rounded-lg border border-white/10 bg-[#121824] px-3 py-2 text-xs text-white outline-none transition focus:border-blue-500/40"
              >
                <option value="English">English</option>
                <option value="Malayalam">മലയാളം</option>
                <option value="Hindi">हिन्दी</option>
              </select>
            </div>
          </header>

          {/* ACTIVE TOOL AREA */}
          <div className="relative flex flex-1 flex-col justify-between overflow-y-auto p-4 sm:p-6">

            <div className="mx-auto w-full max-w-3xl">

              {/* AI CHAT */}
              {activeTool === "AI Chat" && (
                <div className="space-y-5">
                  {chatMessages.length === 0 && (
                    <div className="py-10 text-center sm:py-14">
                      <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-2xl border border-blue-500/20 bg-gradient-to-br from-blue-500/15 to-indigo-500/10 shadow-lg shadow-blue-950/20">
                        <Sparkles
                          size={30}
                          className="text-blue-400"
                        />
                      </div>

                      <h2 className="mb-2 text-2xl font-bold tracking-tight text-white">
                        {t.welcome}
                      </h2>

                      <p className="text-sm text-slate-400">
                        {t.ask}
                      </p>
                    </div>
                  )}

                  {chatMessages.map((msg, index) => (
                    <div
                      key={index}
                      className={`flex ${
                        msg.role === "user"
                          ? "justify-end"
                          : "justify-start"
                      }`}
                    >
                      <div
                        className={`max-w-[90%] rounded-2xl p-4 text-sm leading-7 sm:max-w-[85%] ${
                          msg.role === "user"
                            ? "rounded-br-md border border-blue-500/20 bg-gradient-to-br from-blue-600/20 to-indigo-600/10 text-white"
                            : "rounded-bl-md border border-white/[0.07] bg-[#121824] text-slate-200"
                        }`}
                      >
                        {msg.role === "assistant" && (
                          <div className="mb-2 flex items-center gap-2 text-xs font-medium text-blue-400">
                            <Sparkles size={14} />
                            KPS POINT AI
                          </div>
                        )}

                        <p className="whitespace-pre-wrap break-words">
                          {msg.content}
                        </p>
                      </div>
                    </div>
                  ))}

                  {chatLoading && (
                    <div className="flex justify-start">
                      <div className="flex items-center gap-3 rounded-2xl border border-white/[0.07] bg-[#121824] px-4 py-3 text-sm text-slate-400">
                        <Loader2
                          size={17}
                          className="animate-spin text-blue-400"
                        />
                        {t.thinking}
                      </div>
                    </div>
                  )}

                  {error && (
                    <div className="rounded-xl border border-red-500/20 bg-red-500/[0.07] px-4 py-3 text-sm text-red-300">
                      {error}
                    </div>
                  )}
                </div>
              )}

              {/* IMAGE STUDIO */}
              {activeTool === "Image Studio" && (
                <div className="space-y-4 py-10 text-center">
                  <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl border border-purple-500/20 bg-purple-500/10">
                    <ImageIcon size={30} className="text-purple-400" />
                  </div>

                  <h2 className="text-2xl font-bold">{t.image}</h2>

                  <p className="text-sm text-slate-400">
                    Generate stunning AI images instantly.
                  </p>
                </div>
              )}

              {/* VIDEO STUDIO */}
              {activeTool === "Video Studio" && (
                <div className="space-y-4 py-10 text-center">
                  <Video size={36} className="mx-auto text-blue-400" />
                  <h2 className="text-2xl font-bold">{t.video}</h2>
                  <p className="text-sm text-slate-400">
                    Bring your ideas to life with AI video.
                  </p>
                </div>
              )}

              {/* MUSIC STUDIO */}
              {activeTool === "Music Studio" && (
                <div className="space-y-4 py-10 text-center">
                  <Music size={36} className="mx-auto text-pink-400" />
                  <h2 className="text-2xl font-bold">{t.music}</h2>
                  <p className="text-sm text-slate-400">
                    Explore AI music creation.
                  </p>
                </div>
              )}
            </div>

            {/* CHAT BAR - BOTTOM POSITION AND BASIC LAYOUT PRESERVED */}
            <div className="sticky bottom-0 mx-auto w-full max-w-3xl bg-[#080b12] pb-2 pt-4">

              {/* ATTACHED FILE PREVIEW */}
              {attachedFile && (
                <div className="mb-2 flex items-center justify-between rounded-xl border border-blue-500/20 bg-[#121824] px-3 py-2.5">
                  <div className="flex min-w-0 items-center gap-2">
                    {attachedFile.type === "application/pdf" ? (
                      <FileText size={18} className="flex-shrink-0 text-red-400" />
                    ) : (
                      <ImageIcon size={18} className="flex-shrink-0 text-blue-400" />
                    )}

                    <span className="truncate text-xs text-slate-300">
                      {attachedFile.name}
                    </span>

                    <span className="flex-shrink-0 text-[10px] text-slate-500">
                      {(attachedFile.size / 1024 / 1024).toFixed(2)} MB
                    </span>
                  </div>

                  <button
                    onClick={() => setAttachedFile(null)}
                    className="ml-2 rounded-lg p-1.5 text-slate-400 transition hover:bg-red-500/10 hover:text-red-400"
                    title="Remove attachment"
                  >
                    <Trash2 size={15} />
                  </button>
                </div>
              )}

              {/* HIDDEN FILE INPUT */}
              <input
                ref={fileInputRef}
                type="file"
                accept="image/jpeg,image/png,image/webp,application/pdf"
                className="hidden"
                onChange={(e) => handleFileSelect(e.target.files?.[0])}
              />

              {/* HIDDEN CAMERA INPUT */}
              <input
                ref={cameraInputRef}
                type="file"
                accept="image/*"
                capture="environment"
                className="hidden"
                onChange={(e) => handleFileSelect(e.target.files?.[0])}
              />

              {/* CHAT INPUT CONTAINER */}
              <div className="flex items-center gap-1.5 rounded-2xl border border-white/[0.09] bg-[#121824] p-2 shadow-xl shadow-black/20 transition focus-within:border-blue-500/30 sm:gap-2">

                {/* ATTACH IMAGE / PDF */}
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={chatLoading}
                  title={t.attach}
                  className="flex-shrink-0 rounded-xl p-2.5 text-slate-400 transition hover:bg-white/[0.06] hover:text-blue-400 disabled:opacity-40"
                >
                  <Paperclip size={19} />
                </button>

                {/* CAMERA */}
                <button
                  type="button"
                  onClick={() => cameraInputRef.current?.click()}
                  disabled={chatLoading}
                  title={t.camera}
                  className="flex-shrink-0 rounded-xl p-2.5 text-slate-400 transition hover:bg-white/[0.06] hover:text-blue-400 disabled:opacity-40"
                >
                  <Camera size={19} />
                </button>

                {/* TEXT INPUT - SAME BASIC BAR */}
                <input
                  ref={chatInputRef}
                  type="text"
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      handleSend();
                    }
                  }}
                  placeholder={t.placeholder}
                  disabled={chatLoading}
                  className="min-w-0 flex-1 bg-transparent px-2 py-2 text-sm text-white outline-none placeholder:text-slate-500 disabled:opacity-50"
                />

                {/* VOICE INPUT */}
                <button
                  type="button"
                  onClick={startVoiceInput}
                  disabled={chatLoading}
                  title={t.voice}
                  className={`flex-shrink-0 rounded-xl p-2.5 transition ${
                    isListening
                      ? "animate-pulse bg-red-500/15 text-red-400"
                      : "text-slate-400 hover:bg-white/[0.06] hover:text-blue-400"
                  }`}
                >
                  <Mic size={19} />
                </button>

                {/* SEND BUTTON */}
                <button
                  type="button"
                  onClick={handleSend}
                  disabled={chatLoading || (!prompt.trim() && !attachedFile)}
                  title={t.send}
                  className="flex-shrink-0 rounded-xl bg-gradient-to-br from-blue-600 to-indigo-600 p-2.5 text-white shadow-lg shadow-blue-950/30 transition hover:from-blue-500 hover:to-indigo-500 disabled:cursor-not-allowed disabled:opacity-40"
                >
                  {chatLoading ? (
                    <Loader2 size={18} className="animate-spin" />
                  ) : (
                    <Send size={18} />
                  )}
                </button>
              </div>

              <p className="mt-2 text-center text-[10px] text-slate-600">
                KPS POINT AI may make mistakes. Check important information.
              </p>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
