```tsx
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
      ask: "आप क्या पूछना चाहते हैं?",
      send: "संदेश भेजें",
      generating: "इमेज बनाई जा रही है...",
      thinking: "AI सोच रहा है...",
      noChats: "अभी कोई पुरानी चैट नहीं है।",
    },
    Arabic: {
      chat: "دردشة الذكاء الاصطناعي",
      image: "استوديو الصور",
      video: "استوديو الفيديو",
      music: "استوديو الموسيقى",
      create: "إنشاء",
      placeholder: "اكتب سؤالك هنا...",
      history: "سجل المحادثات",
      newChat: "محادثة جديدة",
      dashboard: "لوحة التحكم",
      workspace: "مساحة العمل",
      aiTools: "أدوات الذكاء الاصطناعي",
      settings: "الإعدادات",
      help: "مركز المساعدة",
      logout: "تسجيل الخروج",
      credits: "الرصيد",
      welcome: "مرحباً بك في KPS POINT AI",
      ask: "ماذا تريد أن تسأل؟",
      send: "إرسال الرسالة",
      generating: "جارٍ إنشاء الصورة...",
      thinking: "الذكاء الاصطناعي يفكر...",
      noChats: "لا توجد محادثات سابقة.",
    },
    Urdu: {
      chat: "اے آئی چیٹ",
      image: "امیج اسٹوڈیو",
      video: "ویڈیو اسٹوڈیو",
      music: "میوزک اسٹوڈیو",
      create: "بنائیں",
      placeholder: "اپنا سوال یہاں لکھیں...",
      history: "چیٹ ہسٹری",
      newChat: "نئی چیٹ",
      dashboard: "ڈیش بورڈ",
      workspace: "ورک اسپیس",
      aiTools: "اے آئی ٹولز",
      settings: "ترتیبات",
      help: "مدد",
      logout: "لاگ آؤٹ",
      credits: "کریڈٹس",
      welcome: "KPS POINT AI میں خوش آمدید",
      ask: "آپ کیا پوچھنا چاہتے ہیں؟",
      send: "پیغام بھیجیں",
      generating: "تصویر بن رہی ہے...",
      thinking: "AI سوچ رہا ہے...",
      noChats: "ابھی کوئی پرانی چیٹ نہیں ہے۔",
    },
  };

  const t = translations[language] || translations.English;

  function getToolLabel(toolName: string) {
    switch (toolName) {
      case "AI Chat":
        return t.chat;
      case "Image Studio":
        return t.image;
      case "Video Studio":
        return t.video;
      case "Music Studio":
        return t.music;
      default:
        return toolName;
    }
  }

  const [selectedModel, setSelectedModel] = useState("gemini-3.5-flash-lite");

  const [conversationId, setConversationId] = useState<string | null>(null);
  const [conversations, setConversations] = useState<any[]>([]);
  const [chatMessages, setChatMessages] = useState<any[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  const [attachedFile, setAttachedFile] = useState<File | null>(null);
  const [isListening, setIsListening] = useState(false);
  const [speakingMessage, setSpeakingMessage] = useState(false);
  const chatEndRef = useRef<HTMLDivElement | null>(null);
  const recognitionRef = useRef<any>(null);

  const [credits, setCredits] = useState<number | null>(null);

  const ADMIN_EMAIL = "houseyardcontact@gmail.com";
  const isAdmin = user?.email?.toLowerCase() === ADMIN_EMAIL.toLowerCase();

  const [adminPanelOpen, setAdminPanelOpen] = useState(false);
  const [notificationEmail, setNotificationEmail] = useState("");
  const [notificationTitle, setNotificationTitle] = useState("");
  const [notificationMessage, setNotificationMessage] = useState("");
  const [notificationSendEmail, setNotificationSendEmail] = useState(true);
  const [notificationSending, setNotificationSending] = useState(false);

  useEffect(() => {
    supabase.auth.getSession().then(({ data, error }) => {
      if (!error) {
        setUser(data.session?.user ?? null);
      }
      setCheckingSession(false);
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      setUser(session?.user ?? null);
    });

    return () => subscription.unsubscribe();
  }, []);

  useEffect(() => {
    if (!user?.email) {
      setCredits(null);
      return;
    }

    let cancelled = false;

    async function loadCredits() {
      try {
        const { data: sessionData, error: sessionError } =
          await supabase.auth.getSession();

        if (sessionError || !sessionData.session?.access_token) {
          throw new Error("Authentication required.");
        }

        const response = await fetch(`${API_URL}/credits`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${sessionData.session.access_token}`,
          },
          body: JSON.stringify({ email: user.email }),
        });

        const data = await response.json();

        if (!response.ok) {
          throw new Error(data.detail || "Unable to load credits.");
        }

        if (!cancelled && typeof data.credits === "number") {
          setCredits(data.credits);
        }
      } catch {
        if (!cancelled) {
          setCredits(null);
        }
      }
    }

    loadCredits();

    return () => {
      cancelled = true;
    };
  }, [user]);

  async function sendOtp(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setMessage("");

    const cleanEmail = email.trim().toLowerCase();
    if (!cleanEmail || !cleanEmail.includes("@")) {
      setError("Please enter a valid email address.");
      return;
    }

    setLoading(true);

    try {
      const { error } = await supabase.auth.signInWithOtp({
        email: cleanEmail,
        options: { shouldCreateUser: true },
      });

      if (error) throw error;

      setEmail(cleanEmail);
      setOtpSent(true);
      setMessage("OTP sent. Please check your email.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to send OTP.");
    } finally {
      setLoading(false);
    }
  }

  async function verifyOtp(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setMessage("");

    if (otp.trim().length !== 8) {
      setError("Please enter the 8-digit OTP.");
      return;
    }

    setLoading(true);

    try {
      const { data, error } = await supabase.auth.verifyOtp({
        email: email.trim().toLowerCase(),
        token: otp.trim(),
        type: "email",
      });

      if (error) throw error;

      setUser(data.user);
      setMessage("Login successful!");
    } catch (err) {
      setError(err instanceof Error ? err.message : "OTP verification failed.");
    } finally {
      setLoading(false);
    }
  }

  async function logout() {
    setLoading(true);
    const { error } = await supabase.auth.signOut();
    setLoading(false);

    if (error) {
      setError(error.message);
    } else {
      setUser(null);
      setEmail("");
      setOtp("");
      setOtpSent(false);
      setPrompt("");
      setGeneratedImage("");
      setChatReply("");
      setChatMessages([]);
      setConversationId(null);
      setCredits(null);
      setMessage("");
      setError("");
    }
  }

  async function sendAdminNotification(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setMessage("");
    setNotificationSending(true);

    try {
      const { data: sessionData, error: sessionError } =
        await supabase.auth.getSession();

      const token = sessionData.session?.access_token;
      if (sessionError || !token) {
        throw new Error("Authentication required. Please login again.");
      }

      const response = await fetch(`${API_URL}/admin/notifications`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          user_email: notificationEmail.trim() || null,
          title: notificationTitle.trim(),
          message: notificationMessage.trim(),
          type: "general",
          send_email: notificationSendEmail,
        }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Unable to send notification.");
      }

      setMessage(`Notification created successfully for ${data.recipient_count} user(s).`);
      setNotificationEmail("");
      setNotificationTitle("");
      setNotificationMessage("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Notification sending failed.");
    } finally {
      setNotificationSending(false);
    }
  }

  async function loadConversations() {
    if (!user?.email) return;
    setHistoryLoading(true);

    try {
      const { data: sessionData, error: sessionError } =
        await supabase.auth.getSession();

      if (sessionError || !sessionData.session?.access_token) {
        throw new Error("Authentication required.");
      }

      const response = await fetch(
        `${API_URL}/conversations?email=${encodeURIComponent(user.email)}`,
        {
          method: "GET",
          headers: { Authorization: `Bearer ${sessionData.session.access_token}` },
        }
      );

      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to load chat history.");

      setConversations(data.conversations || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "History loading failed.");
    } finally {
      setHistoryLoading(false);
    }
  }

  async function startNewChat() {
    if (!user?.email) return;
    setError("");
    setMessage("");

    try {
      const { data: sessionData, error: sessionError } =
        await supabase.auth.getSession();

      if (sessionError || !sessionData.session?.access_token) {
        throw new Error("Authentication required.");
      }

      const response = await fetch(`${API_URL}/conversations`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${sessionData.session.access_token}`,
        },
        body: JSON.stringify({ email: user.email, title: "New Chat" }),
      });

      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not create new chat.");

      setConversationId(data.conversation.id);
      setChatMessages([]);
      setChatReply("");
      setPrompt("");
      setGeneratedImage("");
      setActiveTool("AI Chat");
      setAttachedFile(null);
      setMessage("New chat started.");

      await loadConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start chat.");
    }
  }

  async function openConversation(id: string) {
    if (!user?.email) return;
    setHistoryLoading(true);
    setError("");
    setMessage("");

    try {
      const { data: sessionData, error: sessionError } =
        await supabase.auth.getSession();

      if (sessionError || !sessionData.session?.access_token) {
        throw new Error("Authentication required.");
      }

      const response = await fetch(
        `${API_URL}/conversations/${id}/messages?email=${encodeURIComponent(user.email)}`,
        {
          method: "GET",
          headers: { Authorization: `Bearer ${sessionData.session.access_token}` },
        }
      );

      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to open conversation.");

      const messages = data.messages || [];
      setConversationId(id);
      setChatMessages(messages);

      const lastAssistantMessage = [...messages]
        .reverse()
        .find((item: any) => item.role === "assistant");

      setChatReply(lastAssistantMessage?.content || "");
      setPrompt("");
      setGeneratedImage("");
      setActiveTool("AI Chat");
      setSidebarOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not open conversation.");
    } finally {
      setHistoryLoading(false);
    }
  }

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [chatMessages, chatLoading]);

  function startVoiceInput() {
    if (typeof window === "undefined") return;
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setError("Voice input is not supported in this browser.");
      return;
    }
    if (isListening) {
      recognitionRef.current?.stop();
      setIsListening(false);
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.lang = ({ Malayalam: "ml-IN", English: "en-US", Hindi: "hi-IN", Arabic: "ar-SA", Urdu: "ur-PK" } as Record<string, string>)[language] || "en-US";
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.onresult = (event: any) => {
      let transcript = "";
      for (let i = event.resultIndex; i < event.results.length; i++) transcript += event.results[i][0].transcript;
      setPrompt(transcript);
    };
    recognition.onerror = () => { setIsListening(false); setError("Could not capture voice."); };
    recognition.onend = () => setIsListening(false);
    recognitionRef.current = recognition;
    setError("");
    setIsListening(true);
    recognition.start();
  }

  function speakReply(content: string) {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(content);
    utterance.lang = ({ Malayalam: "ml-IN", English: "en-US", Hindi: "hi-IN", Arabic: "ar-SA", Urdu: "ur-PK" } as Record<string, string>)[language] || "en-US";
    window.speechSynthesis.speak(utterance);
  }

  useEffect(() => {
    if (user?.email) {
      loadConversations();
    } else {
      setConversations([]);
    }
  }, [user?.email]);

  async function generateImage() {
    if (!prompt.trim() || !user?.email) return;
    setCreating(true);
    setError("");
    setMessage("");
    setGeneratedImage("");

    try {
      const { data: sessionData, error: sessionError } =
        await supabase.auth.getSession();

      if (sessionError || !sessionData.session?.access_token) {
        throw new Error("Authentication required.");
      }

      const response = await fetch(`${API_URL}/generate-image-kie`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${sessionData.session.access_token}`,
        },
        body: JSON.stringify({
          email: user.email,
          prompt: prompt.trim(),
          resolution: "1K",
          aspect_ratio: "1:1",
          background: "auto",
        }),
      });

      const data = await response.json();
      if (!response.ok || data.success !== true) {
        throw new Error(data.detail || "Image generation failed");
      }

      setGeneratedImage(data.image_url);
      if (typeof data.remaining_credits === "number") {
        setCredits(data.remaining_credits);
      }
      setMessage("Image generated successfully!");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Image generation failed.");
    } finally {
      setCreating(false);
    }
  }

  async function sendChat() {
    if ((!prompt.trim() && !attachedFile) || !user?.email) return;
    setChatLoading(true);
    setError("");
    setMessage("");

    try {
      const formData = new FormData();
      formData.append("prompt", prompt.trim() || "Please analyze the attached file.");
      formData.append("email", user.email);
      formData.append("language", language);
      formData.append("model", selectedModel);

      if (conversationId) formData.append("conversation_id", conversationId);
      if (attachedFile) formData.append("file", attachedFile);

      const { data: sessionData, error: sessionError } =
        await supabase.auth.getSession();

      if (sessionError || !sessionData.session?.access_token) {
        throw new Error("Authentication required.");
      }

      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: { Authorization: `Bearer ${sessionData.session.access_token}` },
        body: formData,
      });

      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "AI Chat failed.");

      if (data.conversation_id) setConversationId(data.conversation_id);

      setChatMessages((previous) => [
        ...previous,
        { role: "user", content: prompt.trim() || `Please analyze: ${attachedFile?.name}` },
        { role: "assistant", content: data.reply || "" },
      ]);

      if (typeof data.remaining_credits === "number") {
        setCredits(data.remaining_credits);
      }

      setPrompt("");
      setAttachedFile(null);
      await loadConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Chat failed.");
    } finally {
      setChatLoading(false);
    }
  }

  const active = tools.find((tool) => tool.name === activeTool);
  const ActiveIcon = active?.icon || Sparkles;

  if (checkingSession) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#080b12] text-white">
        <div className="text-center">
          <div className="mx-auto mb-5 h-10 w-10 animate-spin rounded-full border-2 border-white/10 border-t-blue-400" />
          <p className="text-sm text-slate-400">Loading KPS POINT AI Studio...</p>
        </div>
      </main>
    );
  }

  if (!user) {
    return (
      <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#080b12] px-4 py-10 text-white">
        <section className="relative w-full max-w-md rounded-3xl border border-white/[0.09] bg-[#101722]/90 p-7 shadow-2xl backdrop-blur-xl sm:p-10">
          <div className="mb-8 flex justify-center">
            <Image
              src="/kpspoint-logo.png"
              alt="KPS POINT"
              width={190}
              height={110}
              priority
              className="h-auto max-h-24 w-auto object-contain"
            />
          </div>
          {!otpSent ? (
            <form onSubmit={sendOtp} className="space-y-4">
              <label className="block text-sm text-slate-300">Email address</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Enter your email"
                required
                className="w-full rounded-xl border border-white/10 bg-[#080e18] px-4 py-3.5 text-sm outline-none focus:border-blue-400/60"
              />
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-blue-600 py-3.5 text-sm font-semibold hover:bg-blue-500 disabled:opacity-50"
              >
                {loading ? "Sending OTP..." : "Send verification code"}
              </button>
            </form>
          ) : (
            <form onSubmit={verifyOtp} className="space-y-4">
              <p className="text-sm text-slate-400">Enter code sent to {email}</p>
              <input
                type="text"
                maxLength={8}
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
                placeholder="00000000"
                required
                className="w-full rounded-xl border border-white/10 bg-[#080e18] px-4 py-4 text-center text-2xl tracking-[9px] outline-none"
              />
              <button
                type="submit"
                disabled={loading || otp.length !== 8}
                className="w-full rounded-xl bg-blue-600 py-3.5 text-sm font-semibold hover:bg-blue-500 disabled:opacity-50"
              >
                {loading ? "Verifying..." : "Verify OTP & Login"}
              </button>
            </form>
          )}
          {message && <p className="mt-5 rounded-xl bg-emerald-500/10 p-3 text-center text-sm text-emerald-400">{message}</p>}
          {error && <p className="mt-5 rounded-xl bg-red-500/10 p-3 text-center text-sm text-red-400">{error}</p>}
        </section>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[#080b12] text-white">
      <div className="flex min-h-screen">
        {sidebarOpen && (
          <button
            aria-label="Close menu"
            onClick={() => setSidebarOpen(false)}
            className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden"
          />
        )}

        <aside
          className={`fixed inset-y-0 left-0 z-50 flex w-[270px] flex-col border-r border-white/[0.07] bg-[#0d131d] transition-transform duration-300 lg:static lg:translate-x-0 ${
            sidebarOpen ? "translate-x-0" : "-translate-x-full"
          }`}
        >
          <div className="flex h-20 items-center justify-between border-b border-white/[0.07] px-5">
            <Image src="/kpspoint-logo.png" alt="KPS POINT" width={150} height={80} className="h-auto max-h-14 w-auto object-contain" />
            <button onClick={() => setSidebarOpen(false)} className="rounded-lg p-2 text-slate-400 hover:bg-white/5 lg:hidden">
              <X size={20} />
            </button>
          </div>

          <div className="px-4 pt-7">
            <button
              onClick={() => {
                setActiveTool("AI Chat");
                setSidebarOpen(false);
              }}
              className="mb-2 flex w-full items-center gap-3 rounded-xl bg-blue-500/10 px-3 py-3 text-sm text-blue-300"
            >
              <LayoutDashboard size={18} /> {t.dashboard}
            </button>

            <nav className="space-y-1 mt-4">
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

          <div className="px-4 pt-6 flex-1 overflow-y-auto">
            <div className="mb-3 flex items-center justify-between">
              <p className="px-3 text-[10px] font-semibold uppercase tracking-[2px] text-slate-500">{t.history}</p>
              <button type="button" onClick={startNewChat} className="rounded-lg bg-blue-500/10 px-3 py-1.5 text-xs text-blue-300">
                + {t.newChat}
              </button>
            </div>
            <div className="space-y-1">
              {conversations.map((conv) => (
                <button
                  key={conv.id}
                  onClick={() => openConversation(conv.id)}
                  className={`flex w-full items-center gap-2 rounded-lg px-3 py-2.5 text-left text-xs ${
                    conversationId === conv.id ? "bg-blue-500/10 text-blue-300" : "text-slate-400"
                  }`}
                >
                  <MessageSquare size={15} />
                  <span className="truncate">{conv.title || "New Chat"}</span>
                </button>
              ))}
            </div>
          </div>
        </aside>

        <section className="min-w-0 flex-1 flex flex-col min-h-screen">
          <header className="sticky top-0 z-30 flex min-h-[76px] items-center justify-between gap-3 border-b border-white/[0.07] bg-[#080b12]/90 px-4 backdrop-blur-xl sm:px-6">
            <div className="flex items-center gap-3">
              <button onClick={() => setSidebarOpen(true)} className="rounded-lg p-2 text-slate-300 lg:hidden">
                <Menu size={22} />
              </button>
              <p className="text-sm font-semibold">{getToolLabel(activeTool)}</p>
            </div>

            <div className="flex items-center gap-3">
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="rounded-lg border border-white/10 bg-[#101722] px-2 py-2 text-xs text-white"
              >
                <option value="Malayalam">മലയാളം</option>
                <option value="English">English</option>
                <option value="Hindi">हिन्दी</option>
                <option value="Arabic">العربية</option>
                <option value="Urdu">اردو</option>
              </select>

              <div className="flex items-center gap-2 rounded-full border border-white/[0.08] px-3 py-2 text-xs">
                <Coins size={15} className="text-blue-400" />
                <span>{credits ?? "--"}</span>
              </div>

              <button onClick={logout} className="rounded-full border border-white/10 px-3 py-2 text-xs text-slate-300">
                <LogOut size={15} />
              </button>
            </div>
          </header>

          <div className="mx-auto w-full max-w-5xl px-4 py-6 flex-1 flex flex-col">
            {activeTool === "AI Chat" ? (
              <div className="flex flex-col flex-1 bg-[#0e1520] rounded-2xl border border-white/[0.08] overflow-hidden">
                {/* Scrollable Messages Area */}
                <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4">
                  {chatMessages.map((chat, idx) => (
                    <div key={idx} className={`flex ${chat.role === "user" ? "justify-end" : "justify-start"}`}>
                      <div className={`max-w-[85%] rounded-2xl p-4 ${chat.role === "user" ? "bg-blue-600 text-white" : "bg-[#080e17] text-slate-200 border border-white/10"}`}>
                        <p className="mb-1 text-xs opacity-70">{chat.role === "user" ? "You" : "KPS POINT AI"}</p>
                        <div className="whitespace-pre-wrap text-sm leading-6">{chat.content}</div>
                        {chat.role === "assistant" && (
                          <button onClick={() => speakReply(chat.content)} className="mt-2 text-xs text-blue-400 flex items-center gap-1">
                            <Volume2 size={13} /> Listen
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                  {chatLoading && (
                    <div className="flex items-center gap-2 text-blue-300 text-sm p-3">
                      <div className="h-4 w-4 animate-spin rounded-full border-2 border-blue-400 border-t-transparent" />
                      {t.thinking}
                    </div>
                  )}
                  <div ref={chatEndRef} />
                </div>

                {/* Fixed Typing Bar at the Bottom */}
                <div className="p-4 border-t border-white/[0.08] bg-[#080e17]">
                  {attachedFile && (
                    <div className="mb-2 flex items-center gap-2 text-xs bg-white/5 p-2 rounded-lg w-fit">
                      <span>📎 {attachedFile.name}</span>
                      <button onClick={() => setAttachedFile(null)} className="text-red-400">Remove</button>
                    </div>
                  )}
                  <div className="flex items-center gap-2">
                    <textarea
                      value={prompt}
                      onChange={(e) => setPrompt(e.target.value)}
                      placeholder={t.placeholder}
                      rows={1}
                      className="flex-1 resize-none rounded-xl border border-white/10 bg-[#0e1520] p-3 text-sm text-white outline-none focus:border-blue-400"
                    />
                    <label className="cursor-pointer rounded-xl border border-white/10 p-3 hover:bg-white/5">
                      <ImageIcon size={18} />
                      <input type="file" accept="image/*,.pdf" className="hidden" onChange={(e) => setAttachedFile(e.target.files?.[0] || null)} />
                    </label>
                    <button type="button" onClick={startVoiceInput} className={`rounded-xl border p-3 ${isListening ? "bg-red-500/20 border-red-400" : "border-white/10"}`}>
                      {isListening ? <Square size={18} /> : <Mic size={18} />}
                    </button>
                    <button
                      type="button"
                      onClick={sendChat}
                      disabled={(!prompt.trim() && !attachedFile) || chatLoading}
                      className="rounded-xl bg-blue-600 p-3 text-white hover:bg-blue-500 disabled:opacity-40"
                    >
                      <Send size={18} />
                    </button>
                  </div>
                </div>
              </div>
            ) : (
              <div className="bg-[#0e1520] rounded-2xl border border-white/[0.08] p-6">
                <h2 className="text-lg font-semibold mb-3">{getToolLabel(activeTool)}</h2>
                <textarea
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder="Describe your idea..."
                  className="w-full h-32 rounded-xl border border-white/10 bg-[#080e17] p-4 text-sm text-white outline-none mb-4"
                />
                <button
                  onClick={generateImage}
                  disabled={creating || !prompt.trim()}
                  className="rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold hover:bg-blue-500 disabled:opacity-40"
                >
                  {creating ? t.generating : t.create}
                </button>

                {generatedImage && (
                  <div className="mt-6">
                    <img src={generatedImage} alt="Generated" className="rounded-xl max-w-md border border-white/10" />
                  </div>
                )}
              </div>
            )}
          </div>
        </section>
      </div>
    </main>
  );
}
```
